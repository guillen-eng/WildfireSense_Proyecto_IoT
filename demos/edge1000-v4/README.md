# WildfireSense V4 — implementación Edge–Cloud

Código consolidado de Cloud AI: `a071eb31e71f4e7d906903483aa6740571eac356`. Modelo operativo congelado: `rf-a288fc78989a`.

**Ruta de lectura:** [Arquitectura](docs/ARCHITECTURE.md) → [Contrato MQTT/HTTP](docs/CLOUD_CONTRATO_EDGE.md) → [Instalación](docs/CLOUD_AI_SCHEDULER.md) → [Reproducción](docs/REPRODUCIR.md) → [Resultados](docs/DEFENSA_Y_RESULTADOS.md).

| Directorio | Responsabilidad |
|---|---|
| `edge/` | Validación de mensajes, filtros, inferencia RF, decisión, salud, agregación, journal, evidencia |
| `cloud/` | Receptor MQTT, SQLite, incidentes, etiquetas, API y dashboard |
| `lab/` | Generador de flota, entrenamiento, validación, evaluación e intercambio |
| `ops/scheduler/` | Planificador Linux, estado público, generación de unidades y tests |
| `models/` | Forest JSON para inferencia sin scikit-learn |
| `data/scenarios/` | Escenarios, verdad sintética, generador y comprobaciones |
| `scripts/` | Lanzamiento y medición de experimentos |
| `tests/` | Regresión Python e interfaz JS |
| `vendor/` | Cliente MQTT vendorizado |
| `docs/` | Índice, guías, protocolos y resultados |
| `resultados/`, `evidencia/` | Métricas procesadas y registros trazables |

## Despliegue actual

Usar exclusivamente las instrucciones de [instalación con planificador](docs/CLOUD_AI_SCHEDULER.md) para una instalación nueva dedicada. Los Compose scheduler separan PC1 (broker, Edge y simulador) de PC2 (Cloud y trainer). El receptor usa `CLOUD_RETRAIN=0`. La automatización reside en el host Linux. No reutilizar el volumen original, ni ejecutar comandos de limpieza global.

Prueba nominal desde PC1 una vez disponibles ambos servicios:

```powershell
docker compose -f docker-compose.scheduler-edge.yml run --rm --no-deps simulator python -m lab.mqtt_run --scene normal --nodes 1000 --clients 1 --cycles 2 --period 10 --speed 1 --seed 42
```

2.000 lecturas esperadas; un solo cliente publicador. Para comprobar mil conexiones usar `--clients 1000` y conservar resultados separados. Esta prueba corta no reemplaza P9/P10.

## Integridad y versión

`models/forest.json` SHA-256: `31fc35607f7dd8b147b6cb0bdcbd86e24484c8b8046f015c71fba614757c4a7b`.

[Índice de documentación](docs/INDEX.md) · [evidencias](evidencia/LEEME.md) · [índice experimental](evidencia/INDICE_EXPERIMENTOS.csv) · [resultados](resultados/).

La [aceptación original](docs/FINAL_ACCEPTANCE_20261207.md) y la [ampliación Cloud AI](docs/CLOUD_AI_ACCEPTANCE_20261208.md) se conservan como registros fechados. La limpieza académica no modifica los experimentos. No hay validación de campo.
