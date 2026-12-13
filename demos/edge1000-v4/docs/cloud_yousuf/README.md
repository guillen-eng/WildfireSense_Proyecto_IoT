# Parte Cloud de WildfireSense: notas de cierre (Yousuf)

Material de apoyo para la defensa de la parte Cloud. Se basa en la rama `release/wildfiresense-v4-final` (entrega técnica del 8 dic.), en el código de `demos/edge1000-v4/` y en el informe R8. Solo añade documentación: no cambia código, modelo ni evidencias.

Material de esta carpeta:

| Archivo | Para qué |
|---|---|
| `1_cloud_sqlite.png/.svg` | Diapositiva de arquitectura Cloud y SQLite |
| `2_scheduler_gate_rollback.png/.svg` | Diapositiva de reentrenamiento, gate y rollback |
| `capturas/01..06_*.png` | Capturas reales del dashboard en una reproducción local (ver condiciones abajo) |
| `capturas_linux/*.jpeg` | Capturas de la instalación real en PC2 Linux: timer del scheduler y dashboard |
| `slides/A_*.png`, `slides/B_*.png` | Versiones simplificadas en inglés para las diapositivas de la defensa |
| `slides/WildfireSense_Cloud_Yousuf.pptx` | 5 diapositivas de la parte Cloud en inglés, con guion en las notas del orador |

---

## 1. Cómo se almacenan, agrupan y etiquetan los incidentes

**Almacenar.** El Edge publica cada alarma en `edge/alerts` con QoS 1. El receptor valida el mensaje (tipo permitido y tamaño de 64 KiB como máximo), lo guarda en la tabla `alerts` con un `event_hash` único y responde con un ACK de aplicación por `cloud/ack`. Como QoS 1 puede duplicar mensajes, la clave única evita registrar dos veces la misma alarma. La tabla `alerts` es el registro inmutable: nunca se modifica.

Las lecturas de alrededor de la alarma llegan aparte, en `edge/evidence`. Edge selecciona hasta 600 s antes y después en el nodo y en su vecino corroborador. Esas lecturas se guardan en:
- `readings`, que es la ventana del dashboard. Se poda a 6 h por ejecución.
- `training_evidence`, que es una copia persistente sin borrado y la usa el reentrenamiento.

La clave de deduplicación de las lecturas es `(run, node, boot, seq)`.

**Agrupar.** Lo hace `cloud/incidents.py`, solo en lectura: no altera los eventos. Una cadena de alarmas `suspected_fire` forma un mismo incidente si cumplen tres condiciones:
- son de la misma ejecución (`run_id`),
- están en celdas vecinas de la rejilla 32×32 (8 vecinos),
- y no pasan más de 30 min de tiempo simulado entre alarmas vecinas sucesivas.

Los preavisos, el SOS y los eventos de salud no entran en la agrupación. El dashboard ordena los incidentes por hora de recepción, pero agrupa por tiempo simulado. En la prueba de doble foco (P8), dos fuegos separados salen como **dos incidentes distintos**. Es una hipótesis de laboratorio, no un rastreador geográfico real.

**Etiquetar.** Se hace en el dashboard, en la sección "Incidentes y etiquetas", o con `POST /api/labels`. Cada incidente se marca como correcto (`slow_fire` o `fast_fire`) o incorrecto (`dust`, `fog`, `direct_sun` o `normal`) y se guarda en `labels`. Hay dos fuentes posibles: `scenario` (la verdad conocida del simulador, tabla `truth`) y `manual`. **La etiqueta manual prevalece.** La salida del Edge nunca cuenta como etiqueta.

---

## 2. C5, C6 y C7 frente a pruebas operativas y CI

| Tipo | Qué es | Ejemplos con cifras |
|---|---|---|
| **Experimentos de ingeniería C5–C7** (6 dic., registros históricos) | Funcionalidades añadidas y su aceptación en los dos PCs | **C5:** captura selectiva de evidencias (`edge/evidence`, journal, ACK). **C6:** resúmenes zonales (64 zonas) y prueba con Cloud caído (47.981 lecturas aceptadas; 93 pendientes que se vacían al reconectar: 48 lotes de evidencia, 19 alertas, 13+13 resúmenes; 413 filas de evidencia). **C7:** reentrenamiento aislado, gate y transferencia manual con rollback probado en copias separadas. |
| **C7 automático offline** (8 dic.) | Prueba positiva del scheduler con la política relajada solo para el experimento | 3 etiquetas `fast_fire` y 3.234 filas. Candidato `rf-fea9148293b0`: 9/9 escenarios, accuracy 81,36→81,87 %, macro-F1 76,03→77,54 %, 12/12 fuegos, 0/24 falsas alarmas, TTD 629,99→638,32 s. **No se promovió.** |
| **Pruebas operativas** (7 y 8 dic.) | Instalación real en los dos PCs con la política normal | Reinstalación limpia: 2.000/2.000 lecturas normales y 47.981/47.981 de incendio. Migración del archivo con 413/413 evidencias y las 9 tablas intactas. Timer real: 1/10 etiquetas y 1/2 clases, resultado **skipped_insufficient**, que es el comportamiento correcto. |
| **CI** (GitHub Actions) | Tests automáticos en un runner Linux desechable | 137 tests del repositorio y 31 del scheduler. Plantillas Compose exactas con 1.000 clientes y 2.000/2.000 lecturas; scheduler en `skipped_no_new`. No sustituye a la campaña en los dos PCs. |

