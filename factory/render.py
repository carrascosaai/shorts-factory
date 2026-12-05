"""Montaje automático 9:16 con ffmpeg.

- Cada beat = una imagen con movimiento (zoom/paneo tipo Ken Burns) sincronizada con su narración.
- Subtítulos grandes, 1-3 palabras a la vez, palabra activa resaltada (estilo "karaoke").
- Efectos de sonido sintetizados (whoosh / impact / riser) en los cortes; música de fondo opcional.
- Sin silencios: el vídeo termina 0,25 s después de la última palabra (favorece el bucle).
"""
from __future__ import annotations

import random
import re
import subprocess
from pathlib import Path

from .common import ROOT, settings

SFX_RECIPES = {
    "whoosh": "anoisesrc=d=0.45:c=pink:a=0.6,highpass=f=700,lowpass=f=6000,"
              "afade=t=in:d=0.18,afade=t=out:st=0.18:d=0.27",
    "impact": "sine=f=50:d=0.7,volume=3,afade=t=out:st=0.03:d=0.65",
    "riser": "aevalsrc='0.25*sin(2*PI*(180+500*t)*t)':d=0.9:s=44100,afade=t=in:d=0.85",
}


def _run(cmd: list[str]) -> None:
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"ffmpeg falló:\n{' '.join(cmd)}\n{p.stderr[-3000:]}")


def _norm(w: str) -> str:
    return re.sub(r"[^\w']", "", w.lower())


def beat_times(beats: list[dict], words: list[dict], total: float) -> list[tuple[float, float]]:
    """Asigna a cada beat [inicio, fin] usando los tiempos de palabra de la TTS."""
    counts = [len([w for w in b["narration"].split() if _norm(w)]) for b in beats]
    times, idx = [], 0
    n = len(words)
    for i, c in enumerate(counts):
        start = 0.0 if i == 0 else words[min(idx, n - 1)]["start"]
        idx += c
        end = total if i == len(counts) - 1 else words[min(idx, n - 1)]["start"]
        times.append((start, max(end, start + 0.6)))
    return times


def _ass_time(t: float) -> str:
    h, rem = divmod(max(t, 0), 3600)
    m, s = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def build_ass(words: list[dict], path: Path, W: int, H: int, font: str = "DejaVu Sans") -> Path:
    """Subtítulos: grupos de hasta 3 palabras; la palabra que suena va en amarillo y algo mayor."""
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Main,{font},104,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,7,3,5,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    groups, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) == 3 or w["word"][-1:] in ".,!?;:" or (w["end"] - cur[0]["start"]) > 1.0:
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)

    lines = []
    for gi, g in enumerate(groups):
        g_end = groups[gi + 1][0]["start"] if gi + 1 < len(groups) else g[-1]["end"] + 0.25
        for wi, w in enumerate(g):
            s = w["start"]
            e = g[wi + 1]["start"] if wi + 1 < len(g) else g_end
            parts = []
            for wj, x in enumerate(g):
                txt = x["word"].upper().replace("{", "").replace("}", "")
                if wj == wi:
                    parts.append(r"{\c&H00F2FF&\fscx112\fscy112}" + txt + r"{\c&HFFFFFF&\fscx100\fscy100}")
                else:
                    parts.append(txt)
            pop = r"{\pos(%d,%d)}" % (W // 2, int(H * 0.62))
            if wi == 0:
                pop += r"{\fscx80\fscy80\t(0,80,\fscx100\fscy100)}"
            lines.append(f"Dialogue: 0,{_ass_time(s)},{_ass_time(e)},Main,,0,0,0,,{pop}{' '.join(parts)}")
    path.write_text(header + "\n".join(lines) + "\n", encoding="utf-8")
    return path


def build_ass_clean(words: list[dict], path: Path, W: int, H: int, font: str = "Montserrat") -> Path:
    """Estilo "explicativo limpio": minúsculas finas en la parte alta. Las palabras van
    apareciendo a medida que se dicen; las ya dichas se atenúan y la actual va en blanco
    intenso y algo más gruesa. Frases cortas (máx. 2 líneas) que se cortan en la puntuación."""
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Clean,{font} Medium,72,&H00FFFFFF,&H00FFFFFF,&H50000000,&H80000000,0,0,0,0,100,100,0,0,1,3,2,8,90,90,{int(H * 0.17)},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    # frases: cortar en puntuación fuerte, o a ~30 caracteres / 6 palabras
    groups, cur = [], []
    for w in words:
        cur.append(w)
        chars = sum(len(x["word"]) + 1 for x in cur)
        if w["word"][-1:] in ".!?" or (w["word"][-1:] in ",;:" and len(cur) >= 3) \
                or chars > 30 or len(cur) >= 6:
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)

    def clean(t: str) -> str:
        return t.lower().replace("{", "").replace("}", "")

    lines = []
    for gi, g in enumerate(groups):
        g_end = groups[gi + 1][0]["start"] if gi + 1 < len(groups) else g[-1]["end"] + 0.4
        for wi, w in enumerate(g):
            s = w["start"]
            e = g[wi + 1]["start"] if wi + 1 < len(g) else g_end
            parts = []
            for wj, x in enumerate(g[: wi + 1]):
                if wj < wi:  # ya dicha: fina y atenuada
                    parts.append(r"{\fn%s Light\alpha&H00&\1a&H55&}" % font + clean(x["word"]))
                else:        # la que suena: blanca, más gruesa y con un fundido rápido solo en ella
                    parts.append(r"{\fn%s SemiBold\alpha&H80&\t(0,70,\alpha&H00&)}" % font + clean(x["word"]))
            lines.append(f"Dialogue: 0,{_ass_time(s)},{_ass_time(e)},Clean,,0,0,0,,{' '.join(parts)}")
    path.write_text(header + "\n".join(lines) + "\n", encoding="utf-8")
    return path


