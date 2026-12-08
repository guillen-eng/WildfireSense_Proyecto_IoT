# Reproducción de la implementación y de los estudios experimentales

Los siguientes comandos se ejecutan desde `demos/edge1000-v4` en un entorno independiente, preferiblemente Linux con Python 3.12. La reproducción no requiere acceder a la base de datos operativa ni promover modelos. Las salidas se escriben en directorios nuevos.

## Dependencias y regresión

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --no-index -r requirements.txt
python -m unittest discover -s tests -v
node tests/dashboard_views.test.js
PYTHONPATH="$PWD" python -m unittest discover -s ops/scheduler -v
```

La aceptación de 8 de diciembre registró 137 tests del repositorio; el paquete portable de host tiene 31 tests ejecutados separadamente. No se suma una suite anterior a una posterior. La suite Python requiere el cliente MQTT incluido en el repositorio. La prueba de interfaz requiere Node.js. La ejecución de referencia de 132 pruebas se registró en el cierre de `1e08f9e`. Una auditoría independiente posterior de `79ae554` informó de 132 pruebas superadas y de la prueba JavaScript correcta (Python 3.13.18, Node 22.23.4). El log original de aceptación no se ha recuperado; véase [reproducción independiente](INDEPENDENT_REPRODUCTION_20261208.md).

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

## Integración y entrenamiento actuales

Para una instalación nueva y dedicada, seguir [CLOUD_AI_SCHEDULER.md](CLOUD_AI_SCHEDULER.md). Para una instalación existente, conservar sus nombres, volúmenes, imágenes y unidades hasta una migración planificada. No lanzar un segundo receptor contra el mismo volumen. La validación Compose no arranca contenedores.

```bash
export EDGE_MQTT_BIND_IP=192.0.2.10
export EDGE_MQTT_HOST="$EDGE_MQTT_BIND_IP"
export EDGE_MQTT_PORT=18883
export CLOUD_MODELS_DIR="$PWD/models"
export CLOUD_STATE_VOLUME=wf-repro-config-check
docker compose -f docker-compose.scheduler-edge.yml --profile demo config --quiet
docker compose -f docker-compose.scheduler-cloud.yml --profile training config --quiet
```

La dirección reservada 192.0.2.10 sirve solo para validar la sintaxis. No ejecutar up con ella. Para una prueba nueva en VM/CI usar su IP real, servicios y volúmenes desechables independientes. La prueba de una máquina no es una aceptación física de dos máquinas. La [referencia P1–P10](DESPLIEGUE_FINAL.md) y el [procedimiento antiguo fijado](https://github.com/guillen-eng/WildfireSense_Proyecto_IoT/blob/fa8ad009e24119eadd52be01c35e85820dc062ea/demos/edge1000-v4/docs/REPRODUCIR.md) se conservan por trazabilidad; no seguirlos para sustituir el scheduler actual.

## Comprobación limpia publicada

El [recibo CI](CI_ACCEPTANCE_20261208.md) registra el arranque en un runner Linux desechable con las plantillas scheduler exactas, 1.000 clientes y 2.000 lecturas aceptadas, más una invocación del scheduler que correctamente no entrena. Las pruebas unitarias, hashes y validación de configuración son independientes de la prueba de integración. No reutilizar el workflow de CI en los dos equipos activos; no mide su latencia ni repite P1–P10.

## Alcance

Seis clases y ocho características causales. Preaviso no equivale a sospecha corroborada. TTD se mide desde la ignición sintética; procesamiento/entrega en tiempo de ejecución. Los resultados negativos, fallos y límites son parte de la evidencia. La aceptación del 8 de diciembre corresponde al mismo laboratorio con instalación separada, no a otra infraestructura. No promover modelos por superar únicamente una puerta sintética.
