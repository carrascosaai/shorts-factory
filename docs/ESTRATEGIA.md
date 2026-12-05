# Fábrica de YouTube Shorts: estrategia, costes y plan de 30 días

*Diciembre de 2026. Las cifras de RPM y de precios son orientativas: verifícalas en las páginas
oficiales antes de decidir el presupuesto.*

## 1. Conclusiones (lo que importa)

1. **Nicho:** escenarios hipotéticos extremos y misterios ("What if…?"), **en inglés**, para EE. UU.,
   Reino Unido, Canadá y Australia. Es el nicho con mejor equilibrio entre retención, facilidad de
   automatización (no hace falta grabar nada) y valor publicitario, y además permite vídeos largos.
2. **Los Shorts por sí solos pagan poco.** El RPM típico de Shorts es de **0,03 a 0,10 $ por cada 1.000
   visualizaciones** (EE. UU. y nichos de ciencia o tecnología, en la parte alta). 10 millones de
   visualizaciones al mes ≈ 300 a 1.000 $. El dinero de verdad está en:
   (a) llegar al YPP rápido gracias a los Shorts, (b) **recopilaciones largas automáticas**
   (RPM de 2 a 8 $) con el mismo material, y (c) varios idiomas o canales.
3. **50 Shorts al día en un solo canal no tiene sentido** al principio: la API lo bloquea
   (máx. 6 al día sin auditoría), diluye el aprendizaje y es la vía más rápida para que te rechacen
   del YPP por la política de **contenido no auténtico** (contenido repetitivo o producido en masa).
   La forma sensata de llegar a 50 al día es **de 10 a 12 al día por canal × 4 o 5 canales/idiomas**,
   cuando los datos lo justifiquen.
4. **Riesgo principal: la desmonetización por "contenido no auténtico"**, no el coste. El sistema
   lo mitiga con variedad real de formatos, guiones originales evaluados por un juez de calidad, una
   voz o personaje constante, la etiqueta oficial de contenido sintético y el rechazo automático de
   ideas repetidas.

## 2. Formatos con potencial viral (clasificados)

| # | Formato | Potencial viral | Automatización | Coste/vídeo | Notas |
|---|---|---|---|---|---|
| 1 | **What if extremo** (escalada con marcas de tiempo) | ★★★★★ | Muy fácil | Bajo | Formato principal. El gancho se escribe solo. |
| 2 | **Simulación de supervivencia** en 2.ª persona | ★★★★★ | Fácil | Bajo | Mucha tensión, buena retención. |
| 3 | **Escalada numérica** (1 → 1.000 millones) | ★★★★ | Muy fácil | Bajo | Ideal para el bucle y para las repeticiones. |
| 4 | **Micro-ficción con giro final** | ★★★★ | Fácil | Bajo | El final reescribe el principio y provoca que se vuelva a ver. |
| 5 | **Elección imposible / dilema** | ★★★★ | Muy fácil | Bajo | Genera muchos comentarios. |
| 6 | **Línea temporal del futuro** | ★★★★ | Fácil | Medio | Imágenes espectaculares. Encaja perfecto en los vídeos largos. |
| 7 | **Comparación de escala extrema** | ★★★ | Fácil | Bajo | Alta retención, menor tasa de suscripción. |
| 8 | **Misterio real sin resolver** | ★★★★ | Media | Bajo | Exige verificar datos (más riesgo). Peso inicial bajo. |

Todos están en `config/formats.yaml`. El optimizador sube o baja el peso de cada uno y retira los que
fallan de forma repetida. Cada semana se puede añadir un formato experimental nuevo.

**Más baratos y fáciles de automatizar:** 1, 3, 5 y 2 (solo guion + 7 imágenes + voz).
**Más caro:** usar clips de vídeo generados por IA (0,30 a 1 $ o más por clip). Resérvalo para un
"plano estrella" en los formatos ganadores, a partir del mes 2.

## 3. Arquitectura

```
GitHub Actions (cron diario, gratis)
 └─ factory.main daily
     1. ANALIZAR   YouTube Analytics API → data/metrics.jsonl
                   puntuación por vídeo → pesos por formato (UCB1) → data/format_weights.json
                   Claude compara los mejores y los peores → data/learnings.md (se inyecta en los prompts)
     2. PLANIFICAR elige N formatos (70 % explotación / 30 % exploración), límite de cuota de la API
     3. ESCRIBIR   Claude: 4 ideas → la mejor → guion JSON (gancho, 7 beats, prompts, título, descripción)
                   → juez (gancho, ritmo, bucle, originalidad, veracidad y políticas) → reescritura si nota < 7,5
     4. PRODUCIR   voz con marcas de tiempo por palabra (Edge TTS gratis | ElevenLabs)
                   7 imágenes 9:16 (FLUX vía fal.ai)
                   ffmpeg: Ken Burns, cortes sincronizados, subtítulos palabra a palabra, SFX, música
     5. PUBLICAR   YouTube Data API (OAuth): privado + publishAt (franjas horarias de EE. UU.),
                   containsSyntheticMedia = true
     6. GUARDAR    historial y aprendizajes commiteados al repo; vídeos como artefacto 7 días
```

