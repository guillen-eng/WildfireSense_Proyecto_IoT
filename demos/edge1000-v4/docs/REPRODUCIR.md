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

La suite Python requiere el cliente MQTT incluido en el repositorio. La prueba de interfaz requiere Node.js. La ejecución de referencia de 132 pruebas se registró en el cierre de la revisión `1e08f9e`; el log original de esa ejecución no forma parte del recibo publicado. El resultado de una nueva ejecución debe registrarse de forma independiente.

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

## Alcance

La clasificación se realiza sobre seis clases y ocho características causales. La corroboración de incendios depende de persistencia y vecindad; el preaviso no equivale a sospecha corroborada. Los retardos de detección se calculan respecto al instante de ignición sintético, mientras que las latencias de procesamiento y entrega se miden en tiempo de ejecución. Las métricas se interpretan con sus denominadores y escenarios correspondientes.

La [versión técnica archivada](https://github.com/guillen-eng/WildfireSense_Proyecto_IoT/blob/wildfiresense-v4-final/demos/edge1000-v4/docs/REPRODUCIR.md) conserva los procedimientos experimentales anteriores, incluidos los correspondientes a Compose de un equipo.
