# Contrato de comunicación vigente (V4 + Cloud AI)

Referencia de código: a071eb3. Los mensajes son sintéticos. MQTT 3.1.1 sobre TCP; el broker no ejecuta la lógica de selección.

## Topics y responsabilidades

| Topic (prefijo wildfiresense/) | Publica → suscribe | QoS |
|---|---|---:|
| readings/+ | Simulator → Edge | 0 |
| events/sos | Simulator → Edge | 1 |
| edge/alerts | Edge → Cloud | 1 |
| edge/health | Edge → observadores locales; no suscripción Cloud | 1 |
| cloud/analysis | Edge → Cloud | 1 |
| edge/evidence | Edge → Cloud | 1 |
| edge/status | Edge → Cloud/simulador | 0 |
| edge/status/request | Simulator → Edge | 0 |
| edge/ping | Edge → Cloud | 0 |
| cloud/pong | Cloud → Edge | 0 |
| cloud/ack | Cloud → Edge | 1 |

Telemetría v1: [ejemplo](telemetria_v1.json), validada por [edge/contract.py](../edge/contract.py); incluye run_id, node_id, seq, timestamp ISO con zona horaria, timebase, type y measurements (pm25_ug_m3, pm10_ug_m3, air_temperature_c, relative_humidity_pct). La verdad/etiqueta no se admite en la lectura. El formato raw de escenarios se adapta para reproducción.

## Agregación: dos contratos distintos

**Global:** cada décima lectura aceptada aporta PM2.5. Ventana de 5 s reales o 512 muestras. Edge envía un objeto con event_id, generated_at, computed_by=cloud y samples (lista de números, 1..512) si el enlace cumple RTT ≤250 ms y pong ≤6 s; de lo contrario envía computed_by=edge, n, mean_pm25 y max_pm25. Los paquetes usan el mismo topic. Cloud conserva el modo de cálculo. No es el offloading de RF.

**Zonal:** [edge/zones.py](../edge/zones.py) produce schema=zones-v1, run_id, computed_by=edge, from_ts/to_ts (segundos de tiempo de lectura), expected_nodes y zones (64 objetos). El emisor añade event_id y generated_at. Cada objeto contiene zone, n, reporting_nodes, expected_nodes, suspect_nodes, alarm_nodes y min/mean/max para pm25, pm10, temperature, humidity. Una zona vacía tiene estadísticas null. La rejilla es 32×32, bloques 4×4, identificador z_y_x. Cloud valida la ventana completa y conserva zonas vacías. El antiguo formato de zona única permanece aceptado por compatibilidad, pero no es el contrato activo.

## Evidencia y fiabilidad

[edge/evidence.py](../edge/evidence.py) selecciona lecturas próximas a sospecha corroborada, riesgo aislado experimental o SOS, de los nodos implicados. Ventana ±600 s simulados, historia máxima 64 por clave, 128 capturas y lotes limitados; journal máximo 256 lotes de evidencia pendientes. No se garantiza capturar toda la ventana ante presión de recursos. El lote tiene event_id, batch_id, run_id, readings; ejemplo histórico del formato compatible: id, ts, seq, boot_id, kind y values (PM2.5, PM10, temperature, humidity). Consultar el emisor y parser actuales para variantes exactas. Cloud acepta hasta 1 MiB y 5.000 lecturas por lote y deduplica por (run_id,node,boot_id,seq).

ACK de aplicación: `{"event_id":"identificador"}` después de almacenar o verificar duplicado. Conflictos/errores no equivalen a aceptación. QoS1 MQTT por sí solo no garantiza persistencia. El journal conserva críticos/resúmenes y reintenta; las evidencias opcionales pueden perderse al alcanzar su límite. Salud queda confirmada localmente. La tabla readings tiene retención móvil de seis horas por ejecución; training_evidence conserva copia persistente antes del borrado de visualización.

## API y aprendizaje

GET /api/health, /api/stats, /api/summaries, /api/alerts, /api/incidents, /api/readings, /api/nodes, /api/zones y /api/scheduler. El último presenta estado de solo lectura del planificador, no liveness. POST /api/labels y /api/truth permiten revisión explícita; prevalece la etiqueta manual. La predicción no es ground truth.

En la instalación actual CLOUD_RETRAIN=0. Los endpoints heredados /api/models y POST /api/retrain, /api/models/promote, /api/models/rollback no son mecanismos operativos activos. El scheduler Linux genera un snapshot consistente, aplica la política de elegibilidad, inicia un trainer sin red y conserva el candidato/gate. La activación es un procedimiento de mantenimiento independiente, no una actualización MQTT automática. Ver [guía](CLOUD_AI_SCHEDULER.md) y [aceptación](CLOUD_AI_ACCEPTANCE_20261208.md).
