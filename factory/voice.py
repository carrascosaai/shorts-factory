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
    if cfg["provider"] == "chatterbox":
        return _chatterbox(text, out_path, cfg)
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


# ---------------------------------------------------------------------------
# Chatterbox (GRATIS, local, código abierto): la voz más natural sin pagar.
# Se genera frase a frase (más estable), se une y se sacan los tiempos de palabra
# con faster-whisper, alineados después con el texto exacto del guion.
# ---------------------------------------------------------------------------
_CB_MODEL = None
_WHISPER = None


def _chatterbox(text: str, out_path: Path, cfg: dict) -> tuple[Path, list[dict]]:
    import re
    import subprocess

    import numpy as np
    import soundfile as sf
    import torch

    global _CB_MODEL
    if _CB_MODEL is None:
        from chatterbox.tts import ChatterboxTTS
        torch.set_num_threads(max(1, (__import__("os").cpu_count() or 2)))
        _CB_MODEL = ChatterboxTTS.from_pretrained(device="cuda" if torch.cuda.is_available() else "cpu")
    m = _CB_MODEL
    sentences = [x.strip() for x in re.split(r"(?<=[.!?])\s+", text) if x.strip()]
    gap = np.zeros(int(m.sr * cfg.get("chatterbox_gap", 0.12)), dtype=np.float32)
    parts = []
    for i, snt in enumerate(sentences):
        torch.manual_seed(cfg.get("chatterbox_seed", 7) + i)
        kw = dict(exaggeration=cfg.get("chatterbox_exaggeration", 0.5),
                  cfg_weight=cfg.get("chatterbox_cfg", 0.5))
        if cfg.get("chatterbox_voice_ref"):
            kw["audio_prompt_path"] = cfg["chatterbox_voice_ref"]
        wav = m.generate(snt, **kw).squeeze(0).cpu().numpy().astype(np.float32)
        wav = _trim_silence(wav, m.sr)
        parts += [wav, gap]
    raw = out_path.with_suffix(".raw.wav")
    sf.write(raw, np.concatenate(parts[:-1]), m.sr)
    wav_out = out_path.with_suffix(".wav")
    speed = float(cfg.get("chatterbox_speed", 1.0))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-af",
                    f"highpass=f=70,equalizer=f=180:t=q:w=1:g=1.5,equalizer=f=3200:t=q:w=1.2:g=3,"
                    f"acompressor=threshold=-21dB:ratio=3:attack=4:release=90:makeup=2,"
                    f"atempo={speed},loudnorm=I=-14:TP=-1.2:LRA=6", "-ar", "44100", str(wav_out)],
                   check=True)
    raw.unlink(missing_ok=True)
    return wav_out, _align_words(wav_out, text)


def _trim_silence(wav, sr, thr=0.012):
    import numpy as np

    idx = np.where(np.abs(wav) > thr)[0]
    if len(idx) == 0:
        return wav
    a, b = max(idx[0] - int(0.03 * sr), 0), min(idx[-1] + int(0.08 * sr), len(wav))
    return wav[a:b]


def _align_words(audio: Path, text: str) -> list[dict]:
    """Tiempos por palabra con faster-whisper, re-etiquetados con las palabras exactas del guion
    (whisper puede escribir números o nombres distinto: los subtítulos usan siempre el guion)."""
    import difflib
    import re

    import librosa

    global _WHISPER
    if _WHISPER is None:
        from faster_whisper import WhisperModel
        _WHISPER = WhisperModel("base.en", device="cpu", compute_type="int8")
    y, _ = librosa.load(str(audio), sr=16000)
    segs, _ = _WHISPER.transcribe(y, word_timestamps=True, language="en")
    heard = [{"word": w.word.strip(), "start": w.start, "end": w.end} for s in segs for w in s.words]
    norm = lambda w: re.sub(r"[^\w]", "", w.lower())
    toks = text.split()
    a, b = [norm(t) for t in toks], [norm(h["word"]) for h in heard]
    times: list[tuple[float, float] | None] = [None] * len(toks)
    for blk in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        tag, i1, i2, j1, j2 = blk
        if tag == "equal" or (tag == "replace" and i2 - i1 == j2 - j1):
            for k in range(i2 - i1):
                times[i1 + k] = (heard[j1 + k]["start"], heard[j1 + k]["end"])
        elif tag == "replace" and j2 > j1:  # reparte el tramo oído entre las palabras del guion
            s0, e0 = heard[j1]["start"], heard[j2 - 1]["end"]
            n = i2 - i1
            for k in range(n):
                times[i1 + k] = (s0 + (e0 - s0) * k / n, s0 + (e0 - s0) * (k + 1) / n)
    # huecos sin tiempo: interpolar entre vecinos
    total = heard[-1]["end"] if heard else len(toks) * 0.35
    for k, t in enumerate(times):
        if t is None:
            prev = next((times[j][1] for j in range(k - 1, -1, -1) if times[j]), 0.0)
            nxt = next((times[j][0] for j in range(k + 1, len(toks)) if times[j]), total)
            times[k] = (prev, max(prev + 0.05, min(nxt, prev + 0.4)))
    return [{"word": tok, "start": float(s), "end": float(e)} for tok, (s, e) in zip(toks, times)]
