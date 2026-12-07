# Trazabilidad: resultado del informe -> evidencia -> reproduccion

Rutas relativas a `evidencia/`. "Repo" = `demos/edge1000-v4/resultados/` (ya versionado). Todos los run_id estan en `INDICE_EXPERIMENTOS.csv`.

| Resultado (informe R2 / R3) | Evidencia primaria | Tabla derivada | Reproduccion |
|---|---|---|---|
| Capacidad x1..x60, ablacion C5/C6, fallo sostenido x20/x30/x60 | `r2_20261207/data/raw/<run>/` (config, edge_before/final, simulator, summary, cgroup) | `r2_20261207/data/benchmarks.csv` (28 filas); repo `p2*_*.csv` | `python -I r2_20261207/scripts/rebuild_tables.py` (identico byte a byte) |
| Perfilado por etapas (73 registros) | `raw/*/edge_profile.json`, `simulator.json` (simulator_profile), `data/cloud_profile_session.json` | `r2_20261207/data/profiles.csv` | `rebuild_tables.py` |
| Perdidas MQTT / omisiones P3a y TTD | `raw/*/simulator.json` (`loss`) | `r2_20261207/data/loss_mqtt.csv`; repo `p3a_*`, `p3b_*` | `rebuild_tables.py` |
| TTD online (192,56 s, 202,56 s, 367,12 s, 347,12 s) | `incidentes/incidents_p3.json` | `r2_20261207/data/online_ttd.csv` | `python -I r2_20261207/scripts/score_online_incidents.py incidentes/incidents_p3.json` |
| Cuotas Broker 0,5 CPU/64 MiB y Cloud 0,5 CPU/128 MiB (P3e) | `p3e_p3f/*d6b674*`, `red_logs/*_restricted.*` | repo `p3e_*` | inspeccion de `cpu.stat`/`memory.events` en los `*_before/after` |
| Red limitada rate32/rate128/delay150 (P3f) | `p3e_p3f/*a5848d*`, `red_logs/rate*`, `delay150*`, `p3f_edge_status.jsonl` | repo `p3f_network_status_*.csv` | lectura directa |
| RF frente a reglas, periodos 10/30/60/120 s (P4/P5) | `p4_p5/episodes.csv` (1.260) | `p4_p5/summary.json`; repo `p4_p5_summary_*.csv` | `python -I scripts/reproducir_p4p5_p6p7.py` |
| Geometria 9/49/400/1000 nodos, cobertura vs huella (P6) | `p6_p7/geometry.csv` (84) | `p6_p7/summary.json` | idem |
| Corrupcion freeze/noise/bias/drift/spikes/saturation (P7) | `p6_p7/faults.csv` (504) | `p6_p7/summary.json` | idem |
| Multi-fuego offline P8 (3 escenas x 3 semillas) | `p8_offline/p8-*.json` | `p8_offline/summary.csv`; repo `p8_multi_fire_summary_*.csv` | lectura directa |
| Multi-fuego online P8 (dual_fire, large_fire) | `p8_online/*/`, `incidentes/p8_online_incidents.json` | repo `p8_online_summary_*.csv` | lectura directa |
| Endurance 1 h normal x1 (P9; 88,09 % reduccion) | `p9/run/*`, `p9/resources.tsv`, `p9/status.jsonl`, `p9/cloud/` | repo `p9_*_summary_*.csv` | `edge_final.json`: bytes `in_publish_bytes`/`up_publish_bytes` |
| Incendio nominal x1 (P10; 87,79 %) | `p10/*/` | repo `p10_nominal_fire_summary_*.csv` | idem |
| Linea base 30-nov (x5..x30) | `historico_20261130/` | `capacidad_20261130_resumen.csv` | solo x5 recomputable (14,7 % de un nucleo) |
| Fondo ambiental, estudio conjunto, entrenamiento, puerta de modelos | `r2_20261207/data/joint_runs.csv` (720), `training_runs.csv` (1.320), `model_gate.json`, `climate_fit.json` | repo `joint_background/`, `robust_training/` | scripts `lab/joint_background_study.py`, `lab/robust_training_study.py` |
| Datos Madrid/RESISTO/Smoke (calibracion generador) | `research/results/`, `research/notebooks/` | repo `madrid_reference_*.csv`, `resisto_climate/` | notebooks 00/01 con `Dataset.zip` original |
| Capturas LAN (bytes de trama vs MQTT) | PCAP no publicados | `r2_20261207/data/packet_capture_summary.csv`; repo `p3c_*.csv` | solo resumen; PCAP originales conservados por el equipo |

Huecos de trazabilidad: la reconstruccion de `joint_runs.csv`, `training_runs.csv` y de los gráficos PDF no tiene script en el paquete (se generaron con `lab/*` y herramientas del informe); y los PCAP no son verificables sin el original.
