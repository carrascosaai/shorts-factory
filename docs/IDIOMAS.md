# Varios idiomas: un canal por idioma

## Decisión: canales separados (no mezclar idiomas en un canal)

| Criterio | Un canal por idioma | Todos los idiomas en un canal |
|---|---|---|
| Algoritmo de Shorts | Cada vídeo se prueba primero con un público que habla su idioma → más retención | Un Short en español se enseña a suscriptores angloparlantes, que deslizan → baja la retención y frena también los vídeos en inglés |
| Suscriptores | Cada suscriptor entiende el 100 % de lo que publicas | Parte del feed de cada suscriptor no le sirve → se dan de baja o dejan de ver |
| Subtítulos incrustados | Siempre coinciden con la voz | Pistas de audio doblado + subtítulos quemados en otro idioma no cuadran |
| Analítica | Limpia por mercado (RPM, retención, formatos que gustan en cada país) | Mezclada, difícil de optimizar |
| Automatización | Total por API | Las pistas de audio multilingües no se pueden subir por la API |
| Monetización | Cada canal tiene que cumplir el YPP por separado | Un solo umbral YPP |

Lo único a favor de un canal único es no tener que cumplir el YPP varias veces. Pero mezclar idiomas
empeora tanto las métricas que ese umbral también se tarda más en alcanzar. **Conclusión: un canal por
idioma, con la misma marca** (p. ej. "What If Lab" / "Laboratorio ¿Y si…?" / "Laboratório E se…?").

## Cómo lo hace la fábrica
1. Se escribe **un guion maestro** en inglés (temas y formatos que decide el optimizador).
2. Para cada canal activo, Claude lo **adapta** al idioma: gancho nativo, unidades métricas, referencias
   culturales y título y hashtags de búsqueda locales. No es una traducción literal.
3. Se reutilizan **las mismas 7 imágenes**. Solo cambian la voz (nativa de cada idioma), los subtítulos y
   la duración de cada plano.
4. Cada canal publica en sus horas punta y guarda su propio historial y sus métricas (`data/<idioma>/`).
5. El optimizador aprende de **todos** los canales: si un formato triunfa en español, gana peso en todos.

Coste extra por idioma y vídeo: unos 0,03–0,05 $ de adaptación con Claude + la voz. Las imágenes, la parte
cara, ya están pagadas. Es la forma más barata de multiplicar el volumen.

## Orden de lanzamiento recomendado
| Orden | Idioma | Por qué | Cuándo |
|---|---|---|---|
| 1 | Inglés (EE. UU., Reino Unido, Canadá, Australia) | RPM más alto; canal maestro | Día 1 |
| 2 | Español (LATAM + España + hispanos de EE. UU.) | Audiencia enorme, crecimiento rápido; puedes revisar la calidad tú mismo | Día 10–15 |
| 3 | Portugués (Brasil) | Uno de los mayores consumidores de Shorts; RPM bajo, pero volumen muy alto | Cuando ES tenga tracción (mes 2) |
| 4 | Alemán / francés | RPM alto en Europa, competencia menor que en inglés | Mes 2–3 |
| 5 | Japonés | RPM alto; requiere fuente CJK (ya incluida) | Mes 3+ |

**Retrasa el segundo idioma 10–15 días.** Antes de multiplicar, el canal inglés tiene que demostrar qué
formatos funcionan. Si no, multiplicas también los fallos.

## Cuota de la API (importante)
La cuota de 10.000 unidades/día es **por proyecto de Google Cloud y la comparten todos los canales**.
Sin ampliación: 6 subidas al día en total. Con 2 canales son 3 vídeos maestros al día (3 EN + 3 ES), y la
fábrica lo ajusta sola. No crees varios proyectos para esquivar el límite (lo prohíben las condiciones de
la API). En la auditoría, pide la cuota para el total previsto, por ejemplo 5 canales × 10 vídeos = 50
subidas ≈ 80.000 unidades/día.

## Activar un idioma
1. Crea el canal en YouTube (canal de marca en tu misma cuenta de Google) y verifícalo por teléfono.
2. `python -m factory.main auth --client-secret client_secret.json --channel es` y elige ese canal.
3. Guarda `YT_REFRESH_TOKEN_ES` en los secretos de GitHub.
4. Pon `enabled: true` en `config/channels.yaml` o añade el idioma a la variable `CHANNELS` (`en,es`).
5. Opcional: elige una voz de ElevenLabs nativa y pon su `elevenlabs_voice_id` en ese canal.
