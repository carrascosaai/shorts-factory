"""CLI de la fábrica.

  python -m factory.main auth --client-secret client_secret.json --channel en   # una vez por canal
  python -m factory.main produce --count 1 [--no-upload]           # crea (y sube) vídeos
  python -m factory.main analyze                                   # métricas + pesos + aprendizajes
  python -m factory.main daily                                     # lo que ejecuta GitHub Actions
  python -m factory.main demo --script examples/demo_script.json   # render sin LLM ni subida
  python -m factory.main make --script guion.json --publish [--at auto|ISO]   # render + Buffer
"""
from __future__ import annotations

import argparse
import json
import re
import traceback
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import optimizer, render, visuals, voice, youtube
from .common import OUT, append_jsonl, channels, formats, history, now_utc, read_jsonl, settings


def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60]


def publish_slots(channel: dict, n: int) -> list[str]:
    """Próximas n horas de publicación libres del canal (ISO UTC), al menos 45 min en el futuro."""
    taken = {h.get("publish_at") for h in read_jsonl(history(channel["id"]))}
    now = now_utc() + timedelta(minutes=45)
    slots = []
    for day in range(0, 4):
        base = (now + timedelta(days=day)).date()
        for hm in sorted(channel.get("slots_utc") or settings()["upload"]["slots_utc"]):
            hh, mm = map(int, hm.split(":"))
            t = datetime(base.year, base.month, base.day, hh, mm, tzinfo=timezone.utc)
            iso = t.isoformat().replace("+00:00", "Z")
            if t > now and iso not in taken and iso not in slots:
                slots.append(iso)
    slots.sort()
    return slots[:n]


def make_images(script: dict, workdir: Path) -> list[Path]:
    workdir.mkdir(parents=True, exist_ok=True)
    if script.get("render_mode") == "scene3d":  # escena 3D programada: no hacen falta imágenes IA
        return []
    style = formats()["channel"]["visual_style"]
    return [visuals.generate(b["image_prompt"], workdir / f"img_{i:02d}.jpg", style)
            for i, b in enumerate(script["beats"])]


def build_video(script: dict, images: list[Path], workdir: Path, channel: dict) -> tuple[Path, float]:
    """Voz + montaje para un canal. Las imágenes se generan una vez y se reutilizan en todos los idiomas."""
    workdir.mkdir(parents=True, exist_ok=True)
    (workdir / "script.json").write_text(json.dumps(script, indent=2, ensure_ascii=False))
    narration = " ".join(b["narration"].strip() for b in script["beats"])
    audio, words = voice.synthesize(narration, workdir / "voice.mp3", channel)
    (workdir / "words.json").write_text(json.dumps(words, ensure_ascii=False))
    out = workdir / "final.mp4"
    render.render(script["beats"], images, audio, words, workdir, out,
                  font=channel.get("font_name", "DejaVu Sans"), mood=script.get("mood", "none"),
                  scene=script.get("scene") if script.get("render_mode") == "scene3d" else None,
                  caption_style=script.get("caption_style"), highlight=script.get("highlight"))
    return out, round(words[-1]["end"] + 0.25, 2)


def description_for(script: dict, channel: dict) -> str:
    tags = [t.lstrip("#").replace(" ", "") for t in script["hashtags"][:5]]
    tags += [t for t in channel.get("hashtags_extra", []) if t not in tags]
    return f"{script['description']}\n\n" + " ".join("#" + t for t in tags)


