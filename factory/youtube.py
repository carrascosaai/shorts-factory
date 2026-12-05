"""Conexión oficial con YouTube (OAuth 2.0, sin contraseñas).

- auth_local(): se ejecuta UNA vez en tu ordenador; abre el navegador, autorizas con Google y
  obtienes un refresh token. Ese token (+ client id/secret) se guarda como secreto en GitHub.
- upload(): sube el vídeo como privado con publishAt (YouTube lo publica solo a esa hora) y
  marca la casilla oficial de contenido sintético/alterado.
- fetch_video_metrics(): métricas por vídeo de la API de YouTube Analytics.
"""
from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

from .common import env, settings

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
    "https://www.googleapis.com/auth/yt-analytics-monetary.readonly",
]
TOKEN_URI = "https://oauth2.googleapis.com/token"


def _token_var(cid: str) -> str:
    return f"YT_REFRESH_TOKEN_{cid.upper()}"


def auth_local(client_secret_file: str, cid: str = "en") -> None:
    """Ejecutar en local: python -m factory.main auth --client-secret client_secret.json --channel es

    En la pantalla de Google elige la cuenta/canal de marca de ESE idioma.
    """
    from google_auth_oauthlib.flow import InstalledAppFlow

    flow = InstalledAppFlow.from_client_secrets_file(client_secret_file, SCOPES)
    creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
    print("\n=== Guarda estos 3 valores como secretos del repositorio en GitHub ===")
    print(f"YT_CLIENT_ID={creds.client_id}")
    print(f"YT_CLIENT_SECRET={creds.client_secret}")
    print(f"{_token_var(cid)}={creds.refresh_token}")
    print("(YT_CLIENT_ID y YT_CLIENT_SECRET son los mismos para todos los canales)")


def _refresh_token(cid: str) -> str | None:
    # YT_REFRESH_TOKEN (sin sufijo) se acepta como alias del canal inglés
    return env(_token_var(cid)) or (env("YT_REFRESH_TOKEN") if cid == "en" else None)


def _creds(cid: str) -> Credentials:
    return Credentials(None, refresh_token=_refresh_token(cid), token_uri=TOKEN_URI,
                       client_id=env("YT_CLIENT_ID"), client_secret=env("YT_CLIENT_SECRET"), scopes=SCOPES)


def configured(cid: str = "en") -> bool:
    return bool(env("YT_CLIENT_ID") and env("YT_CLIENT_SECRET") and _refresh_token(cid))


def yt(cid: str):
    return build("youtube", "v3", credentials=_creds(cid), cache_discovery=False)


def yta(cid: str):
    return build("youtubeAnalytics", "v2", credentials=_creds(cid), cache_discovery=False)


def upload(cid: str, lang: str, video: Path, title: str, description: str, tags: list[str],
           publish_at_iso: str | None) -> str:
    cfg = settings()["upload"]
    status = {
        "privacyStatus": cfg["privacy"],
        "selfDeclaredMadeForKids": False,
        "containsSyntheticMedia": bool(cfg.get("contains_synthetic_media", True)),
    }
    if publish_at_iso:
        status["privacyStatus"] = "private"  # requisito de la API para programar
        status["publishAt"] = publish_at_iso
    body = {
        "snippet": {
            "title": title[:100],
            "description": description[:4900],
            "tags": [t.lstrip("#") for t in tags][:15],
            "categoryId": cfg["category_id"],
            "defaultLanguage": lang,
            "defaultAudioLanguage": lang,
        },
        "status": status,
    }
    req = yt(cid).videos().insert(part="snippet,status", body=body,
                               media_body=MediaFileUpload(str(video), chunksize=-1, resumable=True,
                                                          mimetype="video/mp4"))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    return resp["id"]


def channel_info(cid: str) -> dict:
    r = yt(cid).channels().list(part="snippet,statistics", mine=True).execute()
    return r["items"][0] if r.get("items") else {}


BASE_METRICS = ("views,engagedViews,estimatedMinutesWatched,averageViewDuration,"
                "averageViewPercentage,subscribersGained,likes,comments,shares")


def fetch_video_metrics(cid: str, days: int = 28) -> dict[str, dict]:
    """{video_id: {métrica: valor}}. Incluye ingresos si el canal está monetizado."""
    end = date.today()
    start = end - timedelta(days=days)
    api = yta(cid)

    def q(metrics: str) -> dict[str, dict]:
        r = api.reports().query(ids="channel==MINE", startDate=start.isoformat(), endDate=end.isoformat(),
                                metrics=metrics, dimensions="video", sort="-views", maxResults=200).execute()
        cols = [h["name"] for h in r.get("columnHeaders", [])]
        return {row[0]: dict(zip(cols[1:], row[1:])) for row in r.get("rows", [])}

    try:
        out = q(BASE_METRICS)
    except HttpError:  # engagedViews no disponible en algunas cuentas -> sin ella
        out = q(BASE_METRICS.replace("engagedViews,", ""))
    try:
        for vid, m in q("estimatedRevenue,playbackBasedCpm").items():
            out.setdefault(vid, {}).update(m)
    except HttpError:
        pass  # aún no monetizado
    return out
