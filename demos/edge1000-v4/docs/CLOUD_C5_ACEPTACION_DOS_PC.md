# C5 — Aceptación física de evidencias Edge–Cloud, 06/12/2026

> **Registro histórico de ingeniería.** Los estados y las verificaciones previstas corresponden a la revisión documentada. La configuración vigente y su aceptación se recogen en [despliegue definitivo](DESPLIEGUE_FINAL.md) y [aceptación final](FINAL_ACCEPTANCE_20261207.md).

Fuente: salidas de PowerShell (Windows Edge), curl (Linux Cloud) y captura del dashboard recogidas en registros textuales de ejecución. La evidencia corresponde a los ensayos descritos, no a una repetición independiente. Conservar los JSON originales en ambos equipos. Código ejecutado: 4dd9a1fde9294fc518cab4ffbfee7b13f8786766. RF rf-a288fc78989a, 1000 clientes/nodos, fast_fire, 120 ciclos, periodo 10 s, speed 20, LAN privada; broker Mosquitto en Windows, Cloud en Linux. Ambos ensayos duraron 60.001 s de envío, 1200 s simulados nominales. No radio de campo.

| Métrica | Cloud conectado f66e501d065c seed 42 | Cloud desconectado 5ff7d297fb2f seed 43 |
|---|---:|---:|
| Enviadas / aceptadas | 119701/119701 | 119701/119701 |
| offered_msg_s | 1994.99 | 1994.98 |
| SOS | 1 | 1 |
| Preavisos / sospechas | 33/33 | 33/33 |
| Lotes generados (tras vaciado RAM) | 215 | 221 |
| Lecturas evidencia generadas | 3302 | 3263 |
| Lotes / lecturas descartados | 0/0 | 0/0 |
| Backlog tras vaciado RAM | 0 | 314 |
| Lotes evidencia pendientes | 0 | 221 |
| Processing p95/p99 ms | .182/.345 | .348/.773 |
| Sender-to-decision p95/p99 ms | 4.185/20.461 | 278.023/370.566 |
| Peak RSS acumulado KiB | 56632 | 81080 |

En el segundo ensayo se mantuvo Edge activo; se detuvo y reinició sólo Cloud. Estado a 15:59:24.346 UTC: cloud_available=false, backlog 314 (221 lotes, 67 alertas/SOS, 26 resúmenes). Cloud /api/stats tras reconexión: 172 alertas, 90 resúmenes, 6565 lecturas acumuladas, frente a 105/64/3302 antes; incrementos 67/26/3263. Estado Edge a 16:04:43.390 UTC: cloud_available=true, backlog=0, evidence_pending_batches=0, evidence_dropped_batches=0, evidence_dropped_readings=0; 436 lotes y 6565 lecturas generadas acumuladas; RSS pico 81592 KiB. No se mide demora exacta de recuperación (sólo instantáneas de estado). Coincidencia de recuentos, no reconciliación exhaustiva por ID; no se ha aportado captura del segundo incidente. Primer incidente: 33 nodos, PM2.5 pico 524.2 ug/m3, gráfica visible. Agrupación experimental por run_id, vecinos y tiempo, no detección física de incendios.

Tráfico conectado (delta contadores PUBLISH): entrada 46236431 bytes, subida 631775 bytes, reducción 98.6336%, factor 73.185; sólo PUBLISH MQTT, no TCP/IP/control ni tráfico bidireccional total. Evidencias 536747 bytes PUBLISH. PDR observado de aplicación, no prueba ausencia de retransmisiones/pérdidas de radio.

CPU durante intervalo stats_before→stats_after del segundo ensayo: (123.778-94.160)/(1707.871-1646.805)=0.4850 CPU, cerca de cota configurada 0.5. Comparación de latencias exploratoria: ventanas últimas 50000, distintos seeds, segundo ensayo acumula estados y distinta política de agregación/cola; no atribuir causalidad exclusivamente a desconexión o evidencia. Repetir con estados frescos, mismos seeds emparejados, evidencia ON/OFF y cloud ON/OFF; medir CPU throttle, I/O, backlog y tiempos separados antes de afirmar saturación. Historias en RAM no sobreviven a caída Edge. Capacidad de evidencia acotada y no garantiza pérdidas cero en otros escenarios.

Decisión: aceptación funcional C5 (envío, almacenamiento, visualización primer incidente, recuperación por recuentos y ACK). No promover nuevo RF. No cambios de runtime en este registro. Plan de la fase (histórico): resúmenes zonales y después transferencia de modelo, instrumentación, capacidad, pérdidas MQTT y cierre científico.
