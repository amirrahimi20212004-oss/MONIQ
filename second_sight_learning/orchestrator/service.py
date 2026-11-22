"""The persistent orchestration service.

Job lifecycle (persisted in SQLite): queued -> running -> succeeded | failed |
cancelled. A running job holds a lease; after a crash, an expired lease is
recovered (re-queued with backoff while attempts remain, otherwise failed).
Retries are bounded (`max_attempts`, backoff schedule); a kind that fails
`circuit_breaker_failures` times in a row is blocked until a human resumes
it. Pause, resume and cancel are persistent switches. Jobs start only with
enough free memory. The service marks its process with SS_LEARNING_ORCHESTRATOR,
which every approval, promotion, rollback and sealed-access path refuses.
"""

from __future__ import annotations

import contextlib
import json
import os
import signal
import time
import traceback
from datetime import timedelta
from typing import Iterator, Optional

from ..governance.approvals import ORCHESTRATOR_ENV
from ..store import Store, new_id
from ..util import EngineError, parse_utc
from . import triggers
from .jobs import HANDLERS, Context


@contextlib.contextmanager
def orchestrator_process() -> Iterator[None]:
    previous = os.environ.get(ORCHESTRATOR_ENV)
    os.environ[ORCHESTRATOR_ENV] = "1"
    try:
        yield
    finally:
        if previous is None:
            os.environ.pop(ORCHESTRATOR_ENV, None)
        else:
            os.environ[ORCHESTRATOR_ENV] = previous


def free_memory_percent() -> Optional[float]:
    try:
        from second_sight_lab.resources_linux import parse_meminfo
        with open("/proc/meminfo", encoding="utf-8") as handle:
            info = parse_meminfo(handle.read())
        return 100.0 * info["MemAvailable"] / info["MemTotal"]
    except Exception:
        return None  # not Linux: the check is skipped and the result says so