def _ken_burns(img: Path, dur: float, out: Path, i: int, W: int, H: int, fps: int) -> Path:
    frames = max(int(dur * fps), 1)
    mode = i % 4
    z = "min(1+0.0009*on,1.25)" if mode in (0, 2) else "max(1.25-0.0009*on,1.0)"
    x = {0: "iw/2-(iw/zoom/2)", 1: "iw/2-(iw/zoom/2)",
         2: "(iw-iw/zoom)*on/%d" % frames, 3: "(iw-iw/zoom)*(1-on/%d)" % frames}[mode]
    vf = (f"scale={int(W * 1.5)}:{int(H * 1.5)}:force_original_aspect_ratio=increase,"
          f"crop={int(W * 1.5)}:{int(H * 1.5)},"
          f"zoompan=z='{z}':x='{x}':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={fps},"
          f"eq=contrast=1.06:saturation=1.12,format=yuv420p")
    _run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(img), "-vf", vf,
          "-frames:v", str(frames), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", str(out)])
    return out


def render(beats: list[dict], images: list[Path], audio: Path, words: list[dict], workdir: Path,
           out_path: Path, font: str = "DejaVu Sans") -> Path:
    cfg = settings()["render"]
    W, H, fps = cfg["width"], cfg["height"], cfg["fps"]
    total = (words[-1]["end"] if words else 30.0) + 0.25
    times = beat_times(beats, words, total)

    clips = []
    for i, ((s, e), img) in enumerate(zip(times, images)):
        clips.append(_ken_burns(img, e - s, workdir / f"clip_{i:02d}.mp4", i, W, H, fps))
    concat_list = workdir / "clips.txt"
    concat_list.write_text("".join(f"file '{c.name}'\n" for c in clips))
    silent = workdir / "video_silent.mp4"
    _run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat_list),
          "-c", "copy", str(silent)])

    if cfg.get("caption_style", "clean") == "clean":
        ass = build_ass_clean(words, workdir / "subs.ass", W, H, cfg.get("caption_font", "Montserrat"))
    else:
        ass = build_ass(words, workdir / "subs.ass", W, H, font)

    # --- audio: voz + sfx + música ---
    inputs = ["-i", str(silent), "-i", str(audio)]
    filters, mix = [], ["[1:a]volume=1.0[voice]"]
    labels = ["[voice]"]
    n_in = 2
    for i, (b, (s, _)) in enumerate(zip(beats, times)):
        kind = b.get("sfx", "none")
        if i == 0 and kind == "none":
            kind = "impact"  # golpe en el primer frame: refuerza el gancho
        if kind not in SFX_RECIPES:
            continue
        inputs += ["-f", "lavfi", "-i", SFX_RECIPES[kind]]
        delay = int(max(s - (0.25 if kind == "whoosh" else 0), 0) * 1000)
        filters.append(f"[{n_in}:a]aformat=sample_rates=44100:channel_layouts=stereo,"
                       f"adelay={delay}|{delay},volume=0.55[s{i}]")
        labels.append(f"[s{i}]")
        n_in += 1
    music_dir = ROOT / cfg.get("music_dir", "assets/music")
    tracks = sorted(music_dir.glob("*.mp3")) + sorted(music_dir.glob("*.wav")) if music_dir.exists() else []
    if tracks:
        inputs += ["-stream_loop", "-1", "-i", str(random.choice(tracks))]
        filters.append(f"[{n_in}:a]aformat=sample_rates=44100:channel_layouts=stereo,"
                       f"volume={cfg.get('music_volume', 0.1)}[mus]")
        labels.append("[mus]")
        n_in += 1
    fc = ";".join(mix + filters + [
        f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0:duration=first,"
        f"alimiter=limit=0.95,atrim=0:{total:.2f}[aout]",
        f"[0:v]ass='{ass.as_posix()}'[vout]",
    ])
    _run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", fc,
          "-map", "[vout]", "-map", "[aout]", "-t", f"{total:.2f}",
          "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
          "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-movflags", "+faststart", str(out_path)])
    return out_path