Idea para defenderlo: **C5, C6 y C7 demuestran que el mecanismo funciona. Las pruebas operativas demuestran que la instalación real hace lo correcto con pocos datos. El CI demuestra que el código y las plantillas se pueden reproducir.**

En la versión final del informe (R8.3), C5 ya aparece nombrado en el mapa de experimentos y en el apartado de evidencias de incidentes.

---

## 3. Capturas del dashboard (carpeta `capturas/`)

Son **capturas reales** del dashboard de la rama release, tomadas el 12/12/2026 en una reproducción local en un solo PC con Docker (broker, Edge y Cloud). Se reprodujeron tres ejecuciones simuladas: `normal`, `fast_fire` (semilla 42) y `dual_fire` (semilla 43). **No son las de la instalación de dos PCs** del 7 y 8 de diciembre, así que en la presentación conviene decir "local reproduction".

| Archivo | Qué muestra |
|---|---|
| `01_resumen_kpis.png` | Alarmas, incidentes, SOS, lecturas en ventana y modelo activo `rf-a288fc78989a` |
| `02_propagacion_incendio.png` | Mapa 32×32 con los **2 incidentes separados** del doble foco y la curva de PM2,5 |
| `03_zonas.png` | Resumen ambiental por zonas (64 zonas, 4 variables) |
| `04_incidentes_etiquetas.png` | Tabla de incidentes, con uno etiquetado a mano como **CORRECTA · fast_fire (manual)** |
| `05_modelo_reentrenamiento.png` | Con `CLOUD_RETRAIN=0`, como en la instalación real. Aquí sale "Planificador externo sin estado disponible" porque el scheduler solo corre en el Linux de PC2 |
| `06_historial_avisos.png` | Historial de avisos recibidos |

### Capturas de la instalación real en PC2 Linux (carpeta `capturas_linux/`)

Capturas facilitadas por el equipo el 12/12/2026 desde el PC Linux operativo, sin forzar ningún reentrenamiento:

| Archivo | Qué muestra |
|---|---|
| `scheduler_terminal_pc2.jpeg` | `wf-scheduler-operational.timer` activo desde el 10 dic., comprobación cada 15 min tras terminar la anterior; `/api/scheduler` devuelve `skipped_insufficient` (1 etiqueta efectiva nueva, 1 clase `fast_fire`, política 10 etiquetas / 2 clases / 6 h), `last_candidate: null`, `exit_code: 0` |
| `dashboard_scheduler_pc2.jpeg` | Dashboard de la instalación real: incidente etiquetado `fast_fire` (manual), planificador externo "Datos insuficientes · 1/10 etiquetas nuevas · 1/2 clases efectivas · sin promoción automática", modelo `rf-a288fc78989a` |

Para explicar un caso positivo de reentrenamiento se usan los resultados archivados de C7, separados de esta comprobación operativa.

---

## 4. Pantallas para la demo (en este orden, unos 4 min)

1. **Resumen (KPIs):** MQTT conectado, modelo `rf-a288fc78989a` y totales. Sirve para "Cloud architecture".
2. **Propagación del incendio:** elegir "TODOS LOS FOCOS" del run de doble foco y pulsar Reproducir. Sirve para "dashboard and history".
3. **Incidentes y etiquetas:** enseñar un incidente agrupado y su etiqueta manual. **No modificar etiquetas en directo** (lo dice el guion de defensa). Sirve para "labelling".
4. **Zonas e historial:** de pasada, para el "archive". Las evidencias son las lecturas alrededor de cada alarma.
5. **Modelo y reentrenamiento:** estado del planificador, cuántas etiquetas faltan y que no hay promoción automática. Después, el recibo C7 ya registrado (tabla del gate). Sirve para "periodic retraining" y "validation and transfer".

Reglas del guion oficial (`DEFENSA_Y_RESULTADOS.md`): no forzar un candidato, no reiniciar servicios y no cortar el SSH durante la presentación.

---

## 5. Aportaciones de Yousuf Harkaoui Ftili

Área asignada en el informe R8.3: *Cloud architecture, data persistence, dashboard visualisation, model retraining and validation.*

Aportaciones concretas registradas en esta carpeta:

- Revisión del código Cloud de la entrega (`cloud/app.py`, `cloud/readings.py`, `cloud/incidents.py`, `cloud/labels.py`, `ops/scheduler/`, `lab/model_gate.py`, `lab/model_exchange.py`) y documentación de su funcionamiento.
- Esquema de la arquitectura Cloud y del almacenamiento SQLite (10 tablas, flujo MQTT → receptor → SQLite → API/dashboard).
- Esquema del ciclo de reentrenamiento: scheduler, trainer aislado, gate sintético, transferencia manual y rollback.
- Reproducción local del sistema (broker, Edge y Cloud con Docker) con escenarios normal, fast_fire y dual_fire, y capturas del dashboard, incluido el etiquetado manual de un incidente.
- Explicación de cómo se almacenan, agrupan y etiquetan los incidentes.
- Clasificación de C5, C6 y C7 frente a las pruebas operativas y el CI, con sus cifras.
- Revisión de los apartados Cloud del informe frente al repositorio (cifras coherentes; propuesta de nombrar C5, incorporada en R8.3).
- Guion de pantallas Cloud para la demostración.
