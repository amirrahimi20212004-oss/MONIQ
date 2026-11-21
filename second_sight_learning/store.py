"""Persistent state: one SQLite file (WAL), transactional and crash-safe.

Provenance tables are append-only: UPDATE and DELETE raise inside SQLite, so
no code path (including a buggy one) can rewrite history. Contamination rules
that must never be broken are also enforced as triggers:

- teachers never produce proposals for `validation` or `sealed` items;
- `validation` and `sealed` items accept only `human_blind` labels;
- pseudo-labels exist only on `train` items;
- review tasks on `validation` or `sealed` items are blind.

Only queue state (`review_tasks`, `jobs`) and switches (`control`, `meta`)
are mutable, and their identity columns are frozen by triggers too.
"""

from __future__ import annotations

import contextlib
import json
import sqlite3
import uuid
from pathlib import Path
from typing import Any, Iterable, Iterator, Optional

from . import SCHEMA_VERSION
from .util import Clock, EngineError

ROLES = ("train", "calibration", "validation", "sealed")
AUTHORITIES = ("proposal", "pseudo", "synthetic", "human_verified", "human_blind")

SCHEMA = """
CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE control(key TEXT PRIMARY KEY, value TEXT NOT NULL);

CREATE TABLE sources(
  source_id TEXT PRIMARY KEY, kind TEXT NOT NULL, title TEXT NOT NULL, licence TEXT NOT NULL,
  privacy TEXT NOT NULL, register_name TEXT, approval_id TEXT, details TEXT NOT NULL, created_utc TEXT NOT NULL);
CREATE TABLE source_revocations(
  revocation_id TEXT PRIMARY KEY, source_id TEXT NOT NULL REFERENCES sources(source_id),
  actor TEXT NOT NULL, reason TEXT NOT NULL, created_utc TEXT NOT NULL);

CREATE TABLE items(
  item_id TEXT PRIMARY KEY, source_id TEXT NOT NULL REFERENCES sources(source_id),
  path TEXT NOT NULL, sha256 TEXT NOT NULL UNIQUE, phash TEXT, session_id TEXT NOT NULL,
  sequence_id TEXT, frame_index INTEGER, timestamp REAL, width INTEGER, height INTEGER,
  role TEXT NOT NULL CHECK(role IN ('train','calibration','validation','sealed')),
  environment TEXT NOT NULL, quality TEXT NOT NULL, ingested_utc TEXT NOT NULL);

CREATE TABLE teacher_runs(
  run_id TEXT PRIMARY KEY, teacher_id TEXT NOT NULL, teacher_version TEXT NOT NULL, family TEXT NOT NULL,
  config_sha256 TEXT NOT NULL, weights_sha256 TEXT, details TEXT NOT NULL, created_utc TEXT NOT NULL);
CREATE TABLE run_items(
  run_id TEXT NOT NULL REFERENCES teacher_runs(run_id), item_id TEXT NOT NULL REFERENCES items(item_id),
  proposals INTEGER NOT NULL, PRIMARY KEY(run_id, item_id));
CREATE TABLE proposals(
  proposal_id TEXT PRIMARY KEY, item_id TEXT NOT NULL REFERENCES items(item_id),
  run_id TEXT NOT NULL REFERENCES teacher_runs(run_id), teacher_id TEXT NOT NULL, teacher_version TEXT NOT NULL,
  family TEXT NOT NULL, label TEXT, box TEXT NOT NULL, mask TEXT, raw_score REAL NOT NULL,
  inference_utc TEXT NOT NULL, config_sha256 TEXT NOT NULL, provenance TEXT NOT NULL);

CREATE TABLE analyses(
  analysis_id TEXT PRIMARY KEY, item_id TEXT NOT NULL REFERENCES items(item_id), teacher_runs TEXT NOT NULL,
  config_sha256 TEXT NOT NULL, calibration_ids TEXT NOT NULL, created_utc TEXT NOT NULL);
CREATE TABLE hypotheses(
  hyp_id TEXT PRIMARY KEY, analysis_id TEXT NOT NULL REFERENCES analyses(analysis_id),
  item_id TEXT NOT NULL REFERENCES items(item_id), box TEXT NOT NULL, members TEXT NOT NULL,
  label_votes TEXT NOT NULL, top_label TEXT, signals TEXT NOT NULL, created_utc TEXT NOT NULL);
CREATE TABLE decisions(
  decision_id TEXT PRIMARY KEY, hyp_id TEXT NOT NULL REFERENCES hypotheses(hyp_id),
  item_id TEXT NOT NULL REFERENCES items(item_id),
  category TEXT NOT NULL CHECK(category IN ('high','medium','low','unknown')),
  action TEXT NOT NULL CHECK(action IN ('pseudo_label','review','quarantine','discovery')),
  reasons TEXT NOT NULL, inputs TEXT NOT NULL, config_sha256 TEXT NOT NULL, certificate_id TEXT,
  created_utc TEXT NOT NULL);

CREATE TABLE reviewers(
  reviewer_id TEXT PRIMARY KEY, kind TEXT NOT NULL CHECK(kind = 'human'), roles TEXT NOT NULL,
  registered_by TEXT NOT NULL, created_utc TEXT NOT NULL);
CREATE TABLE review_tasks(
  task_id TEXT PRIMARY KEY, item_id TEXT NOT NULL REFERENCES items(item_id), hyp_id TEXT,
  kind TEXT NOT NULL CHECK(kind IN ('verify','annotate','adjudicate')),
  mode TEXT NOT NULL CHECK(mode IN ('assisted','blind')),
  priority REAL NOT NULL, priority_terms TEXT NOT NULL,
  state TEXT NOT NULL CHECK(state IN ('pending','exported','done','superseded')),
  batch_id TEXT, created_utc TEXT NOT NULL, updated_utc TEXT NOT NULL);
CREATE TABLE review_batches(
  batch_id TEXT PRIMARY KEY, mode TEXT NOT NULL, sha256 TEXT NOT NULL, tasks TEXT NOT NULL, created_utc TEXT NOT NULL);
CREATE TABLE review_imports(
  import_id TEXT PRIMARY KEY, batch_id TEXT NOT NULL REFERENCES review_batches(batch_id),
  reviewer_id TEXT NOT NULL REFERENCES reviewers(reviewer_id), sha256 TEXT NOT NULL UNIQUE,
  summary TEXT NOT NULL, created_utc TEXT NOT NULL);

CREATE TABLE labels(
  label_id TEXT PRIMARY KEY, item_id TEXT NOT NULL REFERENCES items(item_id),
  authority TEXT NOT NULL CHECK(authority IN ('proposal','pseudo','synthetic','human_verified','human_blind')),
  source_kind TEXT NOT NULL, label TEXT NOT NULL, box TEXT, flags TEXT NOT NULL, producer TEXT NOT NULL,
  supersedes TEXT REFERENCES labels(label_id), retracted INTEGER NOT NULL DEFAULT 0 CHECK(retracted IN (0,1)),
  task_id TEXT, decision_id TEXT, import_id TEXT, record_sha256 TEXT NOT NULL, created_utc TEXT NOT NULL);
CREATE TABLE image_flags(
  flag_id TEXT PRIMARY KEY, item_id TEXT NOT NULL REFERENCES items(item_id),
  kind TEXT NOT NULL CHECK(kind IN ('ambiguous','poor_quality','exhaustive')),
  reviewer_id TEXT NOT NULL, task_id TEXT, import_id TEXT, created_utc TEXT NOT NULL);

CREATE TABLE calibrations(
  calib_id TEXT PRIMARY KEY, teacher_id TEXT NOT NULL, teacher_version TEXT NOT NULL, label TEXT,
  method TEXT NOT NULL, params TEXT NOT NULL, n INTEGER NOT NULL, metrics TEXT NOT NULL,
  evidence TEXT NOT NULL, created_utc TEXT NOT NULL);
CREATE TABLE certificates(
  cert_id TEXT PRIMARY KEY, scope TEXT NOT NULL, stats TEXT NOT NULL, expires_utc TEXT NOT NULL, created_utc TEXT NOT NULL);
CREATE TABLE certificate_events(
  event_id TEXT PRIMARY KEY, cert_id TEXT NOT NULL REFERENCES certificates(cert_id),
  state TEXT NOT NULL CHECK(state IN ('proposed','approved','revoked')), actor TEXT NOT NULL,
  approval_id TEXT, reason TEXT NOT NULL, created_utc TEXT NOT NULL);

CREATE TABLE snapshots(
  snapshot_id TEXT PRIMARY KEY, parent_id TEXT, purpose TEXT NOT NULL, manifest_path TEXT NOT NULL,
  manifest_sha256 TEXT NOT NULL, summary TEXT NOT NULL, created_utc TEXT NOT NULL);

CREATE TABLE models(
  model_id TEXT PRIMARY KEY, lineage_id TEXT NOT NULL, parent_model_id TEXT, kind TEXT NOT NULL,
  artifact_path TEXT NOT NULL, sha256 TEXT NOT NULL, training_run TEXT, details TEXT NOT NULL, created_utc TEXT NOT NULL);
CREATE TABLE model_events(
  event_id TEXT PRIMARY KEY, model_id TEXT NOT NULL REFERENCES models(model_id),
  state TEXT NOT NULL CHECK(state IN ('candidate','evaluated','rejected','awaiting_approval','approved','retired','rolled_back')),
  actor TEXT NOT NULL, approval_id TEXT, details TEXT NOT NULL, created_utc TEXT NOT NULL);
CREATE TABLE evaluations(
  eval_id TEXT PRIMARY KEY, model_id TEXT NOT NULL REFERENCES models(model_id), baseline_id TEXT,
  snapshot_id TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('validation','sealed')),
  report_path TEXT NOT NULL, report_sha256 TEXT NOT NULL, verdict TEXT NOT NULL, access TEXT, created_utc TEXT NOT NULL);

CREATE TABLE approvals(
  approval_id TEXT PRIMARY KEY, kind TEXT NOT NULL, subject TEXT NOT NULL, approver_id TEXT NOT NULL,
  reason TEXT NOT NULL, details TEXT NOT NULL, created_utc TEXT NOT NULL);
CREATE TABLE configs(config_sha256 TEXT PRIMARY KEY, body TEXT NOT NULL, created_utc TEXT NOT NULL);
CREATE TABLE config_activations(
  activation_id INTEGER PRIMARY KEY AUTOINCREMENT, config_sha256 TEXT NOT NULL REFERENCES configs(config_sha256),
  approval_id TEXT, actor TEXT NOT NULL, created_utc TEXT NOT NULL);

CREATE TABLE jobs(
  job_id TEXT PRIMARY KEY, kind TEXT NOT NULL,
  state TEXT NOT NULL CHECK(state IN ('queued','running','succeeded','failed','cancelled')),
  payload TEXT NOT NULL, idempotency_key TEXT NOT NULL UNIQUE, attempts INTEGER NOT NULL,
  max_attempts INTEGER NOT NULL, not_before_utc TEXT NOT NULL, lease_owner TEXT, lease_expires_utc TEXT,
  last_error TEXT, result TEXT, created_utc TEXT NOT NULL, updated_utc TEXT NOT NULL);
CREATE TABLE job_events(
  event_id INTEGER PRIMARY KEY AUTOINCREMENT, job_id TEXT NOT NULL, state TEXT NOT NULL,
  detail TEXT NOT NULL, created_utc TEXT NOT NULL);
CREATE TABLE trigger_log(
  event_id INTEGER PRIMARY KEY AUTOINCREMENT, trigger TEXT NOT NULL, fired INTEGER NOT NULL,
  detail TEXT NOT NULL, created_utc TEXT NOT NULL);
CREATE TABLE audit(
  event_id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL, detail TEXT NOT NULL, created_utc TEXT NOT NULL);

CREATE INDEX proposals_item ON proposals(item_id);
CREATE INDEX hypotheses_item ON hypotheses(item_id);
CREATE INDEX decisions_item ON decisions(item_id);
CREATE INDEX labels_item ON labels(item_id);
CREATE INDEX tasks_state ON review_tasks(state);
CREATE INDEX jobs_state ON jobs(state, not_before_utc);
"""

