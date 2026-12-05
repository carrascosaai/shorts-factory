"""Utilidades compartidas: rutas, configuración y almacenamiento JSONL."""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "config"
DATA = ROOT / "data"
OUT = ROOT / "out"

DATA.mkdir(exist_ok=True)
OUT.mkdir(exist_ok=True)

WEIGHTS = DATA / "format_weights.json"  # estado del optimizador (global, todos los canales)
LEARNINGS = DATA / "learnings.md"     # resumen de lo que funciona (se inyecta en los prompts)


def history(cid: str) -> Path:
    """Un registro por vídeo producido/subido en el canal cid."""
    (DATA / cid).mkdir(parents=True, exist_ok=True)
    return DATA / cid / "history.jsonl"


def metrics(cid: str) -> Path:
    """Último snapshot de analítica por vídeo del canal cid."""
    (DATA / cid).mkdir(parents=True, exist_ok=True)
    return DATA / cid / "metrics.jsonl"


def channels(enabled_only: bool = True) -> list[dict]:
    """Canales de config/channels.yaml; el master va primero. CHANNELS=en,es sobrescribe 'enabled'."""
    chs = load_yaml("channels.yaml")["channels"]
    forced = [c.strip() for c in os.environ.get("CHANNELS", "").split(",") if c.strip()]
    if forced:
        chs = [c for c in chs if c["id"] in forced]
    elif enabled_only:
        chs = [c for c in chs if c.get("enabled")]
    return sorted(chs, key=lambda c: not c.get("master"))


def master_channel() -> dict:
    return next(c for c in load_yaml("channels.yaml")["channels"] if c.get("master"))


def load_yaml(name: str) -> dict:
    with open(CONFIG / name, encoding="utf-8") as f:
        return yaml.safe_load(f)


def settings() -> dict:
    s = load_yaml("settings.yaml")
    # Overrides por variable de entorno (útil para pruebas y para GitHub Actions)
    if os.environ.get("TTS_PROVIDER"):
        s["tts"]["provider"] = os.environ["TTS_PROVIDER"]
    if os.environ.get("IMAGE_PROVIDER"):
        s["images"]["provider"] = os.environ["IMAGE_PROVIDER"]
    if os.environ.get("VIDEOS_PER_DAY"):
        s["production"]["videos_per_day"] = int(os.environ["VIDEOS_PER_DAY"])
    return s


def formats() -> dict:
    return load_yaml("formats.yaml")


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def append_jsonl(path: Path, row: dict) -> None:
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_jsonl(path: Path, rows: list[dict]) -> None:
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def env(name: str, default: str | None = None) -> str | None:
    v = os.environ.get(name)
    return v if v else default
