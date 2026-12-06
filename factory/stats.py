"""Rendimiento de los Shorts publicados (métricas que Buffer recoge de YouTube).

    python -m factory.stats      # tabla ordenada por visualizaciones

Lo usa cada tanda para saber qué temas/formatos funcionan y repetir el patrón (no el tema).
"""
from __future__ import annotations

from .buffer import gql


def posts() -> list[dict]:
    org = gql("{ account { organizations { id } } }")["account"]["organizations"][0]["id"]
    q = """query($o:OrganizationId!){ posts(input:{organizationId:$o}, first:100){ edges{ node{
      id status sentAt dueAt externalLink metrics{ name value unit }
      metadata{ ... on YoutubePostMetadata { title } } } } } }"""
    out = []
    for e in gql(q, {"o": org})["posts"]["edges"]:
        n = e["node"]
        m = {x["name"]: x["value"] for x in (n.get("metrics") or [])}
        out.append({"title": (n.get("metadata") or {}).get("title"), "status": n["status"],
                    "sent": n.get("sentAt"), "due": n.get("dueAt"), "url": n.get("externalLink"), **m})
    return out


if __name__ == "__main__":
    rows = posts()
    keys = sorted({k for r in rows for k in r} - {"title", "status", "sent", "due", "url"})
    rows.sort(key=lambda r: -float(r.get("Video Views") or 0))
    for r in rows:
        print(f"{r['status']:9} {str(r['sent'] or r['due'])[:16]:16} " +
              " ".join(f"{k}={r.get(k, '-')}" for k in keys) + f"  | {r['title']}")