APPEND_ONLY = (
    "sources", "source_revocations", "items", "teacher_runs", "run_items", "proposals", "analyses", "hypotheses",
    "decisions", "reviewers", "review_batches", "review_imports", "labels", "image_flags",
    "calibrations", "certificates", "certificate_events", "snapshots", "models", "model_events",
    "evaluations", "approvals", "configs", "config_activations", "job_events", "trigger_log", "audit",
)

GUARD_TRIGGERS = """
CREATE TRIGGER proposals_dev_sealed BEFORE INSERT ON proposals
WHEN (SELECT role FROM items WHERE item_id = NEW.item_id) IN ('validation','sealed')
BEGIN SELECT RAISE(ABORT, 'teachers never run on validation or sealed items'); END;

CREATE TRIGGER run_items_dev_sealed BEFORE INSERT ON run_items
WHEN (SELECT role FROM items WHERE item_id = NEW.item_id) IN ('validation','sealed')
BEGIN SELECT RAISE(ABORT, 'teachers never run on validation or sealed items'); END;

CREATE TRIGGER labels_eval_blind_only BEFORE INSERT ON labels
WHEN (SELECT role FROM items WHERE item_id = NEW.item_id) IN ('validation','sealed')
     AND NEW.authority <> 'human_blind'
BEGIN SELECT RAISE(ABORT, 'validation and sealed items accept only human_blind labels'); END;

CREATE TRIGGER labels_pseudo_train_only BEFORE INSERT ON labels
WHEN NEW.authority IN ('pseudo','synthetic','proposal')
     AND (SELECT role FROM items WHERE item_id = NEW.item_id) <> 'train'
BEGIN SELECT RAISE(ABORT, 'pseudo, synthetic and proposal labels exist only on train items'); END;

CREATE TRIGGER tasks_eval_blind_only BEFORE INSERT ON review_tasks
WHEN (SELECT role FROM items WHERE item_id = NEW.item_id) IN ('validation','sealed') AND NEW.mode <> 'blind'
BEGIN SELECT RAISE(ABORT, 'review of validation or sealed items must be blind'); END;

CREATE TRIGGER tasks_identity_frozen BEFORE UPDATE OF task_id, item_id, hyp_id, kind, mode, created_utc ON review_tasks
BEGIN SELECT RAISE(ABORT, 'review task identity is immutable'); END;

CREATE TRIGGER jobs_identity_frozen BEFORE UPDATE OF job_id, kind, payload, idempotency_key, created_utc ON jobs
BEGIN SELECT RAISE(ABORT, 'job identity is immutable'); END;

CREATE TRIGGER jobs_terminal_frozen BEFORE UPDATE ON jobs
WHEN OLD.state IN ('succeeded','cancelled')
BEGIN SELECT RAISE(ABORT, 'finished jobs are immutable'); END;
"""

