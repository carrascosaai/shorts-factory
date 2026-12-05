"""Ideas, guiones y control de calidad con Claude.

Flujo por vídeo:
  1. generate_ideas(): N ideas candidatas para un formato, evitando repetir el historial.
  2. write_script(): guion estructurado (gancho, beats con prompts de imagen, cierre en bucle,
     título, descripción, hashtags).
  3. judge_script(): un segundo pase puntúa retención/originalidad/veracidad; si no llega al
     umbral se reescribe una vez con las críticas.
"""
from __future__ import annotations

import json

import anthropic

from .common import LEARNINGS, formats, history, master_channel, read_jsonl, settings

_client: anthropic.Anthropic | None = None


def client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic()  # usa ANTHROPIC_API_KEY
    return _client


def _call_json(system: str, user: str, schema: dict, max_tokens: int = 16000) -> dict:
    cfg = settings()["llm"]
    resp = client().beta.messages.create(
        model=cfg["model"],
        max_tokens=max_tokens,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",  # si el modelo rechaza, la API reintenta con un modelo de respaldo
        system=system,
        messages=[{"role": "user", "content": user}],
        output_config={
            "effort": cfg.get("effort", "medium"),
            "format": {"type": "json_schema", "schema": schema},
        },
    )
    if resp.stop_reason == "refusal":
        raise RuntimeError(f"Modelo rechazó la petición: {resp.stop_details}")
    if resp.stop_reason == "max_tokens":
        raise RuntimeError("Respuesta truncada (max_tokens)")
    text = next(b.text for b in resp.content if b.type == "text")
    return json.loads(text)


SYSTEM = """You are the head writer of a faceless YouTube Shorts channel built for one thing: viewers who
stop scrolling in the first second, watch to the very end, and replay. Topic matters less than the
grip: every Short is a tiny story with tension, escalation and a payoff.

Hard rules (non-negotiable):
- 100% original writing. Never copy or closely paraphrase other creators' videos.
- Never present fiction as fact and never fabricate news. Hypotheticals are framed as hypotheticals
  ("if you...", "imagine..."), fiction as fiction, theories as theories. Real facts must be accurate
  and conservative; list every factual claim in facts_to_verify.
- No defamation of real people, no medical/financial advice, no gore, nothing aimed at kids,
  nothing violating YouTube Community Guidelines or advertiser-friendly guidelines.
- Never ask for likes or subscriptions. A question that invites comments is allowed at the end.

Story craft (this is what makes or breaks the video):
- Line 1 (hook) <= 12 words, under 2.5 seconds. Put the viewer INSIDE the situation ("You have
  ten seconds before...") or open with the most extreme true fact. No greetings, no "did you know".
- Escalate every beat: each one is more intense, stranger or more surprising than the last.
  Use micro-cliffhangers ("but that's not what kills you", "and then it gets worse").
- Second person and present tense when it fits: make the viewer feel it (cold, pressure, sound).
- Every beat has one concrete detail: a number, a time stamp, a size comparison to something familiar.
- Spoken sentences of 3-14 words. Plain words. No lists, no parentheses, no symbols; write numbers
  the way they are said ("eleven thousand meters").
- The final line pays off the hook and flows naturally back into line 1 so the loop replays seamlessly.

Image prompts (one per beat, these are rendered by an AI image model):
- One clear, cinematic subject per beat, described concretely (who/what, where, light, camera angle:
  "low angle", "extreme close-up", "aerial shot"). Make each frame visually striking on its own.
- Keep characters consistent across beats with the same short description ("a lone diver in a
  yellow suit"). No real people, no text, no logos, no gore.
- The channel style is appended automatically; just describe subject, setting, lighting, angle.
"""


def _history_titles(limit: int = 300) -> list[str]:
    return [h.get("title", "") for h in read_jsonl(history(master_channel()["id"]))][-limit:]


def _learnings() -> str:
    return LEARNINGS.read_text(encoding="utf-8") if LEARNINGS.exists() else "(no data yet)"