def produce(count: int, upload: bool = True) -> list[dict]:
    """count = vídeos maestros. Cada uno sale en todos los canales activos (localizado)."""
    chs = channels()
    cfg = settings()["upload"]
    max_uploads = cfg["daily_quota_units"] // cfg["upload_cost_units"]
    uploading = [c for c in chs if upload and youtube.configured(c["id"])]
    if uploading and count * len(uploading) > max_uploads:
        new = max(1, max_uploads // len(uploading))
        print(f"[!] Cuota API compartida por todos los canales: máx. {max_uploads} subidas/día. "
              f"{len(uploading)} canales -> {new} vídeos por canal. Solicita ampliación (docs/CONECTAR_YOUTUBE.md).")
        count = new
    from .writer import localize_script, produce_script

    slots = {c["id"]: publish_slots(c, count) for c in chs}
    results = []
    for i, fmt in enumerate(optimizer.pick_formats(count)):
        try:
            master, verdict = produce_script(fmt)
        except Exception:
            traceback.print_exc()
            continue
        base = OUT / now_utc().strftime("%Y-%m-%d") / f"{now_utc().strftime('%H%M%S')}-{slugify(master['title'])}"
        try:
            images = make_images(master, base / "images")
        except Exception:
            traceback.print_exc()
            continue
        group = slugify(master["title"])
        for ch in chs:
            cid = ch["id"]
            try:
                script = master if ch.get("master") else localize_script(master, ch)
                video, dur = build_video(script, images, base / cid, ch)
                rec = {"created_at": now_utc().isoformat(), "channel": cid, "group": group,
                       "format_id": fmt["id"], "title": script["title"], "hook": script["hook"],
                       "duration": dur, "judge": verdict["overall"],
                       "path": str(video.relative_to(OUT.parent))}
                if ch in uploading:
                    pub = slots[cid][i] if i < len(slots[cid]) else None
                    rec["video_id"] = youtube.upload(cid, ch["language"], video, script["title"],
                                                     description_for(script, ch), script["hashtags"], pub)
                    rec["publish_at"] = pub
                    print(f"[✓] [{cid}] Subido {rec['video_id']} programado {pub}: {script['title']}")
                else:
                    print(f"[✓] [{cid}] Renderizado (sin subir): {video}")
                append_jsonl(history(cid), rec)
                results.append(rec)
            except Exception:  # un idioma fallido no detiene al resto
                traceback.print_exc()
    return results


def make(script_path: str, publish: bool, at: str | None) -> dict:
    """Guion ya escrito (por Claude en la tarea diaria) -> vídeo -> publicación vía Buffer."""
    from . import buffer
    script = json.loads(Path(script_path).read_text())
    ch = next(c for c in channels() if c.get("master"))
    slug = f"{now_utc().strftime('%Y%m%d-%H%M')}-{slugify(script['title'])}"
    base = OUT / now_utc().strftime("%Y-%m-%d") / slug
    images = make_images(script, base / "images")
    video, dur = build_video(script, images, base / ch["id"], ch)
    rec = {"created_at": now_utc().isoformat(), "channel": ch["id"], "group": slugify(script["title"]),
           "format_id": script.get("format_id"), "title": script["title"], "hook": script["hook"],
           "duration": dur, "path": str(video.relative_to(OUT.parent)), "render_mode": script.get("render_mode", "images")}
    if publish:
        if video.stat().st_size > 60e6:  # GitHub raw admite <100 MB; Buffer/YouTube van mejor ligeros
            import subprocess
            small = video.with_name("upload.mp4")
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(video), "-c:v", "libx264", "-preset", "slow",
                            "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                            "-movflags", "+faststart", str(small)], check=True)
            video = small
        due = publish_slots(ch, 1)[0] if at == "auto" else at
        rec.update(buffer.publish(video, script["title"], description_for(script, ch), slug=slug, due_at=due,
                                  synthetic_realistic=script.get("render_mode") != "scene3d"))
        rec["publish_at"] = due
        print(f"[✓] En Buffer, publicación {due or 'inmediata'}: {script['title']}")
    append_jsonl(history(ch["id"]), rec)
    print(json.dumps(rec, indent=1, ensure_ascii=False))
    return rec


def analyze() -> None:
    if not any(youtube.configured(c["id"]) for c in channels()):
        print("YouTube no configurado; omito analítica.")
        return
    n = optimizer.refresh_metrics()
    state = optimizer.update_weights()
    print(f"Métricas de {n} vídeos. Pesos: {json.dumps(state['weights'], indent=1)}")
    if state.get("retired"):
        print(f"Formatos retirados: {state['retired']}")
    print(optimizer.write_learnings())


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("auth")
    a.add_argument("--client-secret", required=True)
    a.add_argument("--channel", default="en", help="id del canal en config/channels.yaml")
    p = sub.add_parser("produce")
    p.add_argument("--count", type=int, default=1)
    p.add_argument("--no-upload", action="store_true")
    sub.add_parser("analyze")
    sub.add_parser("daily")
    m = sub.add_parser("make")
    m.add_argument("--script", required=True)
    m.add_argument("--publish", action="store_true")
    m.add_argument("--at", default=None, help="auto = siguiente hueco libre; ISO UTC; vacío = ya")
    d = sub.add_parser("demo")
    d.add_argument("--script", required=True)
    args = ap.parse_args()

    if args.cmd == "auth":
        youtube.auth_local(args.client_secret, args.channel)
    elif args.cmd == "produce":
        produce(args.count, upload=not args.no_upload)
    elif args.cmd == "analyze":
        analyze()
    elif args.cmd == "daily":
        try:
            analyze()
        except Exception:
            traceback.print_exc()
        produce(settings()["production"]["videos_per_day"])
    elif args.cmd == "make":
        make(args.script, args.publish, args.at)
    elif args.cmd == "demo":
        script = json.loads(Path(args.script).read_text())
        base = OUT / "demo" / slugify(script["title"])
        images = make_images(script, base / "images")
        for ch in channels():
            sc = script if ch.get("master") else script.get("localized", {}).get(ch["id"])
            if not sc:
                print(f"[{ch['id']}] sin versión localizada en el JSON de demo; omitido")
                continue
            out, dur = build_video(sc, images, base / ch["id"], ch)
            print(f"Demo [{ch['id']}]: {out} ({dur}s)")


if __name__ == "__main__":
    main()
