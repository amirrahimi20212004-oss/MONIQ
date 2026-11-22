"""Render metrics to one self-contained offline HTML file (no scripts, no network)."""

from __future__ import annotations

import html
import json
from pathlib import Path

from ..util import atomic_write_text

CSS = """
:root{--bg:#f6f7f9;--panel:#fff;--text:#1b1f24;--muted:#5a6370;--line:#dde1e6;--good:#1d7a46;--bad:#b3261e;--accent:#0a6ed1;--warn:#8a5a00}
@media (prefers-color-scheme:dark){:root{--bg:#111418;--panel:#1a1f26;--text:#e7eaef;--muted:#9aa5b3;--line:#2b333e;--good:#5fd38d;--bad:#ff8a80;--accent:#5aa9ff;--warn:#f2c35b}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:14px/1.5 system-ui,sans-serif}
main{max-width:1100px;margin:0 auto;padding:20px 16px 48px}h1{font-size:22px;margin:0 0 4px}h2{font-size:17px;margin:28px 0 8px}
.muted{color:var(--muted)}.band{border-left:4px solid var(--accent);background:var(--panel);padding:12px 14px;border-radius:6px;margin:12px 0}
.band.activity{border-left-color:var(--warn)}table{border-collapse:collapse;width:100%;background:var(--panel);font-variant-numeric:tabular-nums}
th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}th{font-size:12px;text-transform:uppercase;letter-spacing:.04em;color:var(--muted)}
.wrap{overflow-x:auto}.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px}
.tile{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:10px}.tile b{display:block;font-size:20px}
.good{color:var(--good)}.bad{color:var(--bad)}svg{max-width:100%}
"""


def _fmt(v, pct=True):
    if v is None:
        return "—"
    return f"{100 * v:.1f}%" if pct else (f"{v:.3g}" if isinstance(v, float) else str(v))


def _spark(values, width=320, height=60) -> str:
    pts = [v for v in values if v is not None]
    if len(pts) < 2:
        return '<span class="muted">not enough points yet</span>'
    lo, hi = min(pts), max(pts)
    span = (hi - lo) or 1.0
    coords = [(i * (width - 10) / (len(values) - 1) + 5, height - 5 - (v - lo) / span * (height - 10))
              for i, v in enumerate(values) if v is not None]
    path = " ".join(f"{x:.1f},{y:.1f}" for x, y in coords)
    return (f'<svg viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="trend">'
            f'<polyline fill="none" stroke="currentColor" stroke-width="2" points="{path}"/></svg>')


