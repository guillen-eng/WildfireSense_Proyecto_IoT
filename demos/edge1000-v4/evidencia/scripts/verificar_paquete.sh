#!/bin/sh
# Ejecutar desde evidencia/: valida hashes y reproduce tablas y resumenes.
set -e
sha256sum -c MANIFEST_SHA256.txt --quiet && echo "hashes OK"
python3 -I scripts/reproducir_p4p5_p6p7.py | tail -1
T=$(mktemp -d); cp -r r2_20261207/data r2_20261207/scripts "$T"/
(cd "$T" && python3 -I scripts/rebuild_tables.py >/dev/null)
for f in benchmarks.csv loss_mqtt.csv profiles.csv; do cmp "$T/data/$f" "r2_20261207/data/$f" && echo "rebuild $f identico"; done
python3 -I r2_20261207/scripts/score_online_incidents.py incidentes/incidents_p3.json 2>/dev/null | grep -c first_alarm_s | xargs echo "incidentes puntuados:"
