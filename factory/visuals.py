"""Generación de imágenes verticales 9:16 por beat.

Proveedores:
  - fal: FLUX vía fal.ai (FAL_KEY). schnell ≈ 0,003 $/MP; dev/pro para más calidad.
  - placeholder: degradado + texto con Pillow (coste cero, para probar el pipeline).
"""
from __future__ import annotations

import hashlib
import random
from pathlib import Path

import httpx
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .common import env, settings


def generate(prompt: str, out_path: Path, style: str) -> Path:
    cfg = settings()["images"]
    if cfg["provider"] == "fal":
        return _fal(f"{prompt}. {style}. No text, no letters, no watermark.", out_path, cfg)
    return _placeholder(prompt, out_path)


def _fal(prompt: str, out_path: Path, cfg: dict) -> Path:
    r = httpx.post(
        f"https://fal.run/{cfg['fal_model']}",
        headers={"Authorization": f"Key {env('FAL_KEY', '')}"},
        json={"prompt": prompt, "image_size": {"width": 768, "height": 1344},
              "num_images": 1, "enable_safety_checker": True},
        timeout=300,
    )
    r.raise_for_status()
    url = r.json()["images"][0]["url"]
    img = httpx.get(url, timeout=120, follow_redirects=True)
    img.raise_for_status()
    out_path.write_bytes(img.content)
    return out_path


def _placeholder(prompt: str, out_path: Path) -> Path:
    W, H = 1080, 1920
    seed = int(hashlib.md5(prompt.encode()).hexdigest()[:8], 16)
    rnd = random.Random(seed)
    c1 = [rnd.randint(0, 80) for _ in range(3)]
    c2 = [rnd.randint(90, 255) for _ in range(3)]
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(c1[i] * (1 - t) + c2[i] * t) for i in range(3)))
    for _ in range(40):  # "estrellas"/partículas para dar textura
        x, y, r = rnd.randint(0, W), rnd.randint(0, H), rnd.randint(2, 18)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, 120))
    img = img.filter(ImageFilter.GaussianBlur(3))
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 34)
    words, lines, line = prompt.split()[:40], [], ""
    for w in words:
        if len(line) + len(w) > 38:
            lines.append(line)
            line = ""
        line += w + " "
    lines.append(line)
    d.multiline_text((60, 120), "\n".join(lines), font=font, fill=(255, 255, 255))
    img.save(out_path, quality=92)
    return out_path
