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
    if out_path.exists() and out_path.stat().st_size > 10_000:  # ya generada (reanudar)
        return out_path
    # el modelo gratuito se pierde con prompts largos: sujeto primero, estilo corto, sin relleno
    full = f"{prompt.rstrip('.')}, {style}"
    if cfg["provider"] == "fal":
        return _fal(full, out_path, cfg)
    if cfg["provider"] == "cloudflare":
        try:
            return _cloudflare(full, out_path, cfg)
        except Exception as e:  # cupo diario agotado o caída: seguir con el plan B gratuito
            print(f"[visuals] Cloudflare falló ({e}); uso Pollinations")
            return _pollinations(full, out_path)
    if cfg["provider"] == "pollinations":
        return _pollinations(full, out_path)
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


_last_call = 0.0


def _cloudflare(prompt: str, out_path: Path, cfg: dict) -> Path:
    """Cloudflare Workers AI: 10.000 neuronas GRATIS al día (≈150+ imágenes FLUX).
    El token lo inyecta el proxy / CLOUDFLARE_API_TOKEN; CLOUDFLARE_ACCOUNT_ID es público."""
    import base64
    import io

    acct = env("CLOUDFLARE_ACCOUNT_ID") or cfg.get("cloudflare_account_id")
    model = cfg.get("cloudflare_model", "@cf/black-forest-labs/flux-1-schnell")
    url = f"https://api.cloudflare.com/client/v4/accounts/{acct}/ai/run/{model}"
    headers = {"Authorization": f"Bearer {env('CLOUDFLARE_API_TOKEN', 'proxy-injected')}"}
    seed = int(hashlib.md5(prompt.encode()).hexdigest()[:6], 16)
    if "flux-2" in model:  # FLUX.2 usa multipart y acepta tamaño vertical
        files = {k: (None, str(v)) for k, v in
                 {"prompt": prompt, "width": 768, "height": 1344, "steps": 4, "seed": seed}.items()}
        r = httpx.post(url, headers=headers, files=files, timeout=180)
    else:
        body = {"prompt": prompt, "steps": cfg.get("cloudflare_steps", 6)}
        if "schnell" not in model:  # schnell solo hace cuadrado
            body.update(seed=seed, width=768, height=1344)
        r = httpx.post(url, headers=headers, timeout=180, json=body)
    if r.headers.get("content-type", "").startswith("image"):
        data = r.content
    else:
        j = r.json()
        if not j.get("success", True) or "result" not in j:
            raise RuntimeError(f"HTTP {r.status_code}: {str(j)[:300]}")
        data = base64.b64decode(j["result"]["image"])
    img = Image.open(io.BytesIO(data)).convert("RGB")
    img.save(out_path, quality=95)
    return out_path


def _pollinations(prompt: str, out_path: Path) -> Path:
    """Gratis y sin cuenta (image.pollinations.ai). Recorta la marca de agua inferior."""
    import time
    from urllib.parse import quote

    seed = int(hashlib.md5(prompt.encode()).hexdigest()[:6], 16)
    url = (f"https://image.pollinations.ai/prompt/{quote(prompt[:900])}"
           f"?width=768&height=1344&model=flux&nologo=true&enhance=false&seed={seed}")
    global _last_call
    last = None
    for attempt in range(15):  # plan anónimo: 1 imagen / 45 s por IP; reintentos con espera
        wait = 46 - (time.time() - _last_call)
        if wait > 0:
            time.sleep(wait)
        _last_call = time.time()
        try:
            r = httpx.get(url, timeout=240, follow_redirects=True)
            if r.status_code == 200 and r.headers.get("content-type", "").startswith("image"):
                tmp = out_path.with_suffix(".raw.jpg")
                tmp.write_bytes(r.content)
                img = Image.open(tmp).convert("RGB")
                w, h = img.size
                img = img.crop((0, 0, w, int(h * 0.93)))  # fuera la marca de agua
                img.save(out_path, quality=95)
                tmp.unlink()
                return out_path
            last = f"HTTP {r.status_code}"
        except httpx.HTTPError as e:
            last = repr(e)
        time.sleep(min(10 * (attempt + 1), 60))
    raise RuntimeError(f"Pollinations falló: {last}")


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
