"""Image loading and perceptual hashing (dHash) with numpy only.

Pillow decodes JPEG/PNG when installed; `.npy` arrays need only numpy. The
resize is a numpy area average, so hashes do not depend on Pillow's resampler.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from ..util import EngineError


def load_gray(path: Path) -> np.ndarray:
    """Greyscale image as float32 in [0, 1], shape (height, width)."""
    path = Path(path)
    if path.suffix.lower() == ".npy":
        array = np.load(path, allow_pickle=False)
    else:
        try:
            from PIL import Image
        except ImportError as error:  # pragma: no cover - environment dependent
            raise EngineError(f"{path}: Pillow is needed to decode {path.suffix} images") from error
        with Image.open(path) as image:
            array = np.asarray(image.convert("L"))
    array = np.asarray(array, dtype=np.float32)
    if array.ndim == 3:
        array = array.mean(axis=2)
    if array.ndim != 2 or array.size == 0:
        raise EngineError(f"{path}: not a 2-D image")
    if array.max() > 1.0:
        array = array / 255.0
    return np.clip(array, 0.0, 1.0)


def area_resize(gray: np.ndarray, width: int, height: int) -> np.ndarray:
    """Block-average resize with integral images (exact for any size)."""
    h, w = gray.shape
    integral = np.zeros((h + 1, w + 1), dtype=np.float64)
    integral[1:, 1:] = np.cumsum(np.cumsum(gray, axis=0), axis=1)
    ys = np.linspace(0, h, height + 1)
    xs = np.linspace(0, w, width + 1)
    y0, y1 = np.floor(ys[:-1]).astype(int), np.maximum(np.ceil(ys[1:]).astype(int), np.floor(ys[:-1]).astype(int) + 1)
    x0, x1 = np.floor(xs[:-1]).astype(int), np.maximum(np.ceil(xs[1:]).astype(int), np.floor(xs[:-1]).astype(int) + 1)
    y1, x1 = np.minimum(y1, h), np.minimum(x1, w)
    total = (integral[np.ix_(y1, x1)] - integral[np.ix_(y0, x1)]
             - integral[np.ix_(y1, x0)] + integral[np.ix_(y0, x0)])
    area = np.maximum(1, (y1 - y0)[:, None] * (x1 - x0)[None, :])
    return total / area


def dhash(gray: np.ndarray, size: int = 8) -> str:
    """64-bit difference hash as 16 hex digits."""
    small = area_resize(gray, size + 1, size)
    bits = (small[:, 1:] > small[:, :-1]).flatten()
    value = 0
    for bit in bits:
        value = (value << 1) | int(bit)
    return f"{value:0{size * size // 4}x}"


def hamming(a: str, b: str) -> int:
    return bin(int(a, 16) ^ int(b, 16)).count("1")


def hamming_many(query: str, hashes: list[str]) -> np.ndarray:
    if not hashes:
        return np.zeros(0, dtype=np.int64)
    q = np.uint64(int(query, 16))
    arr = np.array([int(h, 16) for h in hashes], dtype=np.uint64)
    x = np.bitwise_xor(arr, q)
    return np.unpackbits(x.view(np.uint8).reshape(-1, 8), axis=1).sum(axis=1).astype(np.int64)
