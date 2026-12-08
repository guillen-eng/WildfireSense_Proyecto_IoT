# WildfireSense V4 — implementación Edge–Cloud

Implementación de referencia para el proyecto académico WildfireSense. La revisión técnica aceptada se identifica mediante la etiqueta [wildfiresense-v4-final](https://github.com/guillen-eng/WildfireSense_Proyecto_IoT/tree/wildfiresense-v4-final).

**Instalación vigente con Cloud AI:** [CLOUD_AI_SCHEDULER.md](docs/CLOUD_AI_SCHEDULER.md). El commit `a071eb31e71f4e7d906903483aa6740571eac356` consolida el archivo de evidencias, el planificador y el dashboard. Véase [aceptación Cloud AI](docs/CLOUD_AI_ACCEPTANCE_20261208.md). La etiqueta técnica anterior permanece como referencia de los experimentos históricos.

## Componentes

| Directorio | Responsabilidad |
|---|---|
| `edge/` | Inferencia Random Forest, filtros, salud, evidencias, agregación y transporte |
| `cloud/` | Receptor MQTT, SQLite, API, incidentes, etiquetas y dashboard |
| `lab/` | Simulador, evaluación experimental, entrenamiento, validación e intercambio de modelos |
| `models/` | Modelo de referencia exportado en JSON |
| `data/scenarios/` | Generador y escenarios sintéticos |
| `tests/` | Suite de regresión y pruebas de la interfaz |
| `ops/scheduler/` | Planificador host, publicación de estado, generador systemd y pruebas |
| `scripts/` | Automatización de ensayos y emulación de restricciones del enlace |
| `resultados/`, `evidencia/` | Tablas, registros e índices de trazabilidad |
| `docs/` | Documentación técnica y registros históricos |

## Configuración de referencia

| Servicio | Equipo | CPU | RAM |
|---|---|---:|---:|
| Mosquitto | PC1 | 0,5 | 64 MiB |
| Edge | PC1 | 0,5 | 512 MiB |
| Cloud | PC2 | 0,5 | 128 MiB |
| Trainer (bajo demanda) | PC2 | 1 | 3 GiB |

El modelo operativo es `rf-a288fc78989a`. El receptor Cloud utiliza `CLOUD_RETRAIN=0`; el entrenamiento se ejecuta de forma aislada y no modifica los modelos operativos. Broker, Cloud y trainer tienen el límite de memoria+swap igual a la RAM. Edge conserva el límite de memoria de 512 MiB y la política original de swap (512 MiB adicionales observados durante la aceptación final).

## Instalación y demostración

1. Clonar la rama de entrega o la etiqueta técnica en ambos ordenadores. Situarse en este directorio.
2. Para la entrega con Cloud AI seguir la [guía dedicada del planificador](docs/CLOUD_AI_SCHEDULER.md). El [despliegue técnico anterior](docs/DESPLIEGUE_FINAL.md) queda como referencia histórica. Las instrucciones de instalación nueva no son instrucciones de migración de un entorno con datos existentes.
3. Acceder al dashboard a través del túnel SSH documentado.
4. Ejecutar una prueba nominal desde PC1 cuando ambos servicios estén disponibles.

Ejemplo para una instalación nueva ya configurada, en PowerShell (PC1):

```powershell
docker compose -f docker-compose.scheduler-edge.yml run --rm --no-deps simulator python -m lab.mqtt_run --scene normal --nodes 1000 --clients 1 --cycles 2 --period 10 --speed 1 --seed 42
```

La prueba genera 2000 lecturas de 1000 nodos virtuales con un único cliente MQTT. Permite verificar la integración, no la escalabilidad con 1000 conexiones independientes. Para ensayos de flota, véanse los protocolos e índices de evidencias. No utilizar `docker compose down -v` sobre una instalación cuyos datos deban conservarse.

## Reproducción offline

Los estudios y la suite de regresión pueden ejecutarse en un entorno independiente sin modificar los servicios activos. Véase [REPRODUCIR.md](docs/REPRODUCIR.md).

El archivo `models/forest.json` contiene el modelo congelado. SHA-256:

`31fc35607f7dd8b147b6cb0bdcbd86e24484c8b8046f015c71fba614757c4a7b`

## Documentación y resultados

- [Índice técnico](docs/INDEX.md).
- [Cloud AI: instalación y política](docs/CLOUD_AI_SCHEDULER.md).
- [Cloud AI: aceptación](docs/CLOUD_AI_ACCEPTANCE_20261208.md).
- [Aceptación física definitiva](docs/FINAL_ACCEPTANCE_20261207.md).
- [Reproducción independiente y límites de la evaluación](docs/INDEPENDENT_REPRODUCTION_20261208.md).
- [Índice de evidencias y procedencia](evidencia/LEEME.md).
- [Índice experimental CSV](evidencia/INDICE_EXPERIMENTOS.csv).
- [Resultados publicados](resultados/).

Los documentos de fases previas mantienen su fecha, revisión y alcance experimental. Sus instrucciones antiguas no sustituyen el Compose de dos equipos ni la guía de despliegue definitiva.

**Alcance:** prototipo académico evaluado mediante simulación; no validado para protección contra incendios reales.
