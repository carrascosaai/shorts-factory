"""Bucle de aprendizaje: analítica -> puntuación por vídeo -> pesos por formato -> aprendizajes.

Puntuación de un vídeo (solo vídeos con >= 48 h):
  45 % porcentaje medio visto (retención; >100 % = repeticiones)
  25 % ratio engagedViews/views (proxy de "se quedó a verlo" vs "deslizó")
  20 % log(visualizaciones) relativo al canal
  10 % suscriptores por cada 1.000 visualizaciones
Selección de formatos: UCB1 (explota lo que funciona y sigue explorando lo poco probado).
Un formato con >= 10 vídeos y media < 60 % del mejor se retira automáticamente.
"""
from __future__ import annotations

import json
import math
import random
from datetime import datetime, timedelta, timezone

from .common import (LEARNINGS, WEIGHTS, append_jsonl, channels, formats, history, metrics, now_utc,
                     read_jsonl, write_jsonl)


def _f(x) -> float:
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def _score_channel(cid: str) -> list[dict]:
    hist = read_jsonl(history(cid))
    latest = {m["video_id"]: m for m in read_jsonl(metrics(cid))}
    cutoff = now_utc() - timedelta(hours=48)
    rows = []
    for h in hist:
        vid = h.get("video_id")
        m = latest.get(vid)
        if not vid or not m:
            continue
        pub = datetime.fromisoformat((h.get("publish_at") or h["created_at"]).replace("Z", "+00:00"))
        if pub.tzinfo is None:
            pub = pub.replace(tzinfo=timezone.utc)
        if pub > cutoff:
            continue
        views = _f(m.get("views"))
        rows.append({**h, "channel": cid, "metrics": m, "views": views,
                     "avp": _f(m.get("averageViewPercentage")),
                     "engaged_ratio": (_f(m.get("engagedViews")) / views) if views and m.get("engagedViews") is not None else None,
                     "subs_per_k": _f(m.get("subscribersGained")) / views * 1000 if views else 0})
    if not rows:
        return []
    # visualizaciones normalizadas DENTRO de cada canal (un canal nuevo no se compara con uno grande)
    max_log = max(math.log10(r["views"] + 1) for r in rows) or 1
    for r in rows:
        er = r["engaged_ratio"] if r["engaged_ratio"] is not None else 0.6
        r["score"] = (0.45 * min(r["avp"] / 120, 1) + 0.25 * min(er, 1)
                      + 0.20 * math.log10(r["views"] + 1) / max_log + 0.10 * min(r["subs_per_k"] / 5, 1))
    return rows


def score_videos() -> list[dict]:
    """Puntuaciones de todos los canales activos (cada formato aprende de todos los idiomas)."""
    return [r for ch in channels() for r in _score_channel(ch["id"])]


def update_weights() -> dict:
    rows = score_videos()
    fmts = formats()["formats"]
    state = json.loads(WEIGHTS.read_text()) if WEIGHTS.exists() else {}
    retired = set(state.get("retired", []))
    by_fmt: dict[str, list[float]] = {f["id"]: [] for f in fmts}
    for r in rows:
        by_fmt.setdefault(r["format_id"], []).append(r["score"])
    total = sum(len(v) for v in by_fmt.values()) or 1
    means = {k: (sum(v) / len(v) if v else None) for k, v in by_fmt.items()}
    best = max([m for m in means.values() if m is not None], default=None)
    weights = {}
    for f in fmts:
        fid, scores = f["id"], by_fmt.get(f["id"], [])
        if best and len(scores) >= 10 and means[fid] < 0.6 * best:
            retired.add(fid)
        if fid in retired:
            continue
        if not scores:  # sin datos: usa el peso inicial como prior optimista
            weights[fid] = 0.6 + 0.1 * f.get("weight", 1)
        else:
            weights[fid] = means[fid] + math.sqrt(2 * math.log(total + 1) / len(scores)) * 0.25
    state = {"updated_at": now_utc().isoformat(), "weights": weights, "retired": sorted(retired),
             "means": means, "counts": {k: len(v) for k, v in by_fmt.items()}}
    WEIGHTS.write_text(json.dumps(state, indent=2))
    return state


def pick_formats(n: int) -> list[dict]:
    """Elige n formatos para hoy: ~70 % proporcional al peso, ~30 % exploración garantizada."""
    fmts = {f["id"]: f for f in formats()["formats"]}
    state = json.loads(WEIGHTS.read_text()) if WEIGHTS.exists() else {}
    w = state.get("weights") or {fid: f.get("weight", 1) for fid, f in fmts.items()}
    w = {k: v for k, v in w.items() if k in fmts}
    ids, vals = list(w), [max(v, 0.01) for v in w.values()]
    picks = []
    n_explore = max(1, round(n * 0.3)) if n >= 3 else 0
    least = sorted(ids, key=lambda k: state.get("counts", {}).get(k, 0))[:n_explore]
    picks += least
    picks += random.choices(ids, weights=vals, k=n - len(picks))
    random.shuffle(picks)
    return [fmts[p] for p in picks]


def refresh_metrics() -> int:
    from . import youtube

    n = 0
    for ch in channels():
        cid = ch["id"]
        if not youtube.configured(cid):
            continue
        data = youtube.fetch_video_metrics(cid, days=28)
        ts = now_utc().isoformat()
        ours = {h.get("video_id") for h in read_jsonl(history(cid))}
        latest = {m["video_id"]: m for m in read_jsonl(metrics(cid))}
        for vid, m in data.items():
            if vid in ours:
                latest[vid] = {"video_id": vid, "ts": ts, **m}
                n += 1
        write_jsonl(metrics(cid), list(latest.values()))
    return n


def write_learnings() -> str:
    """Claude resume qué distingue a los mejores vídeos de los peores -> se usa en los prompts."""
    rows = sorted(score_videos(), key=lambda r: r["score"], reverse=True)
    if len(rows) < 8:
        return "insufficient data"
    from .writer import client
    from .common import settings

    def brief(r):
        return {"channel": r["channel"], "format": r["format_id"], "title": r["title"], "hook": r.get("hook"),
                "duration_s": r.get("duration"), "views": r["views"], "avg_view_pct": r["avp"],
                "engaged_ratio": r["engaged_ratio"], "subs_per_1k": round(r["subs_per_k"], 2)}

    k = max(4, len(rows) // 4)
    prompt = (
        "You analyse YouTube Shorts performance. Compare TOP vs BOTTOM videos below and write "
        "at most 12 terse, actionable bullet rules for future scripts (hooks, topics, length, pacing, "
        "endings, titles). Note language-specific differences if the data shows them. "
        "Only claim patterns the data supports. Plain text bullets.\n\n"
        f"TOP:\n{json.dumps([brief(r) for r in rows[:k]], indent=1)}\n\n"
        f"BOTTOM:\n{json.dumps([brief(r) for r in rows[-k:]], indent=1)}"
    )
    resp = client().messages.create(model=settings()["llm"]["model"], max_tokens=4000,
                                    messages=[{"role": "user", "content": prompt}])
    text = next((b.text for b in resp.content if b.type == "text"), "")
    LEARNINGS.write_text(f"Updated {now_utc().date()} from {len(rows)} videos\n{text}\n", encoding="utf-8")
    return text
