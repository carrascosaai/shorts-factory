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
    "thunder": "anoisesrc=d=2.6:c=brown:a=0.9,lowpass=f=420,volume=4,"
               "afade=t=in:d=0.02,afade=t=out:st=0.25:d=2.3",
    "swish": "anoisesrc=d=0.3:c=white:a=0.35,bandpass=f=2500:w=1800,afade=t=in:d=0.12,afade=t=out:st=0.12:d=0.18",
}

# sonido ambiente sintetizado según el "mood" del guion (sin derechos de autor)
AMBIENCE = {
    "rain": "anoisesrc=d=120:c=pink:a=0.5,highpass=f=400,lowpass=f=9000,volume=0.22",
    "bubbles": "anoisesrc=d=120:c=brown:a=0.8,lowpass=f=250,volume=0.5,"
               "tremolo=f=0.15:d=0.5",
    "snow": "anoisesrc=d=120:c=brown:a=0.7,bandpass=f=500:w=400,tremolo=f=0.12:d=0.7,volume=0.35",
    "dust": "anoisesrc=d=120:c=brown:a=0.6,bandpass=f=350:w=300,tremolo=f=0.1:d=0.6,volume=0.25",
    "embers": "anoisesrc=d=120:c=brown:a=0.6,lowpass=f=700,volume=0.3",
    "sparks": "anoisesrc=d=120:c=pink:a=0.4,bandpass=f=3000:w=2500,tremolo=f=9:d=0.8,volume=0.10",
}

