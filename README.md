# shorts-factory

Fábrica autónoma de YouTube Shorts: idea → guion → voz → imágenes → edición 9:16 → publicación
programada → analítica → mejora continua. Corre sola cada día en GitHub Actions.

- **Estrategia, costes y plan de 30 días:** [docs/ESTRATEGIA.md](docs/ESTRATEGIA.md)
- **Conectar YouTube (OAuth oficial):** [docs/CONECTAR_YOUTUBE.md](docs/CONECTAR_YOUTUBE.md)
- **Varios idiomas (un canal por idioma):** [docs/IDIOMAS.md](docs/IDIOMAS.md)

## Uso rápido
```bash
pip install -r requirements.txt            # + ffmpeg instalado
# demo sin claves (voz robótica + imágenes de prueba):
TTS_PROVIDER=offline IMAGE_PROVIDER=placeholder python -m factory.main demo --script examples/demo_script.json
# producción real sin subir:
ANTHROPIC_API_KEY=... FAL_KEY=... python -m factory.main produce --count 1 --no-upload
# conectar YouTube (una vez):
python -m factory.main auth --client-secret client_secret.json
```

## Configuración
- `config/settings.yaml`: volumen diario, proveedores de voz/imagen, franjas de publicación.
- `config/channels.yaml`: un canal por idioma (inglés maestro; ES, PT, DE, FR, JA listos para activar).
- `config/formats.yaml`: catálogo de formatos (el optimizador ajusta sus pesos con datos reales).
- `assets/music/`: pistas libres de derechos (opcional).
- `data/`: historial, métricas, pesos y aprendizajes (lo actualiza el bot).
