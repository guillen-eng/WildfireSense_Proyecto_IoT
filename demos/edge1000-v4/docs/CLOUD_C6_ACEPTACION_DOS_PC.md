# C6 — Aceptación funcional dos PC (06/12/2026)

> **Registro histórico de ingeniería.** Los estados y las verificaciones previstas corresponden a la revisión documentada. La configuración vigente y su aceptación se recogen en [despliegue definitivo](DESPLIEGUE_FINAL.md) y [aceptación final](FINAL_ACCEPTANCE_20261207.md).

Código ejecutado: 0f0ae8536fc98339867f3181c03b5f1f7f02a8f1. Fuente: terminales Windows/Linux recogidas en registros textuales de ejecución, sin repetición independiente. Edge Windows, Cloud Linux, MQTT LAN; RF rf-a288fc78989a. Escenario normal run ae912d0a4428, 1000 nodos, 12 ciclos, periodo 10 s, speed 2, seed 42 según comando indicado anteriormente. Escenario fast_fire run 5032818f9bae, 1000 clientes y nodos, 48 ciclos, periodo 10 s, speed 8, seed 44, 59.999 s de envío, 799.69 msg/s. Cloud detenido antes del segundo ensayo; se conservó proceso Edge.

| Métrica | Normal conectado | Incendio desconectado |
|---|---:|---:|
| Lecturas aceptadas | 12000 | 47981 |
| Lecturas agregadas tras flush | 12000 | 47981 |
| Ventanas zonales nuevas | 13 | 13 |
| SOS / sospechas / preavisos | 0/0/0 | 1/9/9 |
| Lotes / lecturas evidencia nuevos | 0/0 | 48/413 |
| Evicciones zonales | 0 | 0 |
| Evidencias descartadas | 0 | 0 |
| Backlog tras flush antes de recuperación | 0 | 93 |
| Backlog final | 0 | 0 |
| Processing p95/p99 ms | .316/.513 | .289/.514 |
| Sender-to-decision p95/p99 ms | 20.777/29.759 | 8.899/23.535 |
| Pico RSS acumulado final KiB | 38228 | 60940 |

PDR incendio 47981/47981=1 observado a nivel aplicación. No se aporta JSON del simulador normal en esta revisión; no inferir PDR normal sólo de recuentos Edge. Las ventanas de latencia no son idénticas (12000 y últimas 50000, segundo incluye parte de tráfico normal); distintas tasas y escenarios, no comparación causal de latencia.

A 17:05:01.314 UTC: cloud_available=false, backlog 93=48 evidencias+19 alertas/SOS+13 resúmenes globales+13 zonales. Tras recuperación: cloud_available=true, backlog=0, evidence_pending_batches=0, zone_readings=readings=59981, zone_windows=26, sin descartes/evicciones. Cloud total_zone_windows=26, total_summaries=116, total_alerts=191, stored_readings=6978 (incremento de 413 frente al cierre C5). API /zones devuelve 64 zonas, run 5032818f9bae, max PM2.5 de la última ventana 262.6 ug/m3, suma alarm_nodes=8 (no equivale a total de sospechas). En normal API confirma 64 zonas y 1000 nodos previstos. Recuperación por recuentos y confirmaciones, no auditoría exhaustiva de IDs; no se mide demora exacta.

Tráfico PUBLISH normal: 4624938 bytes entrada, 288867 subida, reducción 93.7542%, factor 16.01. Incendio+recuperación: delta entrada 18518995, delta subida 376850, reducción 97.9651%, factor 49.14. Incluye resúmenes, alertas, evidencia y posibles reintentos PUBLISH según contadores; no mide TCP/IP completo. No comparar causalmente con C5 sin ensayos emparejados. El coste marginal de C6 queda pendiente. CPU media incendio durante intervalo de stats 12.812/60.318=0.2124 CPU; no representa saturación.

Decisión: aceptación funcional de agregación, almacenamiento y recuperación C6. Pendiente evidencia visual específica de tabla zonal (captura anterior confirma dashboard accesible, no muestra esa tabla), salida de suite completa y medición overhead. Mantener RF, no modificar otros servicios independientes del host ni main. Siguiente C7: transferencia controlada de modelos, integridad, activación y rollback. Conservar JSON originales y captura localmente.
