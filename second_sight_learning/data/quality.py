"""Image quality measures used as difficulty and out-of-distribution signals.

These are descriptive image statistics, not model outputs: brightness,
contrast, blur (variance of a Laplacian) and clipped-pixel shares. The tags
they produce (low_light, overexposed, motion_blur, low_contrast) feed review
prioritisation and environment slicing; thresholds are experimental.
"""

from __future__ import annotations

import numpy as np

from .imagehash import area_resize

LAPLACIAN = np.array([[0, 1, 0], [1, -4, 1], [0, 1, 0]], dtype=np.float64)


def _laplacian_var(gray: np.ndarray) -> float:
    g = gray.astype(np.float64)
    if min(g.shape) < 3:
        return 0.0
    out = (g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:] - 4.0 * g[1:-1, 1:-1])
    return float(out.var())


def measure(gray: np.ndarray, cfg: dict) -> dict:
    """Quality statistics on a <= 256 px working copy (scale-stable blur measure)."""
    h, w = gray.shape
    scale = min(1.0, 256.0 / max(h, w))
    work = area_resize(gray, max(3, int(round(w * scale))), max(3, int(round(h * scale)))) if scale < 1.0 else gray
    mean = float(work.mean())
    std = float(work.std())
    blur = _laplacian_var(work) * 255.0 ** 2  # in squared 8-bit units, comparable to the usual OpenCV measure
    stats = {
        "mean": round(mean, 6), "contrast": round(std, 6), "laplacian_var": round(blur, 3),
        "dark_share": round(float((work < 0.05).mean()), 6), "bright_share": round(float((work > 0.95).mean()), 6),
    }
    u = cfg["uncertainty"]
    tags = []
    if mean <= u["dark_mean_max"]:
        tags.append("low_light")
    if mean >= u["bright_mean_min"]:
        tags.append("overexposed")
    if blur < u["blur_laplacian_var_min"]:
        tags.append("motion_blur")
    if std < 0.05:
        tags.append("low_contrast")
    stats["tags"] = tags
    return stats
