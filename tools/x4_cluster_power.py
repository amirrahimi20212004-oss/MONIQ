"""SS-PERCEPTION-001 X4: coverage and power of the image-level bootstrap for clustered unfamiliar objects.

Uses only LVIS ground-truth counts (objects per HOLDOUT image); no detector output.
Each image i gets a detectability p_i ~ Beta(mean mu, intra-image correlation rho);
its m_i objects are recalled ~ Binomial(m_i, p_i). For each scenario the image-level
percentile bootstrap (as pre-registered: resample images, ratio of sums) is checked
for 95% coverage, and the probability that its lower bound reaches the H1 gate.

    python3 -m tools.x4_cluster_power ~/Second-Sight-data/lvis/lvis_v1_val.json
"""
import json
import sys

import numpy as np

from second_sight_lab import x4_design as d
from second_sight_lab.x2a_taxonomy import EXACT_SYNSET, Taxonomy


def holdout_counts(lvis: dict) -> np.ndarray:
    tax = Taxonomy(lvis["categories"], list(EXACT_SYNSET))
    u = {c for cs in tax.household.values() for c in cs}
    ids = [im["id"] for im in lvis["images"] if "/val2017/" in im["coco_url"] and d.split_of(im["id"]) == "holdout"]
    pos = {i: k for k, i in enumerate(sorted(ids))}
    m = np.zeros(len(pos), int)
    for a in lvis["annotations"]:
        if a["image_id"] in pos and a["category_id"] in u:
            m[pos[a["image_id"]]] += 1
    return m


def simulate(m, mu, rho, sims=400, resamples=1000, gate=0.10, seed=0):
    rng = np.random.default_rng(seed)
    n = len(m)
    if rho > 0:
        k = (1 - rho) / rho
        a, b = mu * k, (1 - mu) * k
    cover = lower_ok = 0
    widths = []
    for _ in range(sims):
        p = rng.beta(a, b, n) if rho > 0 else np.full(n, mu)
        x = rng.binomial(m, p)
        idx = rng.integers(0, n, (resamples, n))
        w = np.apply_along_axis(np.bincount, 1, idx, minlength=n)
        est = (w @ x) / (w @ m)
        lo, hi = np.percentile(est, [2.5, 97.5])
        cover += lo <= mu <= hi
        lower_ok += lo >= gate
        widths.append(hi - lo)
    return cover / sims, lower_ok / sims, float(np.mean(widths)) / 2


def main(path):
    lvis = json.load(open(path))
    m = holdout_counts(lvis)
    m = m[m > 0]          # images without unfamiliar objects contribute nothing to R_U
    mw = (m ** 2).sum() / m.sum()
    print(f"holdout: {m.sum()} objects in {len(m)} images; mean {m.mean():.2f}, max {m.max()}, "
          f"size-weighted mean cluster {mw:.2f}; top-10 images hold {np.sort(m)[-10:].sum()} objects")
    print("mu    rho   coverage  P(lower>=10%)  half-width   design-effect")
    for mu in (0.10, 0.15, 0.20, 0.30):
        for rho in (0.0, 0.2, 0.5):
            c, pw, hw = simulate(m, mu, rho)
            print(f"{mu:.2f}  {rho:.1f}   {c:.3f}     {pw:.3f}         {100 * hw:5.2f} pt    {1 + (mw - 1) * rho:5.1f}")


if __name__ == "__main__":
    main(sys.argv[1])
