# Reproducción de la implementación y de los estudios experimentales

Los siguientes comandos se ejecutan desde `demos/edge1000-v4` en un entorno independiente, preferiblemente Linux con Python 3.12. La reproducción no requiere acceder a la base de datos operativa ni promover modelos. Las salidas se escriben en directorios nuevos.

## Dependencias y regresión

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --no-index -r requirements.txt
python -m unittest discover -s tests -v
node tests/dashboard_views.test.js
```

La suite Python requiere el cliente MQTT incluido en el repositorio. La prueba de interfaz requiere Node.js. La ejecución de referencia de 132 pruebas se registró en el cierre de `1e08f9e`. Una auditoría independiente posterior de `79ae554` informó de 132 pruebas superadas y de la prueba JavaScript correcta (Python 3.13.18, Node 22.23.4). El log original de aceptación no se ha recuperado; véase [reproducción independiente](INDEPENDENT_REPRODUCTION_20261208.md).

## Entrenamiento original reproducible

En un entorno virtual independiente, instalar las dependencias científicas (requiere acceso a PyPI). No escribir sobre `models/forest.json`.

```bash
python -m pip install -r lab/requirements-train.txt
OUT=$(mktemp -d)
python -m lab.train --output "$OUT/forest.json"
sha256sum "$OUT/forest.json" models/forest.json
python -m lab.evaluate --out "$OUT/evaluation"
```

La auditoría independiente informó de igualdad exacta del SHA-256 del RF y de accuracy 0,7945750 y macro-F1 0,7707051. La suite de regresión por sí sola no comprueba el entrenamiento. La reproducción experimental no demuestra validez de campo. Las versiones de las dependencias se especifican en el archivo de requisitos; la imagen de base Docker utiliza una etiqueta, por lo que su digest debe registrarse en nuevas ejecuciones.

## Evaluaciones offline

```bash
python -m lab.paired_detector_study --out candidate/repro_p4p5
python -m lab.spatial_fault_study --out candidate/repro_p6p7
python -m lab.multi_fire_study --out candidate/repro_p8
python -m lab.ood_stress --out candidate/repro_ood
```

Los estudios P4–P8 utilizan sus configuraciones y semillas predefinidas. La opción `--smoke` de los tres primeros ejecuta un subconjunto para comprobación funcional, no reproduce la campaña completa. Los tiempos dependen del hardware. Los resultados publicados se encuentran en [resultados](../resultados/) y [evidencia](../evidencia/LEEME.md).

Para reproducir el estudio ambiental C4 se necesitan los archivos originales de Madrid y el ajuste RESISTO, y las dependencias científicas del entorno de entrenamiento, además de pandas 2.2.3 (no incluido en `lab/requirements-train.txt`). Véase el [protocolo C4](DATOS_C4_ESTUDIO_CONJUNTO.md). Los datos de origen no están incluidos íntegramente en el repositorio.

## Verificación de las evidencias

En Linux, con Python 3 y utilidades POSIX:

```bash
cd evidencia
sh scripts/verificar_paquete.sh
```

El procedimiento comprueba el manifiesto y reconstruye las tablas seleccionadas. No reejecuta todos los ensayos físicos ni verifica las capturas PCAP que no están publicadas. El [índice de experimentos](../evidencia/INDICE_EXPERIMENTOS.csv) identifica las revisiones ejecutadas.

## Integración y entrenamiento

Para el despliegue de dos ordenadores, la prueba MQTT, el snapshot de SQLite y el entrenamiento aislado se utiliza exclusivamente la [guía de despliegue definitivo](DESPLIEGUE_FINAL.md). Los modelos candidatos no se activan automáticamente.

## Independent one-host integration check (fresh Linux host only)

This is a proposed reproduction of the two-service topology on a single physical host, not a replacement for the two-PC validation. It has not yet been executed by the independent auditor. Use a disposable machine/VM with a Docker daemon, Compose, available ports 1883 and 8090, and a trusted private network. Do not execute this section on either existing laboratory PC. The Cloud service uses a fixed container name, so verify that no existing WildfireSense receiver or state volume belongs to this host before proceeding. Never delete or reuse existing data.

```bash
# From demos/edge1000-v4 in a fresh clone
docker ps -a --filter name=wf-iot-cloud
docker volume ls
# Stop here if wf-iot-cloud exists or the selected ports are occupied.
export EDGE_MQTT_BIND_IP="<fresh host LAN IPv4>"
export EDGE_MQTT_HOST="$EDGE_MQTT_BIND_IP"
export CLOUD_MODELS_DIR="$(mktemp -d)"
cp models/forest.json "$CLOUD_MODELS_DIR/forest.json"
export CLOUD_STATE_VOLUME="wf-repro-$(date +%s)-$"
docker volume create "$CLOUD_STATE_VOLUME"
docker compose -p wf-repro-edge -f docker-compose.two-pc-edge.yml config --quiet
docker compose -p wf-repro-cloud -f docker-compose.two-pc-cloud.yml config --quiet
docker compose -p wf-repro-edge -f docker-compose.two-pc-edge.yml up -d --build mosquitto edge
docker compose -p wf-repro-cloud -f docker-compose.two-pc-cloud.yml up -d --build cloud
curl -fsS http://127.0.0.1:8090/api/health
docker compose -p wf-repro-edge -f docker-compose.two-pc-edge.yml run --rm --no-deps simulator \
  python -m lab.mqtt_run --scene normal --nodes 1000 --clients 1 --cycles 2 --period 10 --speed 1 --seed 42
docker compose -p wf-repro-edge -f docker-compose.two-pc-edge.yml ps
docker compose -p wf-repro-cloud -f docker-compose.two-pc-cloud.yml ps
```

Record the commit, OS, Python and Docker versions, container quotas, simulator receipt, Edge status, dashboard run ID and final backlog. Acceptance: 2,000 published/accepted readings, no new fire suspicion in the normal scenario, Cloud available at the end, backlog zero and baseline SHA-256 unchanged. Inspect the receipt rather than assuming success from a zero exit status. This one-client smoke does not demonstrate 1,000 independent connections. Keep the evidence and stop only these disposable Compose projects after the check (without `-v`). The external volume is retained.

## Alcance

La clasificación se realiza sobre seis clases y ocho características causales. La corroboración de incendios depende de persistencia y vecindad; el preaviso no equivale a sospecha corroborada. Los retardos de detección se calculan respecto al instante de ignición sintético, mientras que las latencias de procesamiento y entrega se miden en tiempo de ejecución. Las métricas se interpretan con sus denominadores y escenarios correspondientes.

La [versión técnica archivada](https://github.com/guillen-eng/WildfireSense_Proyecto_IoT/blob/wildfiresense-v4-final/demos/edge1000-v4/docs/REPRODUCIR.md) conserva los procedimientos experimentales anteriores, incluidos los correspondientes a Compose de un equipo.