Código: `factory/writer.py` (ideas, guion y juez), `voice.py`, `visuals.py`, `render.py`,
`youtube.py`, `optimizer.py` y `main.py`.

## 4. Herramientas

| Función | Gratis | De pago (recomendado al crecer) |
|---|---|---|
| Orquestación | GitHub Actions (2.000 min/mes en un repo privado) | Minutos extra ≈ 0,008 $/min |
| Ideas y guiones | — | API de Claude (Opus 5.5; Sonnet 5.5 o Batch API para abaratar) |
| Voz | Edge TTS (endpoint no oficial: puede dejar de funcionar) | ElevenLabs (Creator 22 $, Pro 99 $, Scale 330 $/mes) |
| Imágenes | Placeholder (solo pruebas) | fal.ai FLUX schnell ≈ 0,003 $/img; dev/pro ≈ 0,025–0,05 $/img |
| Música | Biblioteca de audio de YouTube (libre de derechos) → `assets/music/` | — |
| Edición | ffmpeg | — |
| Publicación y analítica | YouTube Data API v3 + Analytics API | Cuota ampliada (gratis, previa auditoría) |
| Clips de vídeo IA (opcional) | — | Higgsfield / Kling / Veo, etc. (0,30–1 $+/clip) |

## 5. Coste mensual estimado

Por vídeo: Claude ≈ 0,15–0,30 $ (4 ideas + guion + juez con razonamiento); imágenes 7 × 0,003 $
(schnell) o 7 × 0,03 $ (calidad alta); voz 0 $ (Edge) o ≈ 0,12 $ prorrateada (ElevenLabs);
render ≈ 2,5 min de Actions.

| Volumen | Vídeos/mes | Opción económica | Opción calidad | Requisitos |
|---|---|---|---|---|
| 10/día | 300 | **≈ 60–90 $** | **≈ 170–230 $** (ElevenLabs Pro) | Auditoría de la API (> 6/día) |
| 25/día | 750 | **≈ 150–230 $** | **≈ 330–450 $** | Cuota ≈ 40.000 u/día, Actions de pago o repo público |
| 50/día | 1.500 | **≈ 300–460 $** | **≈ 700–950 $** (ElevenLabs Scale) | Cuota ≈ 80.000 u/día, varios canales |

Palancas para abaratar: Batch API de Claude (−50 %), Sonnet 5.5 para las ideas, Edge TTS mientras no
haya monetización. **Recomendación:** empezar con **4 al día por ≈ 35–45 $/mes** y escalar solo cuando
los datos lo justifiquen.

### Ingresos realistas (para no confundir visualizaciones con beneficio)

| Visualizaciones de Shorts/mes | Ingresos Shorts (RPM 0,03–0,10 $) |
|---|---|
| 1 M | 30–100 $ |
| 10 M | 300–1.000 $ |
| 50 M | 1.500–5.000 $ |

Producir 50 al día (≈ 400–900 $/mes) solo compensa si generas más de unos 15 a 20 millones de
visualizaciones al mes o si los vídeos largos aportan ingresos. De ahí la rampa gradual.

## 6. Volumen y calendario

- **Franjas (UTC):** 12:00, 15:00, 17:00, 19:00, 21:00, 23:00… equivalen a 7 h–18 h en la costa este de EE. UU.
  Separadas al menos 2 horas, para que cada Short tenga su propia ventana de prueba.
- **Rampa:**
  - Días 1–10: **3–4 al día** (6 como máximo por cuota).
  - Días 11–20: **5–6 al día** si el % medio visto es ≥ 70 %.
  - Con la auditoría aprobada y ≥ 2 formatos ganadores: **10–12 al día**.
  - Después, **segundo canal en español** y luego PT, DE o FR, reutilizando los guiones traducidos y las mismas imágenes.
- **Formatos simultáneos:** 8 al principio; tras 3 semanas, quedarse con los 3–4 mejores + 1 experimental.
- **Cuándo subir el volumen:** mediana de % visto ≥ 75 %, ratio de engaged views ≥ 60 % y al menos 1 de cada 10 vídeos
  supera 10× la mediana del canal.
- **Cuándo bajarlo:** caída de la mediana de visualizaciones ≥ 40 % durante 7 días, o aviso de YouTube.

## 7. Monetización

**Requisitos del YPP (comprueba los vigentes en YouTube Studio → Ganar dinero):**
- Nivel completo (ingresos por anuncios): **1.000 suscriptores + 10 M de visualizaciones públicas válidas de Shorts
  en 90 días** (o 4.000 horas de visualización en vídeos largos).