IDEAS_SCHEMA = {
    "type": "object",
    "properties": {
        "ideas": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "premise": {"type": "string"},
                    "hook": {"type": "string"},
                    "why_it_stops_the_scroll": {"type": "string"},
                    "score": {"type": "number"},
                },
                "required": ["premise", "hook", "why_it_stops_the_scroll", "score"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["ideas"],
    "additionalProperties": False,
}


def generate_ideas(fmt: dict, n: int) -> list[dict]:
    ch = formats()["channel"]
    user = f"""Channel niche: {ch['niche']} (language: {ch['language']}).
Format: {fmt['name']} — {fmt['brief']}
Examples of the format (do NOT reuse them): {fmt.get('examples')}

What our analytics say works (apply it):
{_learnings()}

Titles already published (never repeat or near-duplicate these premises):
{json.dumps(_history_titles(), ensure_ascii=False)}

Generate {n} fresh, highly specific ideas for this format. Score each 0-10 for scroll-stopping power
for a broad US/UK audience aged 18-44 (be harsh: 9+ only for truly irresistible ideas)."""
    ideas = _call_json(SYSTEM, user, IDEAS_SCHEMA)["ideas"]
    return sorted(ideas, key=lambda i: i["score"], reverse=True)


SCRIPT_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string", "description": "<= 70 chars, curiosity-driven, no clickbait lies"},
        "hook": {"type": "string"},
        "beats": {
            "type": "array",
            "description": "Ordered scenes. The first beat's narration IS the hook.",
            "items": {
                "type": "object",
                "properties": {
                    "narration": {"type": "string"},
                    "image_prompt": {"type": "string", "description": "Detailed visual for a 9:16 image, no text in image"},
                    "sfx": {"type": "string", "enum": ["none", "whoosh", "impact", "riser", "thunder", "swish"],
                            "description": "Also picks the transition INTO this beat: impact/thunder = white "
                                           "flash, whoosh = slide/zoom, riser = circle reveal, none = dissolve"},
                    "overlay": {
                        "type": "object",
                        "description": "Animated on-screen graphic for this beat. Use 'chapter' for "
                                       "countdowns/steps/dates (short text + sub), 'counter' when the "
                                       "beat's key fact is a number (it counts up). Use on ~40% of beats.",
                        "properties": {
                            "type": {"type": "string", "enum": ["none", "chapter", "counter"]},
                            "text": {"type": "string", "description": "chapter title, <= 16 chars"},
                            "sub": {"type": "string", "description": "small line under it, <= 24 chars"},
                            "value": {"type": "number", "description": "counter target number"},
                            "prefix": {"type": "string"},
                            "suffix": {"type": "string"},
                            "label": {"type": "string", "description": "<= 24 chars"},
                        },
                        "required": ["type", "text", "sub", "value", "prefix", "suffix", "label"],
                        "additionalProperties": False,
                    },
                },
                "required": ["narration", "image_prompt", "sfx", "overlay"],
                "additionalProperties": False,
            },
        },
        "mood": {"type": "string", "enum": ["none", "rain", "sparks", "dust", "bubbles", "snow", "embers"],
                 "description": "Animated particle layer over the whole video, matching the setting"},
        "description": {"type": "string", "description": "2-3 lines; clarify hypothetical/fiction when relevant"},
        "hashtags": {"type": "array", "items": {"type": "string"}},
        "is_fiction_or_hypothetical": {"type": "boolean"},
        "facts_to_verify": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["title", "hook", "beats", "mood", "description", "hashtags",
                 "is_fiction_or_hypothetical", "facts_to_verify"],
    "additionalProperties": False,
}


def write_script(fmt: dict, idea: dict, critique: str | None = None) -> dict:
    ch = formats()["channel"]
    lo, hi = fmt["duration"]
    words_lo, words_hi = int(lo * 2.7), int(hi * 2.7)  # ~2.7 palabras/s con voz rápida
    user = f"""Write a YouTube Short.
Format: {fmt['name']} — {fmt['brief']}
Premise: {idea['premise']}
Suggested hook: {idea['hook']}
Target length: {lo}-{hi} seconds = {words_lo}-{words_hi} spoken words in total.
Beats: {settings()['images']['per_video']} beats (one image each).
Voice style: {ch['voice_style']}
Visual style for every image prompt: {ch['visual_style']}

What our analytics say works:
{_learnings()}
"""
    if critique:
        user += f"\nA previous draft was rejected. Fix ALL of this:\n{critique}\n"
    return _call_json(SYSTEM, user, SCRIPT_SCHEMA)


