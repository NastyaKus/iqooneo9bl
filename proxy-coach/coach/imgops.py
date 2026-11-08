"""Немного обработки картинок на чистом numpy (вместо OpenCV, который весит ~70 МБ в exe).

Формулы повторяют OpenCV для 8-битных картинок: H 0..179, S и V 0..255.
"""
from __future__ import annotations

import numpy as np


def bgr_to_hsv(img_bgr: np.ndarray) -> np.ndarray:
    """BGR uint8 (h, w, 3) -> HSV uint8 в шкале OpenCV."""
    f = img_bgr.astype(np.float32)
    b, g, r = f[..., 0], f[..., 1], f[..., 2]
    v = f.max(axis=-1)
    mn = f.min(axis=-1)
    diff = v - mn
    s = np.where(v > 0, diff * 255.0 / np.maximum(v, 1e-6), 0.0)

    safe = np.maximum(diff, 1e-6)
    h = np.where(
        v == r, 60.0 * (g - b) / safe,
        np.where(v == g, 120.0 + 60.0 * (b - r) / safe, 240.0 + 60.0 * (r - g) / safe),
    )
    h = np.where(diff == 0, 0.0, h)
    h = np.where(h < 0, h + 360.0, h)
    h = np.round(h / 2.0) % 180

    out = np.empty(img_bgr.shape, np.uint8)
    out[..., 0] = h.astype(np.uint8)
    out[..., 1] = np.round(s).astype(np.uint8)
    out[..., 2] = v.astype(np.uint8)
    return out


def hs_hist(img_bgr: np.ndarray, h_bins: int = 18, s_bins: int = 8) -> np.ndarray:
    """2D-гистограмма оттенок × насыщенность, нормированная к сумме 1 (как calcHist + NORM_L1)."""
    hsv = bgr_to_hsv(img_bgr).reshape(-1, 3)
    hist, _, _ = np.histogram2d(hsv[:, 0], hsv[:, 1], bins=[h_bins, s_bins], range=[[0, 180], [0, 256]])
    total = hist.sum()
    if total > 0:
        hist /= total
    return hist.astype(np.float32).ravel()


def correl(a: np.ndarray, b: np.ndarray) -> float:
    """Корреляция гистограмм (то же, что cv2.HISTCMP_CORREL)."""
    a = np.asarray(a, np.float64) - np.mean(a)
    b = np.asarray(b, np.float64) - np.mean(b)
    den = np.sqrt((a * a).sum() * (b * b).sum())
    return float((a * b).sum() / den) if den > 0 else 0.0