- Nivel inicial (solo fan funding: Super Thanks, membresías): 500 suscriptores + 3 subidas en 90 días +
  3 M de visualizaciones de Shorts.
- En los Shorts, el creador recibe el **45 %** del fondo de anuncios asignado según sus visualizaciones; la música con licencia reduce ese reparto
  (por eso usamos música libre de derechos o ninguna).

**Mercado:** el RPM de EE. UU., Reino Unido, Canadá y Australia es de 3 a 10 veces el de LATAM o la India. Por eso el canal principal está en inglés,
publica en horario de EE. UU. y usa referencias culturales neutras y unidades imperiales/métricas.

**Fuentes complementarias, por orden de prioridad:**
1. **Recopilaciones largas automáticas** (10–15 min, "20 What-Ifs That Will Break Your Brain") con los
   guiones e imágenes ya producidos. RPM de 2 a 8 $ y suman horas de visualización. *(Siguiente módulo a construir.)*
2. Canales en otros idiomas con los mismos guiones (coste marginal casi nulo).
3. Membresías y Super Thanks (nivel inicial del YPP).
4. Afiliados afines (libros de divulgación, telescopios, apps educativas) en la descripción de los vídeos largos.
5. Patrocinios a partir de unos 50.000 suscriptores.

## 8. Analítica y optimización

| Métrica | Fuente | Uso |
|---|---|---|
| Visualizaciones | Analytics API `views` | Alcance |
| "Lo vio" frente a "deslizó" | `engagedViews / views` (proxy de la API; el dato exacto solo está en YouTube Studio) | Fuerza del gancho |
| Duración media / % medio visto | `averageViewDuration`, `averageViewPercentage` | Retención (> 100 % = repeticiones) |
| Repeticiones | % visto > 100 % y views/engagedViews | Calidad del bucle |
| Suscriptores | `subscribersGained` | Conversión |
| Ingresos por vídeo | `estimatedRevenue` (tras monetizar) | Rentabilidad |

Puntuación = 45 % retención + 25 % ratio de engaged views + 20 % visualizaciones (escala logarítmica) + 10 % suscriptores por cada 1.000 visualizaciones.
Los formatos se eligen con UCB1. Si un formato acumula ≥ 10 vídeos y su media queda por debajo del 60 % del mejor, se retira.
Los aprendizajes (qué ganchos, temas y duraciones funcionan) se regeneran a diario y se inyectan en los prompts.

## 9. Plan de lanzamiento de 30 días

| Días | Acción |
|---|---|
| **0** | Tú: crear el canal, el proyecto de Google Cloud y OAuth (ver CONECTAR_YOUTUBE.md), las claves de Anthropic y fal.ai, y enviar el **formulario de auditoría** el mismo día. |
| 1–2 | Ejecutar el workflow sin subir: revisar 5 vídeos, ajustar la voz (Edge vs ElevenLabs), el estilo visual y el ritmo. Añadir 5–10 pistas libres de derechos. |
| 3–10 | **4 Shorts al día**, los 8 formatos en rotación (≈ 32 vídeos). Si la auditoría sigue pendiente, la fábrica produce y tú subes desde el artefacto (2 min al día). Sin tocar nada más: dejar que los datos hablen. |
| 7 | Primera revisión: ¿algún gancho por debajo del 50 % de engaged views? Endurecer el umbral del juez. |
| 11–20 | **6 al día**. El optimizador ya da más peso a los ganadores. Probar 2 variantes de duración (20–25 s frente a 35–45 s) y 2 estilos de gancho. |
| 14 | Primer formato experimental nuevo propuesto a partir de los aprendizajes. |
| 21–30 | Con la auditoría aprobada: **8–10 al día** si se cumplen los criterios de la sección 6. Construir y publicar la **primera recopilación larga**. Preparar el canal en español. |
| 30 | Revisión: visualizaciones totales, mejor formato, coste por cada 1.000 visualizaciones y decisión de escalado (más volumen, segundo idioma o vídeos largos). |

**Objetivos orientativos a 30 días** (muy variables): 150–200 Shorts, de 0,5 a 3 M de visualizaciones, de 500 a 3.000 suscriptores
y 2–3 formatos ganadores identificados.

## 10. Reglas que el sistema respeta

- Guiones 100 % originales. Nunca se copian vídeos ni se usan personajes o marcas protegidos.
- La ficción y los hipotéticos se presentan como tales (en el guion y en la descripción). Nunca se publican "noticias".
- La etiqueta oficial de contenido sintético está activada en cada subida.
- Música solo libre de derechos.
- Nada de compra de visualizaciones, suscriptores ni comentarios. No se piden likes.
- El juez rechaza los guiones con errores factuales o que no sean aptos para anunciantes.
