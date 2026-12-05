"""Publicación en YouTube a través de Buffer (API oficial de Buffer; Buffer ya está verificado por
Google, así que los vídeos salen públicos desde el primer día y no hace falta tocar contraseñas).

Buffer no admite subir el archivo: pide un enlace público. El vídeo se aloja en la rama `media`
del propio repo (público) y se pasa su URL raw. La clave de Buffer NO está en el código: la añade
el proxy del entorno a las peticiones a api.buffer.com (o la variable BUFFER_API_KEY si existe).
"""
from __future__ import annotations

import json
import os
import subprocess
import urllib.request
from pathlib import Path

from .common import ROOT

API = "https://api.buffer.com"
REPO = "carrascosaai/shorts-factory"
MEDIA_BRANCH = "media"
KEEP_MEDIA = 30  # vídeos que se conservan en la rama media (los antiguos ya están en YouTube)


def gql(query: str, variables: dict | None = None) -> dict:
    req = urllib.request.Request(API, data=json.dumps({"query": query, "variables": variables or {}}).encode(),
                                 headers={"Content-Type": "application/json",
                                          "Authorization": "Bearer " + os.environ.get("BUFFER_API_KEY", "proxy-injected")})
    with urllib.request.urlopen(req, timeout=60) as r:
        out = json.load(r)
    if out.get("errors"):
        raise RuntimeError(f"Buffer: {out['errors']}")
    return out["data"]


def youtube_channel_id() -> str:
    org = gql("{ account { organizations { id } } }")["account"]["organizations"][0]["id"]
    chs = gql("query($o:OrganizationId!){ channels(input:{organizationId:$o}){ id name service isDisconnected } }",
              {"o": org})["channels"]
    yt = [c for c in chs if c["service"] == "youtube" and not c["isDisconnected"]]
    if not yt:
        raise RuntimeError("No hay ningún canal de YouTube conectado en Buffer")
    return yt[0]["id"]


def _git(*args: str, input: bytes | None = None) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], input=input, capture_output=True,
                          check=True).stdout.decode().strip()


def host_video(video: Path, name: str) -> str:
    """Sube el mp4 a la rama `media` sin tocar la rama de trabajo; devuelve su URL pública."""
    name = name if name.endswith(".mp4") else name + ".mp4"
    blob = _git("hash-object", "-w", str(video))
    entries, parent = [], None
    try:
        _git("fetch", "--depth=1", "origin", MEDIA_BRANCH)
        parent = _git("rev-parse", "FETCH_HEAD")
        entries = [l for l in _git("ls-tree", parent).splitlines() if l and not l.endswith("\t" + name)]
    except subprocess.CalledProcessError:
        pass  # la rama aún no existe
    entries = entries[-(KEEP_MEDIA - 1):] + [f"100644 blob {blob}\t{name}"]
    tree = _git("mktree", input=("\n".join(entries) + "\n").encode())
    commit = _git("commit-tree", tree, *(["-p", parent] if parent else []), "-m", f"media: {name}")
    for _ in range(4):
        try:
            _git("push", "origin", f"{commit}:refs/heads/{MEDIA_BRANCH}")
            break
        except subprocess.CalledProcessError:
            import time
            time.sleep(3)
    else:
        raise RuntimeError("No se pudo subir el vídeo a la rama media")
    return f"https://raw.githubusercontent.com/{REPO}/{MEDIA_BRANCH}/{name}"


def publish(video: Path, title: str, description: str, *, slug: str, due_at: str | None = None,
            synthetic_realistic: bool = False) -> dict:
    """Crea el post en Buffer. due_at ISO UTC -> programado; None -> se publica ya.
    synthetic_realistic: True si el vídeo usa imágenes IA fotorrealistas (YouTube pide declararlo)."""
    url = host_video(video, slug)
    inp = {
        "channelId": youtube_channel_id(),
        "text": description,
        "assets": [{"video": {"url": url}}],
        "mode": "customScheduled" if due_at else "shareNow",
        "schedulingType": "automatic",
        "needsApproval": False,
        "metadata": {"youtube": {"title": title[:100], "type": "short", "privacy": "public",
                                 "madeForKids": False, "notifySubscribers": True, "embeddable": True,
                                 "license": "youtube", "categoryId": "27",  # Education
                                 "isAiGenerated": synthetic_realistic}},
        "source": "shorts-factory",
    }
    if due_at:
        inp["dueAt"] = due_at
    q = """mutation($i:CreatePostInput!){ createPost(input:$i){ __typename
      ... on PostActionSuccess { post { id status dueAt } }
      ... on InvalidInputError { message } ... on UnexpectedError { message }
      ... on LimitReachedError { message } ... on UnauthorizedError { message }
      ... on RestProxyError { message } ... on NotFoundError { message } } }"""
    res = gql(q, {"i": inp})["createPost"]
    if res["__typename"] != "PostActionSuccess":
        raise RuntimeError(f"Buffer rechazó el post: {res}")
    return {"buffer_post": res["post"], "video_url": url}
