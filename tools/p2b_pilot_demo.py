"""P2-B single-observer pilot demonstration on SYNTHETIC data only: the whole pilot in protocol order, with locks.

Usage: python3 tools/p2b_pilot_demo.py <output dir>
No image, model, download or person is involved; every number comes from a planted synthetic world.
"""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from second_sight_lab import p2b_pilot as pl, p2b_pilot_synthetic as ps  # noqa: E402

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
w = ps.world(80, seed=0)
o = ps.run_pipeline(w)
r, review = o["result"], o["review"]
for name, obj in (("locks.json", o["locks"]), ("result.json", r),
                  ("review_list_sample.json", {"schema": review["schema"], "not_before": review["not_before"], "items": review["items"][:5]})):
    (out / name).write_text(json.dumps(obj, indent=1, default=str))
f = lambda v: "undefined" if v is None else f"{v:.3f}"
ci = lambda c: "undefined" if c is None else f"{c[0]:.3f}–{c[1]:.3f}"
s1, s2 = r["self_consistency"]["phase1"], r["self_consistency"]["phase2"]
L = ["# P2-B single-observer pilot: synthetic demonstration (SYNTHETIC DATA ONLY — not a result)", "",
     f"> {r['label']}", "",
     "A planted world of 80 synthetic images. Planted genuine-region rates: B1 0.45, C1 0.40, C2 0.55, C3 0.58.",
     "One simulated observer (8% of objects missed) annotated 88 slots: 80 images plus 8 hidden repeats.",
     f"Phase 2 opened at {review['not_before']}, 48 h after the Phase-1 lock. {r['reviewed_regions']['original_items']} pooled regions",
     f"plus {r['reviewed_regions']['hidden_repeats']} hidden repeats were judged without model identity or confidence.", "",
     "## Objects marked versus proposals judged genuine (kept apart)", "",
     f"- Objects the observer marked in Phase 1, before seeing any proposal (GT-O1): **{r['observer_marked_objects_phase1']['objects']}**"
     f" ({r['observer_marked_objects_phase1']['non_ambiguous']} not ambiguous)",
     f"- Further objects the observer judged genuine among proposals in Phase 2: **{r['proposals_judged_genuine_phase2']['new_objects']}**", "",
     "## Region precision (descriptive; every evaluated region in the denominator)", "",
     "| Arm | Regions | Genuine: marked in Phase 1 | Genuine: judged in Phase 2 | Conservative precision | 95% interval* | Sens.: excl. unresolvable | Sens.: unresolvable as genuine |",
     "|---|---|---|---|---|---|---|---|"]
for a in pl.ARMS:
    p = r["precision"][a]
    L.append(f"| {a} | {p['regions']} | {p['genuine_matching_phase1_marked_objects']} | {p['genuine_only_by_phase2_judgement']} | {f(p['conservative'])} | "
             f"{ci(p['ci95'])} | {f(p['sensitivity_excluding_unresolvable'])} | {f(p['sensitivity_unresolvable_as_genuine'])} |")
L += ["", "| Arm | Added-region yield (new genuine ÷ added) | 95% interval* | Recall of Phase-1-marked objects by the union | 95% interval* |", "|---|---|---|---|---|"]
for c in ("B1",) + pl.CANDIDATES:
    y, rc = r["added_region_yield"][c], r["recall_on_observer_phase1_objects"][f"U({c})"]
    L.append(f"| {c} | {f(y['point'])} | {ci(y['ci95'])} | {f(rc['point'])} | {ci(rc['ci95'])} |")
L += [f"| B0 alone | — | — | {f(r['recall_on_observer_phase1_objects']['B0']['point'])} | {ci(r['recall_on_observer_phase1_objects']['B0']['ci95'])} |", "",
      f"\\* {r['uncertainty_note']}", "",
      "## Self-consistency (one observer, hidden repeats — NOT inter-annotator agreement)", "",
      f"- Phase 1: {s1['repeat_pairs']} repeat images; object F1 between first and repeat viewing {f(s1['object_f1'])}",
      f"- Phase 2: {s2['repeat_pairs']} repeat judgements; same category {f(s2['same_category_share'])}; same object-vs-not {f(s2['same_object_vs_not_share'])}", "",
      "## Pre-registered warning signs (descriptive; not pass/fail gates)", ""]
for k, v in r["warning_signs"]["signs"].items():
    L.append(f"- {k}: {'**raised**' if v['raised'] else 'not raised'} — {v['meaning']}")
L += ["", f"Union-added regions traced to their exact source rank: {r['union_added_traced']}.",
      "Locks P0 → P2 were recorded in order with times. Pooling verified the Phase-1 lock; scoring verified every locked",
      "file's SHA-256, recomputed GT-O1, the pool (with repeats) and GT-O2, confirmed GT-O1 is unchanged inside GT-O2, and",
      "confirmed Phase 2 started at least 48 h after the Phase-1 lock.", "",
      "Not claimed: " + "; ".join(r["not_claimed"]) + "."]
(out / "README.md").write_text("\n".join(L) + "\n")
print("\n".join(L))
