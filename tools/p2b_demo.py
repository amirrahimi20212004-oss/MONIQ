"""P2-B demonstration on SYNTHETIC data only: the full workflow in protocol order, with locks.

Usage: python3 tools/p2b_demo.py <output dir>
No image, model, download or annotation is involved; every number is from a planted synthetic world.
"""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from second_sight_lab import p2b, p2b_synthetic as syn  # noqa: E402

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
w = syn.world(80, seed=0)
locks = []
blob = lambda o: json.dumps(o, sort_keys=True).encode()
locks.append(p2b.lock_record("L0", {"protocol": b"synthetic-demo"}))
locks.append(p2b.lock_record("L-sel", {"manifest.json": blob(w["manifest"])}))
assert p2b.validate_phase1(w["A"], w["manifest"]) == [] and p2b.validate_phase1(w["B"], w["manifest"]) == []
locks.append(p2b.lock_record("L1", {"phase1_A.json": blob(w["A"]), "phase1_B.json": blob(w["B"])}))
disputes = p2b.phase1_disputes(w["A"], w["B"]); agree1 = p2b.phase1_agreement(w["A"], w["B"])
adj1 = syn.adjudicate1(w, disputes); gt_p1 = p2b.build_gt_p1(disputes, adj1)
locks.append(p2b.lock_record("L2", {"gt_p1.json": blob(gt_p1), "adj1.json": blob(adj1)}))
p2b.check_locks(locks, "L2", {"gt_p1.json": blob(gt_p1)})        # inference is allowed only now
review, key = p2b.pool_regions(w["proposals"], gt_p1)
assert p2b.validate_review(review) == []
locks.append(p2b.lock_record("L-inf", {"review.json": blob(review), "key.sha256-only": blob(key)}))
pa, pb = syn.phase2_labels(w, review, "A", 11), syn.phase2_labels(w, review, "B", 12)
assert p2b.validate_phase2(pa, review) == [] and p2b.validate_phase2(pb, review) == []
locks.append(p2b.lock_record("L3", {"phase2_A.json": blob(pa), "phase2_B.json": blob(pb)}))
agree2 = p2b.phase2_agreement(pa, pb)
adj2 = syn.adjudicate2(w, review, pa, pb); final = p2b.adjudicate_phase2(pa, pb, adj2)
gt_adj = p2b.build_gt_adj(gt_p1, review, final)
locks.append(p2b.lock_record("L4", {"gt_adj.json": blob(gt_adj), "key.json": blob(key)}))
p2b.check_locks(locks, "L4", {"gt_adj.json": blob(gt_adj), "key.json": blob(key)})
res = p2b.score(w["proposals"], gt_p1, gt_adj, review, key, final, sorted(int(k) for k in gt_p1["images"]),
                {"f1": agree1["f1"], "kappa": agree2["kappa"]})
for name, obj in (("locks.json", locks), ("agreement_phase1.json", agree1), ("agreement_phase2.json", agree2),
                  ("result.json", res), ("review_list_sample.json", {"schema": review["schema"], "items": review["items"][:5]})):
    (out / name).write_text(json.dumps(obj, indent=1, default=str))
L = ["# P2-B synthetic demonstration (SYNTHETIC DATA ONLY — not a result)", "",
     "A planted world of 80 synthetic images. Known truth: arm genuine-region rates B1 0.45, C1 0.40, C2 0.55,",
     "C3 0.58; two simulated annotators (8% and 10% misses, 4% missed by both); a simulated adjudicator.", "",
     f"- Phase 1: object F1 {agree1['f1']:.3f}; class agreement {agree1['class_agreement']:.3f}; "
     f"{agree1['matched']} matched of {agree1['nA']} (A) and {agree1['nB']} (B)",
     f"- Phase 2: {agree2['items_both']} pooled regions reviewed blind; kappa {agree2['kappa']:.3f} "
     f"(object vs not {agree2['kappa_object_vs_not']:.3f})",
     f"- Decision: **{res['decision']}**; passing {res['passing']}; preferred: {res['preferred']}", "",
     "| Arm | Regions | Genuine | Duplicate | Part | Background/stuff | Texture | Reflection/shadow | Depicted | Ambiguous | Unresolvable | Precision (conservative) | Sens.: excl. unresolvable | Sens.: unresolvable as genuine |",
     "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for a in p2b.ARMS:
    c, p = res["region_counts"][a], res["precision"][a]
    L.append(f"| {a} | {p['regions']} | {c['genuine']} | {c['duplicate']} | {c['part']} | {c['background_stuff']} | {c['texture']} | "
             f"{c['reflection_shadow']} | {c['depicted']} | {c['ambiguous_object'] + c['ambiguous']} | {c['unresolvable']} | "
             f"{p['conservative']:.3f} | {p['excluding_unresolvable']:.3f} | {p['unresolvable_as_genuine']:.3f} |")
L += ["", "| Candidate | Y (added-region yield) | Y − Y(B1): Holm LB | PB1 | E2 union gain: Holm LB | PB2 | Precision Holm LB (≥ 0.40) | PB3 | PB4 |", "|---|---|---|---|---|---|---|---|---|"]
for c in p2b.CANDIDATES:
    L.append(f"| {c} | {res['Y'][c]:.3f} | {res['PB1'][c]['holm_lower']:+.3f} | {res['PB1'][c]['pass']} | {res['PB2'][c]['holm_lower']:+.3f} | "
             f"{res['PB2'][c]['pass']} | {res['PB3'][c]['holm_lower']:.3f} | {res['PB3'][c]['pass']} | {res['PB4'][c]} |")
L += ["", f"Y(B1) = {res['Y']['B1']:.3f}. Recall on GT-P1: " + ", ".join(f"{k} {v:.3f}" for k, v in res["recall_gt_p1"].items()) + ".",
      "", "Locks were recorded in protocol order L0 → L4; inference was permitted only after L2."]
(out / "README.md").write_text("\n".join(L) + "\n")
print("\n".join(L))
