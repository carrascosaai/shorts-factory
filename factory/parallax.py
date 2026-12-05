"""Movimiento 2.5D: convierte cada imagen fija en un plano de cámara con profundidad real.

1. Depth Anything V2 (pequeño, gratis, va en CPU en ~3 s) estima la profundidad de la imagen.
2. Cada fotograma se deforma según esa profundidad: el primer plano se desplaza y crece más que
   el fondo, como una cámara de verdad moviéndose (dolly, travelling, grúa).
3. En planos largos se mete un segundo encuadre más cerrado sobre el sujeto (corte seco), para
   que nunca haya más de ~2,5 s sin cambio visual.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np

_DEPTH = None


def depth_map(img_path: Path) -> np.ndarray:
    """Profundidad normalizada 0 (lejos) … 1 (cerca); se guarda en caché junto a la imagen."""
    import cv2

    cache = img_path.with_suffix(".depth.png")
    if not cache.exists():
        global _DEPTH
        from PIL import Image
        if _DEPTH is None:
            from transformers import pipeline
            _DEPTH = pipeline("depth-estimation", model="depth-anything/Depth-Anything-V2-Small-hf",
                              device="cpu")
        _DEPTH(Image.open(img_path).convert("RGB"))["depth"].save(cache)
    d = cv2.imread(str(cache), cv2.IMREAD_GRAYSCALE).astype(np.float32)
    d = (d - d.min()) / max(float(d.max() - d.min()), 1e-6)
    return d


def _subject_center(d: np.ndarray) -> tuple[float, float]:
    """Centro (0-1) de la zona más cercana: ahí se mete el plano cerrado."""
    mask = d > np.quantile(d, 0.85)
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return 0.5, 0.5
    return float(np.clip(xs.mean() / d.shape[1], 0.3, 0.7)), float(np.clip(ys.mean() / d.shape[0], 0.3, 0.7))


MOVES = [  # (zoom_ini, zoom_fin, paneo_x, paneo_y, fuerza_parallax_x, fuerza_parallax_y, dolly)
    (1.00, 1.10, 0.00, 0.00, 0.00, 0.00, 0.10),   # dolly in: el primer plano se acerca más
    (1.04, 1.06, -0.03, 0.00, 0.045, 0.00, 0.0),  # travelling lateral →
    (1.10, 1.00, 0.00, 0.00, 0.00, 0.00, -0.08),  # dolly out
    (1.04, 1.07, 0.00, 0.025, 0.00, -0.04, 0.0),  # grúa hacia arriba
    (1.04, 1.06, 0.03, 0.00, -0.045, 0.00, 0.0),  # travelling lateral ←
    (1.02, 1.12, 0.00, -0.01, 0.015, 0.02, 0.06), # dolly + deriva
]


def render_clip(img: Path, dur: float, out: Path, idx: int, W: int, H: int, fps: int,
                split_after: float = 3.4) -> Path:
    import cv2

    src = cv2.imread(str(img), cv2.IMREAD_COLOR)
    # trabajamos con margen (1.2x) para que el movimiento nunca enseñe bordes
    SW, SH = int(W * 1.2), int(H * 1.2)
    src = cv2.resize(src, (SW, SH), interpolation=cv2.INTER_LANCZOS4)
    d = cv2.resize(depth_map(img), (SW, SH), interpolation=cv2.INTER_LINEAR)
    d = cv2.GaussianBlur(d, (0, 0), 9)  # bordes suaves = sin desgarros
    sx, sy = _subject_center(d)
    sx, sy = 0.3 * sx + 0.7 * 0.5, 0.3 * sy + 0.7 * 0.42  # el sujeto suele estar centrado y algo arriba

    frames = max(int(round(dur * fps)), 2)
    split = frames if dur < split_after else int(frames * 0.55)
    u, v = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    zi, zf, px, py, ax, ay, dolly = MOVES[idx % len(MOVES)]

    enc = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24",
         "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-vf", "eq=contrast=1.07:saturation=1.15",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", str(out)],
        stdin=subprocess.PIPE)
    for f in range(frames):
        if f < split:
            e = float(0.5 - 0.5 * np.cos(np.pi * f / max(split - 1, 1)))
            z = zi + (zf - zi) * e
            cx, cy = SW / 2 + px * SW * e, SH / 2 + py * SH * e
            pax, pay, dl = ax * e, ay * e, dolly * e
        else:  # segundo plano: más cerrado sobre el sujeto, empuje lento
            k = (f - split) / max(frames - split - 1, 1)
            e = float(0.5 - 0.5 * np.cos(np.pi * k))
            z = 1.30 + 0.08 * e
            cx, cy = sx * SW, sy * SH
            pax, pay, dl = 0.02 * e, 0.0, 0.05 * e
        # 1) mapa base (zoom + paneo)
        bx = cx + (u - W / 2) / z
        by = cy + (v - H / 2) / z
        # 2) profundidad en ese punto -> desplazamiento y escala extra del primer plano
        dd = cv2.remap(d, bx.astype(np.float32), by.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT) - 0.5
        scale = 1.0 / (1.0 + dl * dd)
        mx = cx + (bx - cx) * scale - pax * W * dd
        my = cy + (by - cy) * scale - pay * H * dd
        frame = cv2.remap(src, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        enc.stdin.write(frame.tobytes())
    enc.stdin.close()
    if enc.wait() != 0:
        raise RuntimeError("ffmpeg falló en el plano parallax")
    return out