class Orchestrator:
    def __init__(self, ctx: Context, worker_id: str = "worker-1", handlers: Optional[dict] = None,
                 memory_probe=free_memory_percent) -> None:
        self.ctx, self.store, self.cfg = ctx, ctx.store, ctx.cfg
        self.worker_id = worker_id
        self.handlers = handlers or HANDLERS
        self.memory_probe = memory_probe
        self.stop_requested = False

    # -- control ---------------------------------------------------------------------------------
    def pause(self) -> None:
        self.store.control_set("paused", "1")

    def resume(self, kind: Optional[str] = None) -> None:
        if kind:
            self.store.control_set(f"blocked:{kind}", "0")
            self.store.control_set(f"failures:{kind}", "0")
        else:
            self.store.control_set("paused", "0")

    def cancel(self, job_id: str) -> None:
        job = self.store.one("SELECT * FROM jobs WHERE job_id = ?", (job_id,))
        if not job:
            raise EngineError(f"unknown job {job_id}")
        if job["state"] == "queued":
            self._set(job_id, "cancelled", detail="cancelled while queued")
        elif job["state"] == "running":
            self.store.control_set(f"cancel:{job_id}", "1")  # honoured when the current step returns

    # -- jobs ------------------------------------------------------------------------------------
    def enqueue(self, kind: str, payload: dict, key: str, max_attempts: Optional[int] = None) -> dict:
        if kind not in self.handlers:
            raise EngineError(f"unknown job kind {kind!r}")
        existing = self.store.one("SELECT * FROM jobs WHERE idempotency_key = ?", (key,))
        if existing:
            return existing
        now = self.store.clock.iso()
        row = {"job_id": new_id("job"), "kind": kind, "state": "queued", "payload": payload, "idempotency_key": key,
               "attempts": 0, "max_attempts": max_attempts or self.cfg["orchestrator"]["max_attempts"],
               "not_before_utc": now, "lease_owner": None, "lease_expires_utc": None, "last_error": None,
               "result": None, "created_utc": now, "updated_utc": now}
        with self.store.tx():
            self.store.insert("jobs", row)
            self.store.insert("job_events", {"job_id": row["job_id"], "state": "queued", "detail": {"kind": kind},
                                             "created_utc": now})
        return row

    def _set(self, job_id: str, state: str, detail="", **changes) -> None:
        now = self.store.clock.iso()
        with self.store.tx():
            self.store.update("jobs", "job_id", job_id, {"state": state, "updated_utc": now, **changes})
            self.store.insert("job_events", {"job_id": job_id, "state": state,
                                             "detail": detail if isinstance(detail, dict) else {"note": detail},
                                             "created_utc": now})

    def _backoff(self, attempts: int) -> float:
        schedule = self.cfg["orchestrator"]["backoff_s"]
        return schedule[min(attempts - 1, len(schedule) - 1)]

    def recover(self) -> list:
        now = self.store.clock.now()
        recovered = []
        for job in self.store.all("SELECT * FROM jobs WHERE state = 'running'"):
            if job["lease_expires_utc"] and parse_utc(job["lease_expires_utc"]) > now:
                continue
            if job["attempts"] < job["max_attempts"]:
                nb = (now + timedelta(seconds=self._backoff(job["attempts"]))).isoformat().replace("+00:00", "Z")
                self._set(job["job_id"], "queued", "lease expired: worker stopped mid-job; re-queued",
                          lease_owner=None, lease_expires_utc=None, not_before_utc=nb)
            else:
                self._set(job["job_id"], "failed", "lease expired and no attempts left", lease_owner=None,
                          lease_expires_utc=None, last_error="lease expired")
            recovered.append(job["job_id"])
        return recovered

    def _claim(self) -> Optional[dict]:
        now = self.store.clock.iso()
        for job in self.store.all("SELECT * FROM jobs WHERE state = 'queued' AND not_before_utc <= ? "
                                  "ORDER BY created_utc, rowid", (now,)):
            if self.store.control_get(f"blocked:{job['kind']}") == "1":
                continue
            lease = (self.store.clock.now() + timedelta(seconds=self.cfg["orchestrator"]["lease_s"])
                     ).isoformat().replace("+00:00", "Z")
            with self.store.tx():
                cur = self.store.conn.execute(
                    "UPDATE jobs SET state = 'running', attempts = attempts + 1, lease_owner = ?, "
                    "lease_expires_utc = ?, updated_utc = ? WHERE job_id = ? AND state = 'queued'",
                    (self.worker_id, lease, now, job["job_id"]))
                if cur.rowcount != 1:
                    continue
                self.store.insert("job_events", {"job_id": job["job_id"], "state": "running",
                                                 "detail": {"worker": self.worker_id}, "created_utc": now})
            return self.store.one("SELECT * FROM jobs WHERE job_id = ?", (job["job_id"],))
        return None

    def run_job(self, job: dict) -> str:
        handler = self.handlers[job["kind"]]
        try:
            result, follow = handler(self.ctx, job["payload"])
        except Exception as error:  # bounded retry, never an unbounded loop
            message = f"{type(error).__name__}: {error}"
            failures = int(self.store.control_get(f"failures:{job['kind']}", "0")) + 1
            self.store.control_set(f"failures:{job['kind']}", str(failures))
            if failures >= self.cfg["orchestrator"]["circuit_breaker_failures"]:
                self.store.control_set(f"blocked:{job['kind']}", "1")
                self.store.audit("circuit_breaker", {"kind": job["kind"], "failures": failures, "error": message})
            if job["attempts"] < job["max_attempts"]:
                nb = (self.store.clock.now() + timedelta(seconds=self._backoff(job["attempts"]))
                      ).isoformat().replace("+00:00", "Z")
                self._set(job["job_id"], "queued", {"error": message, "trace": traceback.format_exc()[-2000:]},
                          lease_owner=None, lease_expires_utc=None, last_error=message, not_before_utc=nb)
                return "retry"
            self._set(job["job_id"], "failed", {"error": message}, lease_owner=None, lease_expires_utc=None,
                      last_error=message)
            return "failed"
        self.store.control_set(f"failures:{job['kind']}", "0")
        cancelled = self.store.control_get(f"cancel:{job['job_id']}") == "1"
        final = "cancelled" if cancelled else "succeeded"
        self._set(job["job_id"], final, {"result": result}, lease_owner=None, lease_expires_utc=None,
                  result=json.loads(json.dumps(result, default=str)))
        if not cancelled:
            for kind, payload, key in follow:
                self.enqueue(kind, payload, key)
        return final

    def tick(self, max_jobs: int = 100) -> dict:
        """One orchestration step: recover, check switches and resources, fire triggers, run jobs."""
        with orchestrator_process():
            if self.store.control_get("paused") == "1":
                return {"status": "paused"}
            recovered = self.recover()
            free = self.memory_probe()
            if free is not None and free < self.cfg["orchestrator"]["min_free_memory_percent"]:
                self.store.audit("resource_hold", {"free_memory_percent": free})
                return {"status": "resource_hold", "free_memory_percent": free, "recovered": recovered}
            for kind, payload, key in triggers.evaluate(self.store, self.cfg, sorted(self.ctx.teachers)):
                if kind in self.handlers:  # a restricted orchestrator only runs the kinds it was given
                    self.enqueue(kind, payload, key)
            outcomes = []
            while len(outcomes) < max_jobs and not self.stop_requested:
                if self.store.control_get("paused") == "1":
                    break
                job = self._claim()
                if job is None:
                    break
                outcomes.append((job["kind"], self.run_job(job)))
            return {"status": "ok", "ran": outcomes, "recovered": recovered,
                    "free_memory_percent": free if free is not None else "not measured (non-Linux)"}

    def serve(self, interval_s: float = 60.0, max_ticks: Optional[int] = None) -> None:
        """Run until stopped (SIGINT/SIGTERM finish the current job first)."""
        def stop(*_):
            self.stop_requested = True
        signal.signal(signal.SIGTERM, stop)
        signal.signal(signal.SIGINT, stop)
        ticks = 0
        while not self.stop_requested and (max_ticks is None or ticks < max_ticks):
            self.tick()
            ticks += 1
            for _ in range(int(interval_s)):
                if self.stop_requested:
                    break
                time.sleep(1)
