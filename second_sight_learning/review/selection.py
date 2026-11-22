"""Active-learning selection: which pending questions are most worth a human's time.

priority = sum(weight_k * term_k), every term in [0, 1]:
- disagreement: cross-teacher existence, class or spatial disagreement;
- uncertainty: 1 - 2|p - 0.5| for calibrated confidence p; 1 when uncalibrated;
- rarity: 1 / sqrt(1 + count of the label among current human-verified objects);
- missed_class: the label is one humans repeatedly had to add as missed;
- unknown: novelty (class-agnostic-only regions are discovery opportunities);
- difficulty: low light, over-exposure, blur, small or occluded;
- previous_failure: how often humans corrected, rejected or added objects in this
  environment (room, lighting) before;
- environment_rarity: how rare the environment is among ingested items.

Diversity: a candidate is skipped when an already chosen question shows the
same label in a near-identical image (dHash distance <= threshold) at IoU >=
0.5, and per-session and per-class caps keep one recording or one common
class from filling the batch.
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict

from second_sight_lab.schema import iou

from .. import provenance as pv
from ..analysis.reliability import lighting_of
from ..data.imagehash import hamming
from ..dataset.labels import resolve
from ..store import Store


def _env_key(item: dict) -> tuple:
    return (item["environment"].get("room", "unknown"), lighting_of(item))


def context(store: Store) -> dict:
    items = {i["item_id"]: i for i in store.all("SELECT * FROM items")}
    resolved = resolve(store)
    freq: Counter = Counter()
    missed: Counter = Counter()
    env_reviewed: Counter = Counter()
    env_failed: Counter = Counter()
    for item_id, entry in resolved.items():
        env = _env_key(items[item_id])
        for o in entry["objects"]:
            if o["authority"] in pv.HUMAN:
                freq[o["label"]] += 1
                env_reviewed[env] += 1
                if o["source_kind"] in ("human_missed", "human_corrected", "human_adjusted"):
                    env_failed[env] += 1
                if o["source_kind"] == "human_missed":
                    missed[o["label"]] += 1
        for r in entry["rejections"]:
            env_reviewed[env] += 1
            env_failed[env] += 1
    env_count = Counter(_env_key(i) for i in items.values())
    total_items = max(1, len(items))
    return {
        "items": items, "freq": freq,
        "missed_classes": {label for label, n in missed.items() if n >= 2},
        "env_failure": {env: env_failed[env] / env_reviewed[env] for env in env_reviewed if env_reviewed[env]},
        "env_rarity": {env: 1.0 - n / total_items for env, n in env_count.items()},
    }


def score(task: dict, hyp: dict, ctx: dict, weights: dict) -> tuple:
    item = ctx["items"][task["item_id"]]
    sig = hyp["signals"]
    label = hyp["top_label"]
    conf = sig.get("confidence")
    env = _env_key(item)
    terms = {
        "disagreement": float(sig.get("disagreement", 0.0)),
        "uncertainty": 1.0 if conf is None else max(0.0, 1.0 - 2.0 * abs(conf - 0.5)),
        "rarity": 1.0 if label is None else 1.0 / math.sqrt(1.0 + ctx["freq"].get(label, 0)),
        "missed_class": 1.0 if label in ctx["missed_classes"] else 0.0,
        "unknown": float(sig.get("novelty", 0.0)),
        "difficulty": min(1.0, len(sig.get("difficulty_tags", [])) / 2.0),
        "previous_failure": ctx["env_failure"].get(env, 0.0),
        "environment_rarity": ctx["env_rarity"].get(env, 0.0),
    }
    return round(sum(weights[k] * v for k, v in terms.items()), 6), {k: round(v, 6) for k, v in terms.items()}


def select(store: Store, cfg: dict, limit: int) -> list:
    """Highest-priority, diverse pending assisted tasks, with their computed priority."""
    s = cfg["selection"]
    ctx = context(store)
    pending = store.all("SELECT * FROM review_tasks WHERE state = 'pending' AND mode = 'assisted' AND hyp_id IS NOT NULL")
    hyps = {}
    if pending:
        marks = ",".join("?" for _ in pending)
        hyps = {h["hyp_id"]: h for h in store.all(f"SELECT * FROM hypotheses WHERE hyp_id IN ({marks})",
                                                  [t["hyp_id"] for t in pending])}
    ranked = []
    for task in pending:
        hyp = hyps[task["hyp_id"]]
        priority, terms = score(task, hyp, ctx, s["weights"])
        ranked.append((priority, task["created_utc"], task["task_id"], task, hyp, terms))
    ranked.sort(key=lambda r: (-r[0], r[1], r[2]))
    chosen, per_session, per_class = [], Counter(), Counter()
    seen: dict = defaultdict(list)  # label -> [(phash, box)]
    for priority, _, _, task, hyp, terms in ranked:
        item = ctx["items"][task["item_id"]]
        label = hyp["top_label"] or "<unknown>"
        if per_session[item["session_id"]] >= s["max_per_session"] or per_class[label] >= s["max_per_class"]:
            continue
        if item["phash"] and any(hamming(item["phash"], ph) <= s["near_duplicate_hamming"]
                                 and iou(tuple(box), tuple(hyp["box"])) >= 0.5 for ph, box in seen[label]):
            continue
        chosen.append({**task, "priority": priority, "priority_terms": {**task["priority_terms"], **terms},
                       "hypothesis": hyp})
        per_session[item["session_id"]] += 1
        per_class[label] += 1
        seen[label].append((item["phash"], hyp["box"]))
        if len(chosen) >= limit:
            break
    return chosen
