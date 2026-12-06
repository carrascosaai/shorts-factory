# Tarea diaria (la ejecuta Claude solo, cada día, sin intervención)

Coste: 0 €. Claude escribe guiones y escenas; Cloudflare (gratis) da imágenes; Chatterbox (local)
la voz; three.js las escenas 3D; Buffer (gratis) publica en el canal "Wait, That's Real?".

## Pasos
1. `git clone https://github.com/carrascosaai/shorts-factory && cd shorts-factory`
   (con add_repo push para poder subir) y `pip install -r requirements.txt`.
2. Leer `data/en/history.jsonl` para NO repetir temas, `config/formats.yaml` y **`docs/VIRAL.md`**.
   Ejecutar `python -m factory.stats`: ver qué vídeos tienen más visualizaciones y repetir su
   PATRÓN (estructura, tipo de gancho, estilo visual), nunca el tema. Hacer 2-3 búsquedas web sobre
   qué Shorts/curiosidades están triunfando ahora (temas, ganchos) y anotar lo útil, con fecha, en
   la sección "Aprendizajes" de docs/VIRAL.md.
3. Elegir 2 temas nuevos, mezclando categorías (tecnología, historia, misterios, absurdo, ciencia).
   Solo hechos REALES y verificados con búsqueda web; anotar fuentes en `facts_to_verify`.
4. Escribir cada guion en `scripts/AAAA-MM-DD-<slug>.json` con el formato de
   `examples/demo_derinkuyu.json` (8-10 beats, 28-40 s, gancho ≤12 palabras, final en bucle,
   `caption_style: "pop"`, `highlight` con 6-10 palabras clave).
   - Si el tema se explica mejor en 3D (cortes transversales, máquinas, escalas, lugares):
     `render_mode: "scene3d"` y escribir `assets/scenes/<nombre>.js` (ver `derinkuyu.js` y
     `ship_buoyancy.js`; personajes en `assets/models/kaykit`, flechas/etiquetas: pointer, badge, counter (cifra dorada que sube), stamp (sello rojo que golpea), silhouette (personas anónimas negras con borde brillante),
     bubble). Revisar con capturas antes del render final.
   - Si no: imágenes IA (`image_prompt` por beat).
5. `python -m factory.main make --script scripts/<archivo>.json --publish --at auto`
   (programa en el siguiente hueco libre de `slots_utc`).
6. `git add scripts assets/scenes data && git commit && git push`.

## Reglas
Nada de noticias inventadas, personas reales en situaciones falsas, contenido copiado ni música
con copyright. Si algo falla, se publica solo lo que salió bien y se deja anotado en el commit.
