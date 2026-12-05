"""Narración con marcas de tiempo por palabra (para subtítulos sincronizados y cortes).

Devuelve: (ruta_audio, [{"word": str, "start": s, "end": s}, ...])
"""
from __future__ import annotations

import asyncio
import base64
from pathlib import Path

import httpx

from .common import env, settings


def synthesize(text: str, out_path: Path, channel: dict | None = None) -> tuple[Path, list[dict]]:
    cfg = dict(settings()["tts"])
    if channel:  # voz nativa de cada canal
        cfg["edge_voice"] = channel.get("edge_voice") or cfg["edge_voice"]
        cfg["elevenlabs_voice_id"] = channel.get("elevenlabs_voice_id") or cfg.get("elevenlabs_voice_id")
        cfg["_lang"] = channel.get("language", "en")
    if cfg["provider"] == "elevenlabs":
        return _elevenlabs(text, out_path, cfg)
    if cfg["provider"] == "offline":
        return _offline(text, out_path, cfg.get("_lang", "en"))
    return asyncio.run(_edge(text, out_path, cfg))


async def _edge(text: str, out_path: Path, cfg: dict) -> tuple[Path, list[dict]]:
    import edge_tts

    import os

    comm = edge_tts.Communicate(text, cfg["edge_voice"], rate=cfg.get("edge_rate", "+0%"),
                                boundary="WordBoundary",
                                proxy=os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy"))
    words: list[dict] = []
    with open(out_path, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start = chunk["offset"] / 1e7  # unidades de 100 ns
                words.append({"word": chunk["text"], "start": start,
                              "end": start + chunk["duration"] / 1e7})
    return out_path, _restore_punctuation(words, text)


def _restore_punctuation(words: list[dict], text: str) -> list[dict]:
    """Edge TTS devuelve las palabras sin puntuación: la recupera del guion (para cortar
    los subtítulos al final de cada frase)."""
    import re

    norm = lambda w: re.sub(r"[^\w]", "", w.lower())
    toks, j = text.split(), 0
    for w in words:
        nw = norm(w["word"])
        for k in range(j, min(j + 4, len(toks))):
            if norm(toks[k]).startswith(nw) or nw.startswith(norm(toks[k])):
                if norm(toks[k]) == nw:
                    w["word"] = toks[k]
                j = k + 1
                break
    return words


def _elevenlabs(text: str, out_path: Path, cfg: dict) -> tuple[Path, list[dict]]:
    voice_id = cfg.get("elevenlabs_voice_id") or env("ELEVENLABS_VOICE_ID")
    r = httpx.post(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}/with-timestamps",
        headers={"xi-api-key": env("ELEVENLABS_API_KEY", "")},
        json={"text": text, "model_id": cfg.get("elevenlabs_model", "eleven_multilingual_v2"),
              "voice_settings": {"stability": 0.4, "similarity_boost": 0.8, "speed": 1.1}},
        timeout=180,
    )
    r.raise_for_status()
    data = r.json()
    out_path = out_path.with_suffix(".mp3")
    out_path.write_bytes(base64.b64decode(data["audio_base64"]))
    al = data["alignment"]
    words, cur, start, end = [], "", None, 0.0
    for ch, s, e in zip(al["characters"], al["character_start_times_seconds"],
                        al["character_end_times_seconds"]):
        if ch.isspace():
            if cur:
                words.append({"word": cur, "start": start, "end": end})
            cur, start = "", None
            continue
        if start is None:
            start = s
        cur += ch
        end = e
    if cur:
        words.append({"word": cur, "start": start, "end": end})
    return out_path, words


def _offline(text: str, out_path: Path, lang: str = "en") -> tuple[Path, list[dict]]:
    """Solo para pruebas: espeak-ng + tiempos de palabra estimados (voz robótica)."""
    import subprocess

    wav = out_path.with_suffix(".wav")
    subprocess.run(["espeak-ng", "-v", "en-us" if lang == "en" else lang, "-s", "175", "-w", str(wav), text], check=True)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                "-of", "csv=p=0", str(wav)], capture_output=True, text=True).stdout)
    toks = text.split()
    weights = [len(t) + 2 + (6 if t[-1] in ".!?" else 3 if t[-1] in ",;:" else 0) for t in toks]
    scale, t, words = dur / sum(weights), 0.05, []
    for tok, w in zip(toks, weights):
        span = w * scale
        words.append({"word": tok, "start": t, "end": t + span * 0.8})
        t += span
    return wav, words
