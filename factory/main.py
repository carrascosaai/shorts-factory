"""CLI de la fábrica.

  python -m factory.main auth --client-secret client_secret.json   # una vez, en tu PC
  python -m factory.main produce --count 1 [--no-upload]           # crea (y sube) vídeos
  python -m factory.main analyze                                   # métricas + pesos + aprendizajes
  python -m factory.main daily                                     # lo que ejecuta GitHub Actions
  python -m factory.main demo --script examples/demo_script.json   # render sin LLM ni subida
"""
from __future__ import annotations

import argparse
import json
import re
import traceback
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import optimizer, render, visuals, voice, youtube
from .common import HISTORY, OUT, append_jsonl, formats, now_utc, read_jsonl, settings


def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60]


def publish_slots(n: int) -> list[str]:
    """Próximas n horas de publicación libres (ISO UTC), al menos 45 min en el futuro."""
    cfg = settings()["upload"]
    taken = {h.get("publish_at") for h in read_jsonl(HISTORY)}
    now = now_utc() + timedelta(minutes=45)
    slots = []
    for day in range(0, 4):
        base = (now + timedelta(days=day)).date()
        for hm in sorted(cfg["slots_utc"]):
            hh, mm = map(int, hm.split(":"))
            t = datetime(base.year, base.month, base.day, hh, mm, tzinfo=timezone.utc)
            iso = t.isoformat().replace("+00:00", "Z")
            if t > now and iso not in taken and iso not in slots:
                slots.append(iso)
    slots.sort()
    return slots[:n]


def build_video(script: dict, workdir: Path) -> tuple[Path, float]:
    workdir.mkdir(parents=True, exist_ok=True)
    (workdir / "script.json").write_text(json.dumps(script, indent=2, ensure_ascii=False))
    narration = " ".join(b["narration"].strip() for b in script["beats"])
    audio, words = voice.synthesize(narration, workdir / "voice.mp3")
    (workdir / "words.json").write_text(json.dumps(words))
    style = formats()["channel"]["visual_style"]
    images = [visuals.generate(b["image_prompt"], workdir / f"img_{i:02d}.jpg", style)
              for i, b in enumerate(script["beats"])]
    out = workdir / "final.mp4"
    render.render(script["beats"], images, audio, words, workdir, out)
    return out, round(words[-1]["end"] + 0.25, 2)


def description_for(script: dict) -> str:
    tags = " ".join("#" + t.lstrip("#").replace(" ", "") for t in script["hashtags"][:5])
    note = ""
    if script.get("is_fiction_or_hypothetical"):
        note = "\n\nThis is a hypothetical scenario / fictional story for entertainment, based on real science where stated."
    return f"{script['description']}{note}\n\n{tags} #shorts"


def produce(count: int, upload: bool = True) -> list[dict]:
    cfg = settings()["upload"]
    max_uploads = cfg["daily_quota_units"] // cfg["upload_cost_units"]
    if upload and youtube.configured() and count > max_uploads:
        print(f"[!] Cuota API: máx. {max_uploads} subidas/día. Reduciendo {count} -> {max_uploads}. "
              "Solicita ampliación de cuota (ver docs/CONECTAR_YOUTUBE.md).")
        count = max_uploads
    from .writer import produce_script

    slots = publish_slots(count)
    results = []
    for i, fmt in enumerate(optimizer.pick_formats(count)):
        try:
            script, verdict = produce_script(fmt)
            wd = OUT / now_utc().strftime("%Y-%m-%d") / f"{now_utc().strftime('%H%M%S')}-{slugify(script['title'])}"
            video, dur = build_video(script, wd)
            rec = {"created_at": now_utc().isoformat(), "format_id": fmt["id"], "title": script["title"],
                   "hook": script["hook"], "duration": dur, "judge": verdict["overall"],
                   "path": str(video.relative_to(OUT.parent))}
            if upload and youtube.configured():
                pub = slots[i] if i < len(slots) else None
                rec["video_id"] = youtube.upload(video, script["title"], description_for(script),
                                                 script["hashtags"], pub)
                rec["publish_at"] = pub
                print(f"[✓] Subido {rec['video_id']} programado {pub}: {script['title']}")
            else:
                print(f"[✓] Renderizado (sin subir): {video}")
            append_jsonl(HISTORY, rec)
            results.append(rec)
        except Exception:  # un vídeo fallido no detiene el lote
            traceback.print_exc()
    return results


def analyze() -> None:
    if not youtube.configured():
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
    p = sub.add_parser("produce")
    p.add_argument("--count", type=int, default=1)
    p.add_argument("--no-upload", action="store_true")
    sub.add_parser("analyze")
    sub.add_parser("daily")
    d = sub.add_parser("demo")
    d.add_argument("--script", required=True)
    args = ap.parse_args()

    if args.cmd == "auth":
        youtube.auth_local(args.client_secret)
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
    elif args.cmd == "demo":
        script = json.loads(Path(args.script).read_text())
        out, dur = build_video(script, OUT / "demo" / slugify(script["title"]))
        print(f"Demo: {out} ({dur}s)")


if __name__ == "__main__":
    main()