# transición de entrada a cada plano según el tipo de golpe del beat
TRANSITIONS = {
    "impact": [("fadewhite", 0.22)],
    "thunder": [("fadewhite", 0.18)],
    "whoosh": [("smoothleft", 0.32), ("smoothup", 0.32), ("zoomin", 0.35), ("hblur", 0.30),
               ("slideup", 0.30), ("smoothright", 0.32)],
    "riser": [("circleopen", 0.45), ("radial", 0.40), ("zoomin", 0.45)],
    "swish": [("hblur", 0.25), ("smoothdown", 0.28)],
    "none": [("dissolve", 0.40), ("fade", 0.35)],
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


def build_ass_pop(words: list[dict], path: Path, W: int, H: int, font: str = "Montserrat",
                  highlight: set[str] | None = None) -> Path:
    """Estilo "pop" de los explicativos 3D virales: 1-3 palabras a la vez, centradas en mitad de
    la pantalla, gruesas y con contorno; números y palabras clave del guion ("highlight") en
    amarillo. Cada bloque entra con un pequeño rebote de escala."""
    hl = {re.sub(r"[^\w]", "", h.lower()) for h in (highlight or set())}
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Pop,{font} ExtraBold,84,&H00FFFFFF,&H00FFFFFF,&H00101010,&H90000000,0,0,0,0,100,100,1,0,1,6,3,5,80,80,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    groups, cur = [], []
    for w in words:
        cur.append(w)
        chars = sum(len(x["word"]) + 1 for x in cur)
        if w["word"][-1:] in ".!?,;:" or chars > 16 or len(cur) >= 3:
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    NUMS = {"one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven",
            "twelve", "fifteen", "eighteen", "twenty", "thirty", "forty", "fifty", "hundred", "thousand",
            "million", "billion", "never", "only", "nobody"}

    def word(t: str) -> str:
        bare = re.sub(r"[^\w]", "", t.lower())
        txt = t.upper().replace("{", "").replace("}", "")
        if any(c.isdigit() for c in bare) or bare in NUMS or bare in hl:
            return "{\\c&H2FD4FF&}" + txt + "{\\c&HFFFFFF&}"
        return txt

    lines = []
    for gi, g in enumerate(groups):
        s = g[0]["start"]
        e = groups[gi + 1][0]["start"] if gi + 1 < len(groups) else g[-1]["end"] + 0.4
        txt = " ".join(word(w["word"]) for w in g)
        anim = "{\\pos(%d,%d)\\fscx80\\fscy80\\t(0,90,\\fscx108\\fscy108)\\t(90,160,\\fscx100\\fscy100)}" % (W // 2, int(H * 0.56))
        lines.append(f"Dialogue: 0,{_ass_time(s)},{_ass_time(e)},Pop,,0,0,0,,{anim}{txt}")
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

    NUMS = {"one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven",
            "twelve", "fifteen", "twenty", "thirty", "forty", "fifty", "hundred", "thousand", "million",
            "billion", "trillion", "first", "second", "third", "half", "never", "every", "only", "nobody"}

    def key(t: str) -> bool:  # números y palabras de impacto se resaltan en amarillo
        w = re.sub(r"[^\w]", "", t.lower())
        return any(ch.isdigit() for ch in w) or w in NUMS

    lines = []
    for gi, g in enumerate(groups):
        g_end = groups[gi + 1][0]["start"] if gi + 1 < len(groups) else g[-1]["end"] + 0.4
        for wi, w in enumerate(g):
            s = w["start"]
            e = g[wi + 1]["start"] if wi + 1 < len(g) else g_end
            parts = []
            for wj, x in enumerate(g[: wi + 1]):
                col = r"\c&H3FD2FF&" if key(x["word"]) else r"\c&HFFFFFF&"
                if wj < wi:  # ya dicha: fina y atenuada
                    parts.append(r"{\fn%s Light%s\alpha&H00&\1a&H55&}" % (font, col) + clean(x["word"]))
                else:        # la que suena: blanca, más gruesa y con un fundido rápido solo en ella
                    parts.append(r"{\fn%s SemiBold%s\alpha&H80&\t(0,70,\alpha&H00&)}" % (font, col)
                                 + clean(x["word"]))
            lines.append(f"Dialogue: 0,{_ass_time(s)},{_ass_time(e)},Clean,,0,0,0,,{' '.join(parts)}")
    path.write_text(header + "\n".join(lines) + "\n", encoding="utf-8")
    return path


def _ken_burns(img: Path, dur: float, out: Path, i: int, W: int, H: int, fps: int) -> Path:
    """Movimiento de cámara suave con aceleración/frenada (ease in-out). Se escala la imagen a 2x
    antes del zoompan para evitar el temblor típico de los Ken Burns de ffmpeg."""
    frames = max(int(round(dur * fps)), 2)
    e = f"(0.5-0.5*cos(PI*on/{frames}))"  # 0→1 con suavizado
    moves = [
        (f"1.0+0.22*{e}", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"),                 # empuje lento
        (f"1.22-0.20*{e}", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"),                # retroceso
        ("1.18", f"(iw-iw/zoom)*{e}", "ih/2-(ih/zoom/2)"),                          # paneo →
        (f"1.12+0.10*{e}", "iw/2-(iw/zoom/2)", f"(ih-ih/zoom)*(1-{e})"),            # sube y acerca
        ("1.18", f"(iw-iw/zoom)*(1-{e})", "ih/2-(ih/zoom/2)"),                      # paneo ←
        (f"1.05+0.25*{e}", "iw/2-(iw/zoom/2)", f"(ih-ih/zoom)*0.35"),               # acerca arriba
    ]
    z, x, y = moves[i % len(moves)]
    vf = (f"scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase:flags=lanczos,"
          f"crop={W * 2}:{H * 2},"
          f"zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s={W}x{H}:fps={fps},"
          f"eq=contrast=1.07:saturation=1.15,format=yuv420p")
    _run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(img), "-vf", vf,
          "-frames:v", str(frames), "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", str(out)])
    return out


def _join_with_transitions(clips: list[Path], lens: list[float], ends: list[float],
                           trans: list[tuple[str, float]], out: Path, fps: int) -> Path:
    """Encadena los planos con xfade. La transición k queda centrada en el final del beat k."""
    inputs, fc, prev, acc = [], [], "[0:v]", lens[0]
    for c in clips:
        inputs += ["-i", str(c)]
    for k in range(1, len(clips)):
        name, T = trans[k]
        offset = max(ends[k - 1] - T / 2, 0.05)
        offset = min(offset, acc - T - 0.01)
        lab = f"[v{k}]"
        fc.append(f"{prev}[{k}:v]xfade=transition={name}:duration={T}:offset={offset:.3f}{lab}")
        prev, acc = lab, offset + lens[k]
    fc.append(f"{prev}fps={fps},format=yuv420p[vout]")
    _run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(fc),
          "-map", "[vout]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", str(out)])
    return out