def render(metrics: dict) -> str:
    e, a = metrics["evaluation"], metrics["activity"]
    esc = html.escape
    rows = "".join(
        f"<tr><td>{esc(r['created_utc'][:16])}</td><td>{esc(r['model_id'])}</td><td>{esc(r['role'])}</td>"
        f"<td>{_fmt(r['overall']['precision'])}</td><td>{_fmt(r['overall']['recall'])}</td><td>{_fmt(r['overall']['f1'])}</td>"
        f"<td>{_fmt(r['small_recall'])}</td><td>{_fmt(r['occluded_recall'])}</td><td>{_fmt(r['retained_recall'])}</td>"
        f"<td>{_fmt(r['overall']['fp_per_image'], False)}</td><td>{_fmt(r['overall']['ece'], False)}</td>"
        f"<td>{_fmt(r['resources'].get('latency_median_s'), False)}</td></tr>" for r in e["evaluations"])
    classes = sorted({c for r in e["evaluations"] for c in r["per_class_recall"]})
    class_rows = "".join(
        f"<tr><td>{esc(r['model_id'])}</td>" + "".join(f"<td>{_fmt(r['per_class_recall'].get(c))}</td>" for c in classes)
        + "</tr>" for r in e["evaluations"] if r["role"] == "validation")
    models = "".join(
        f"<tr><td>{esc(m['model_id'])}</td><td class=\"{'good' if m['state'] == 'approved' else 'bad' if m['state'] == 'rejected' else ''}\">"
        f"{esc(str(m['state']))}</td><td>{esc(str(m['mode']))}</td><td>{esc(str(m['parent'] or '—'))}</td>"
        f"<td>{esc(', '.join(m['new_classes']) or '—')}</td><td>{esc(', '.join(m['dropped_classes']) or '—')}</td></tr>"
        for m in e["models"])
    first_eval: dict = {}
    for r in e["evaluations"]:  # one point per model version (its first validation measurement), in creation order
        if r["role"] == "validation" and r["model_id"] not in first_eval:
            first_eval[r["model_id"]] = r["overall"]["recall"]
    recall_trend = [first_eval[m["model_id"]] for m in e["models"] if m["model_id"] in first_eval]
    disagreement_trend = [t["mean_disagreement"] for t in a["trend"]]
    pseudo = a["pseudo_labels"]
    tiles = [("Images processed by teachers", a["images_processed_by_teachers"]),
             ("Teacher proposals", a["teacher_proposals"]), ("Regions analysed", a["regions_analysed"]),
             ("Human-verified objects", sum(v for k, v in a["human_verified_by_source"].items() if k != "human_rejected")),
             ("Unknown-object discoveries", a["unknown_discoveries"]), ("Training runs", a["training_runs"]),
             ("Pseudo-labels generated", pseudo["generated"]), ("…contradicted by humans", pseudo["contradicted_by_humans"])]
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Second Sight Learning Monitor</title><style>{CSS}</style></head><body><main>
<h1>Second Sight learning monitor</h1>
<p class="muted">Generated {esc(metrics['generated_utc'])}. Offline file; nothing here was sent anywhere.</p>
<section class="band"><h2>Independent evaluation</h2>
<p>Measured on blind, exhaustive human annotation (validation or sealed). This is the only section that says whether
Second Sight got better. Synthetic-world results are engineering evidence, not real-world performance.</p>
<p>Candidates accepted: <b>{e['candidates']['accepted']}</b> · rejected: <b>{e['candidates']['rejected']}</b> ·
awaiting human approval: <b>{e['candidates']['awaiting_approval']}</b></p>
<p>Validation recall per model version (creation order): {_spark(recall_trend)}</p>
<div class="wrap"><table><thead><tr><th>Time</th><th>Model</th><th>Data</th><th>Precision</th><th>Recall</th><th>F1</th>
<th>Small recall</th><th>Occluded recall</th><th>Retained-class recall</th><th>FP / image</th><th>ECE</th><th>Latency s</th></tr></thead>
<tbody>{rows or '<tr><td colspan="12" class="muted">No evaluations yet.</td></tr>'}</tbody></table></div>
<h2>Per-class recall (validation)</h2><div class="wrap"><table><thead><tr><th>Model</th>{''.join(f'<th>{esc(c)}</th>' for c in classes)}</tr></thead>
<tbody>{class_rows or '<tr><td class="muted">No evaluations yet.</td></tr>'}</tbody></table></div>
<h2>Model versions</h2><div class="wrap"><table><thead><tr><th>Model</th><th>State</th><th>Mode</th><th>Parent</th>
<th>New classes</th><th>Dropped classes</th></tr></thead><tbody>{models or '<tr><td colspan="6" class="muted">No models yet.</td></tr>'}</tbody></table></div>
</section>
<section class="band activity"><h2>Pipeline activity</h2>
<p><b>Activity is not accuracy.</b> These counts show what the system processed. A rising pseudo-label count is not
evidence of improvement; the contradicted share shows how often humans overturned them.</p>
<div class="tiles">{''.join(f'<div class="tile"><span class="muted">{esc(k)}</span><b>{v}</b></div>' for k, v in tiles)}</div>
<p>Mean teacher disagreement per day: {_spark(disagreement_trend)}</p>
<div class="wrap"><table><tbody>
<tr><th>Images by role</th><td>{esc(json.dumps(a['images_by_role']))}</td></tr>
<tr><th>Decisions by action</th><td>{esc(json.dumps(a['decisions_by_action']))}</td></tr>
<tr><th>Review tasks by state</th><td>{esc(json.dumps(a['review_tasks_by_state']))}</td></tr>
<tr><th>Human records by source</th><td>{esc(json.dumps(a['human_verified_by_source']))}</td></tr>
<tr><th>Certificates</th><td>{esc(json.dumps(a['certificates']))}</td></tr>
</tbody></table></div></section></main></body></html>"""


def write_dashboard(metrics: dict, path: Path) -> Path:
    return atomic_write_text(Path(path), render(metrics))