JSON_COLUMNS = {
    "details", "environment", "quality", "box", "mask", "provenance", "teacher_runs", "calibration_ids",
    "members", "label_votes", "signals", "reasons", "inputs", "roles", "priority_terms", "tasks",
    "summary", "flags", "producer", "params", "metrics", "evidence", "scope", "stats", "payload",
    "result", "detail", "access",
}


def _append_only_triggers() -> str:
    parts = []
    for table in APPEND_ONLY:
        parts.append(
            f"CREATE TRIGGER {table}_no_update BEFORE UPDATE ON {table} "
            f"BEGIN SELECT RAISE(ABORT, '{table} is append-only'); END;\n"
            f"CREATE TRIGGER {table}_no_delete BEFORE DELETE ON {table} "
            f"BEGIN SELECT RAISE(ABORT, '{table} is append-only'); END;"
        )
    return "\n".join(parts)


def new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:20]}"


class Store:
    """Thin, explicit wrapper around one SQLite database."""

    def __init__(self, path: Path, clock: Optional[Clock] = None) -> None:
        self.path = Path(path)
        self.clock = clock or Clock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fresh = not self.path.exists()
        self.conn = sqlite3.connect(str(self.path), isolation_level=None, timeout=30.0)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.execute("PRAGMA journal_mode = WAL")
        self.conn.execute("PRAGMA synchronous = FULL")
        self._depth = 0
        if fresh:
            self._create()
        version = self.meta_get("schema_version")
        if version != str(SCHEMA_VERSION):
            raise EngineError(f"{self.path}: schema version {version!r}, engine expects {SCHEMA_VERSION}")

    def _create(self) -> None:
        script = SCHEMA + _append_only_triggers() + GUARD_TRIGGERS
        self.conn.executescript("BEGIN IMMEDIATE;\n" + script + "\nCOMMIT;")
        with self.tx():
            self.conn.execute("INSERT INTO meta(key, value) VALUES ('schema_version', ?)", (str(SCHEMA_VERSION),))
            self.conn.execute("INSERT INTO meta(key, value) VALUES ('created_utc', ?)", (self.clock.iso(),))

    def close(self) -> None:
        self.conn.close()

    # -- transactions -------------------------------------------------------------------------
    @contextlib.contextmanager
    def tx(self) -> Iterator[sqlite3.Connection]:
        """Nested-safe transaction: the outermost block commits or rolls back."""
        if self._depth == 0:
            self.conn.execute("BEGIN IMMEDIATE")
        self._depth += 1
        try:
            yield self.conn
        except BaseException:
            self._depth -= 1
            if self._depth == 0:
                self.conn.execute("ROLLBACK")
            raise
        else:
            self._depth -= 1
            if self._depth == 0:
                self.conn.execute("COMMIT")

    # -- generic access -----------------------------------------------------------------------
    @staticmethod
    def _encode(value: Any) -> Any:
        if isinstance(value, (dict, list, tuple)):
            return json.dumps(value, sort_keys=True, default=str)
        if isinstance(value, bool):
            return int(value)
        return value

    def insert(self, table: str, row: dict) -> dict:
        cols = list(row)
        sql = f"INSERT INTO {table}({', '.join(cols)}) VALUES ({', '.join('?' for _ in cols)})"
        with self.tx():
            self.conn.execute(sql, [self._encode(row[c]) for c in cols])
        return row

    def update(self, table: str, key: str, key_value: Any, changes: dict) -> None:
        sets = ", ".join(f"{c} = ?" for c in changes)
        with self.tx():
            cur = self.conn.execute(f"UPDATE {table} SET {sets} WHERE {key} = ?",
                                    [self._encode(v) for v in changes.values()] + [key_value])
            if cur.rowcount != 1:
                raise EngineError(f"{table}: expected one row for {key}={key_value!r}, updated {cur.rowcount}")

    @staticmethod
    def _decode(row: sqlite3.Row) -> dict:
        out = {}
        for key in row.keys():
            value = row[key]
            if key in JSON_COLUMNS and isinstance(value, str):
                value = json.loads(value)
            out[key] = value
        return out

    def all(self, sql: str, params: Iterable[Any] = ()) -> list[dict]:
        return [self._decode(r) for r in self.conn.execute(sql, list(params)).fetchall()]

    def one(self, sql: str, params: Iterable[Any] = ()) -> Optional[dict]:
        row = self.conn.execute(sql, list(params)).fetchone()
        return self._decode(row) if row is not None else None

    def scalar(self, sql: str, params: Iterable[Any] = ()) -> Any:
        row = self.conn.execute(sql, list(params)).fetchone()
        return row[0] if row is not None else None

    # -- small conveniences -------------------------------------------------------------------
    def meta_get(self, key: str) -> Optional[str]:
        return self.scalar("SELECT value FROM meta WHERE key = ?", (key,))

    def control_get(self, key: str, default: Optional[str] = None) -> Optional[str]:
        value = self.scalar("SELECT value FROM control WHERE key = ?", (key,))
        return default if value is None else value

    def control_set(self, key: str, value: str) -> None:
        with self.tx():
            self.conn.execute("INSERT INTO control(key, value) VALUES (?, ?) "
                              "ON CONFLICT(key) DO UPDATE SET value = excluded.value", (key, value))

    def audit(self, kind: str, detail: dict) -> None:
        self.insert("audit", {"kind": kind, "detail": detail, "created_utc": self.clock.iso()})