def render(beats: list[dict], images: list[Path], audio: Path, words: list[dict], workdir: Path,
           out_path: Path, font: str = "DejaVu Sans", mood: str = "none",
           scene: str | None = None, caption_style: str | None = None,
           highlight: list[str] | None = None) -> Path:
    """scene: si se da, el vídeo base es una escena 3D programada (assets/scenes/<scene>.js)
    en vez de imágenes IA."""
    cfg = dict(settings()["render"])
    if caption_style:
        cfg["caption_style"] = caption_style
    cfg["_highlight"] = highlight or []
    W, H, fps = cfg["width"], cfg["height"], cfg["fps"]
    total = (words[-1]["end"] if words else 30.0) + 0.25
    times = beat_times(beats, words, total)
    if scene:
        from . import scene3d
        silent = scene3d.render_scene(scene, [s for s, _ in times], total, workdir / "video_silent.mp4",
                                      W, H, fps)
        return _finish(beats, times, words, audio, silent, workdir, out_path, total, font, mood, cfg)

    rnd = random.Random(len(words))
    trans = [("none", 0.0)] + [rnd.choice(TRANSITIONS.get(b.get("sfx", "none"), TRANSITIONS["none"]))
                               for b in beats[1:]]
    ends = [e for _, e in times]
    clips, lens = [], []
    for i, ((s, e), img) in enumerate(zip(times, images)):
        lead = trans[i][1] / 2 if i > 0 else 0.0          # entra antes por la transición
        tail = trans[i + 1][1] / 2 + 0.05 if i + 1 < len(times) else 0.0
        L = (e - s) + lead + tail
        lens.append(L)
        clip = workdir / f"clip_{i:02d}.mp4"
        try:
            if not cfg.get("parallax", True):
                raise RuntimeError("parallax desactivado")
            from . import parallax
            clips.append(parallax.render_clip(img, L, clip, i, W, H, fps))
        except Exception as ex:  # sin modelo de profundidad: movimiento clásico
            if cfg.get("parallax", True):
                print(f"[render] parallax no disponible ({ex}); uso Ken Burns")
            clips.append(_ken_burns(img, L, clip, i, W, H, fps))
    silent = workdir / "video_silent.mp4"
    _join_with_transitions(clips, lens, ends, trans, silent, fps)
    return _finish(beats, times, words, audio, silent, workdir, out_path, total, font, mood, cfg)


def _finish(beats, times, words, audio, silent, workdir, out_path, total, font, mood, cfg) -> Path:
    """Subtítulos + capa animada + voz, efectos, ambiente y música sobre el vídeo base."""
    W, H, fps = cfg["width"], cfg["height"], cfg["fps"]

    style = cfg.get("caption_style", "clean")
    if style == "pop":
        ass = build_ass_pop(words, workdir / "subs.ass", W, H, cfg.get("caption_font", "Montserrat"),
                            set(cfg.get("_highlight", [])))
    elif style == "clean":
        ass = build_ass_clean(words, workdir / "subs.ass", W, H, cfg.get("caption_font", "Montserrat"))
    else:
        ass = build_ass(words, workdir / "subs.ass", W, H, font)

    # --- audio: voz + sfx + música ---
    inputs = ["-i", str(silent), "-i", str(audio)]
    filters, mix = [], ["[1:a]volume=1.0[voice]"]
    labels = ["[voice]"]
    n_in = 2
    video_chain = f"[0:v]vignette=PI/5,noise=alls=5:allf=t,ass='{ass.as_posix()}'[vout]"
    if cfg.get("motion_layer", True):  # capa animada por código encima de las imágenes
        from . import motion
        ov = motion.render_overlay(motion.build_plan(beats, times, words, mood, total),
                                   workdir / "overlay.mov", W, H, fps)
        inputs += ["-i", str(ov)]
        video_chain = (f"[0:v]vignette=PI/5,noise=alls=5:allf=t[base];"
                       f"[base][2:v]overlay=format=auto:shortest=1,ass='{ass.as_posix()}'[vout]")
        n_in = 3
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
    amb = AMBIENCE.get(mood)
    if amb:
        inputs += ["-f", "lavfi", "-i", amb]
        filters.append(f"[{n_in}:a]aformat=sample_rates=44100:channel_layouts=stereo,"
                       f"afade=t=in:d=0.8[amb]")
        labels.append("[amb]")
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
        video_chain,
    ])
    _run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", fc,
          "-map", "[vout]", "-map", "[aout]", "-t", f"{total:.2f}",
          "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
          "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-movflags", "+faststart", str(out_path)])
    return out_path
