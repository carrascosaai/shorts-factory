# Conectar tu canal de YouTube (OAuth oficial, sin contraseñas)

Tiempo total: unos 25 minutos, una sola vez. Nadie (ni yo) llega a ver tu contraseña: Google te
pide permiso en su propia página y devuelve un *refresh token* revocable que solo sirve para las acciones
autorizadas (subir vídeos y leer estadísticas). Puedes revocarlo cuando quieras en
https://myaccount.google.com/permissions.

## 0. Canal
1. Crea el canal en YouTube (mejor como **cuenta de marca**, para poder añadir gestores más adelante).
   Nombre en inglés, en la línea de "What If Lab" / "Impossible Scenarios" (busca que no exista ya).
2. En YouTube Studio → Configuración → Canal → Funciones avanzadas: verifica el canal con tu teléfono
   (sin esto no se pueden programar vídeos ni subir vídeos de más de 15 min).

## 1. Proyecto de Google Cloud (gratis)
1. Entra en https://console.cloud.google.com/ → **Nuevo proyecto** → nombre `shorts-factory`.
2. **APIs y servicios → Biblioteca** → habilita **YouTube Data API v3** y **YouTube Analytics API**.

## 2. Pantalla de consentimiento OAuth (Google Auth Platform)
1. **Google Auth Platform → Branding**: nombre de la app `shorts-factory`, tu correo de soporte.
2. **Audiencia**: tipo **External**. Añade tu propio correo como *test user*.
3. **Acceso a datos → Añadir scopes**:
   - `.../auth/youtube.upload`
   - `.../auth/youtube.readonly`
   - `.../auth/yt-analytics.readonly`
   - `.../auth/yt-analytics-monetary.readonly`
4. **Importante**: en *Audiencia* pulsa **Publicar app** (estado *In production*). Si la dejas en
   *Testing*, el token caduca cada 7 días y la fábrica dejaría de publicar. Como la app solo la usas tú,
   no hace falta la verificación de Google: al autorizar verás "Google no ha verificado esta app";
   pulsa *Configuración avanzada → Ir a shorts-factory*.

## 3. Credenciales
**Clientes → Crear cliente → Aplicación de escritorio** → descarga el JSON como `client_secret.json`.
No lo subas a GitHub (ya está en `.gitignore`).

## 4. Autorizar (en tu ordenador, una vez)
```bash
git clone <tu-repo-privado> && cd shorts-factory
pip install -r requirements.txt
python -m factory.main auth --client-secret client_secret.json --channel en
```
Se abre el navegador → elige **el canal de ese idioma** → acepta. La terminal imprime
`YT_CLIENT_ID`, `YT_CLIENT_SECRET` y `YT_REFRESH_TOKEN_EN`.

**Cada canal de idioma se autoriza igual**, con el mismo `client_secret.json`:
`--channel es` → `YT_REFRESH_TOKEN_ES`, `--channel pt` → `YT_REFRESH_TOKEN_PT`, etc.
Todos los canales pueden colgar de tu misma cuenta de Google (como canales de marca).

## 5. Secretos en GitHub
Repositorio (privado) → Settings → Secrets and variables → Actions:

| Tipo | Nombre | Valor |
|---|---|---|
| Secret | `YT_CLIENT_ID`, `YT_CLIENT_SECRET` | del paso 4 (comunes a todos los canales) |
| Secret | `YT_REFRESH_TOKEN_EN`, `YT_REFRESH_TOKEN_ES`, … | uno por canal activo |
| Variable (opcional) | `CHANNELS` | p. ej. `en,es`; si está vacía se usan los `enabled` de `config/channels.yaml` |
| Secret | `ANTHROPIC_API_KEY` | https://console.anthropic.com → API keys |
| Secret | `FAL_KEY` | https://fal.ai → API keys (imágenes) |
| Secret (opcional) | `ELEVENLABS_API_KEY` | voz premium |
| Variable (opcional) | `VIDEOS_PER_DAY`, `TTS_PROVIDER`, `IMAGE_PROVIDER`, `ELEVENLABS_VOICE_ID` | sustituyen `config/settings.yaml` |

Después: pestaña **Actions → shorts-factory → Run workflow** con `upload` desmarcado para una
prueba. Los vídeos aparecen como artefacto descargable de la ejecución.

## 6. Auditoría de la API (imprescindible para publicar en público)
Google bloquea como **privados** los vídeos subidos por proyectos de API no auditados (creados después de
julio de 2020), y la cuota por defecto (10.000 unidades/día; cada subida cuesta 1.600) limita a
**6 subidas al día**. Para quitar ambas restricciones:

1. Formulario: **YouTube API Services – Audit and Quota Extension Form**
   (https://support.google.com/youtube/contact/yt_api_form).
2. Indica: uso propio en tu canal; la app sube contenido original generado por ti; cuota solicitada
   unas 1.600 unidades × subidas diarias totales de TODOS tus canales (p. ej. 50.000/día ≈ 30 subidas); enlaza el repositorio privado o una descripción del flujo y
   adjunta capturas de la pantalla de consentimiento.
3. Mientras se resuelve (suele tardar de días a unas semanas), usa `upload=false`: la fábrica
   produce los vídeos y tú los subes desde el artefacto con la app de YouTube (≈2 min/día), o
   déjalos programados en YouTube Studio.

## Revocar el acceso
https://myaccount.google.com/permissions → shorts-factory → Quitar acceso. Borra los secretos de GitHub.