JUDGE_SCHEMA = {
    "type": "object",
    "properties": {
        "hook_strength": {"type": "number"},
        "retention_pacing": {"type": "number"},
        "payoff_and_loop": {"type": "number"},
        "originality": {"type": "number"},
        "accuracy_and_policy_safety": {"type": "number"},
        "overall": {"type": "number"},
        "critique": {"type": "string"},
    },
    "required": ["hook_strength", "retention_pacing", "payoff_and_loop", "originality",
                 "accuracy_and_policy_safety", "overall", "critique"],
    "additionalProperties": False,
}


def judge_script(script: dict) -> dict:
    user = f"""Act as a ruthless YouTube Shorts retention editor and a fact/policy checker.
Score this script 0-10 on each axis and overall. Overall must be <= the accuracy/policy score.
Flag any factual error, any fiction presented as fact, any copyrighted character/brand, anything
not advertiser-friendly. Give concrete fixes in the critique.

SCRIPT:
{json.dumps(script, ensure_ascii=False, indent=2)}"""
    return _call_json(SYSTEM, user, JUDGE_SCHEMA, max_tokens=8000)


def produce_script(fmt: dict) -> tuple[dict, dict]:
    """Devuelve (guion, evaluación) del mejor candidato que supere el umbral."""
    cfg = settings()["production"]
    ideas = generate_ideas(fmt, cfg["max_candidates_per_video"])
    best = ideas[0]
    script = write_script(fmt, best)
    verdict = judge_script(script)
    if verdict["overall"] < cfg["quality_threshold"]:
        script = write_script(fmt, best, critique=verdict["critique"])
        verdict = judge_script(script)
    if verdict["overall"] < cfg["quality_threshold"] - 1:
        raise RuntimeError(f"Guion por debajo del umbral ({verdict['overall']}): {verdict['critique']}")
    script["format_id"] = fmt["id"]
    script["idea"] = best
    return script, verdict


LOCALIZE_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "hook": {"type": "string"},
        "narrations": {"type": "array", "items": {"type": "string"},
                       "description": "One narration per beat, same order and same count as the source"},
        "description": {"type": "string"},
        "hashtags": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["title", "hook", "narrations", "description", "hashtags"],
    "additionalProperties": False,
}


def localize_script(script: dict, channel: dict) -> dict:
    """Adapta (no traduce literalmente) un guion al idioma y la cultura de otro canal.

    Mantiene el mismo número de beats para reutilizar las mismas imágenes y efectos.
    """
    n = len(script["beats"])
    src = {"title": script["title"], "hook": script["hook"],
           "narrations": [b["narration"] for b in script["beats"]],
           "description": script["description"], "hashtags": script["hashtags"]}
    user = f"""Localize this YouTube Short for a native {channel['language_name']} audience
({channel['audience']}). This is transcreation, not literal translation:
- The hook must hit as hard as the original in the first 2 seconds, using natural native phrasing.
- Use {channel['units']} units and culturally natural references; keep every fact accurate.
- Keep roughly the same spoken length per beat (the images are timed to each beat).
- Exactly {n} narrations, same order and meaning per beat (beat i describes the same image).
- Title <= 70 characters, curiosity-driven, native search wording. Hashtags in {channel['language_name']}.
- Keep the hypothetical/fiction framing in the description if the source has it.

SOURCE (English):
{json.dumps(src, ensure_ascii=False, indent=2)}"""
    for _ in range(2):
        out = _call_json(SYSTEM, user, LOCALIZE_SCHEMA, max_tokens=8000)
        if len(out["narrations"]) == n:
            break
        user += f"\n\nYour previous answer had {len(out['narrations'])} narrations. It MUST have exactly {n}."
    else:
        raise RuntimeError(f"Localización {channel['id']}: número de beats incorrecto")
    loc = {**script, "title": out["title"], "hook": out["hook"], "description": out["description"],
           "hashtags": out["hashtags"], "language": channel["language"],
           "beats": [{**b, "narration": t} for b, t in zip(script["beats"], out["narrations"])]}
    return loc
