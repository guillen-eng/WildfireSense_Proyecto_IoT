# Parte Cloud de WildfireSense: notas de cierre (Yousuf)

Material de apoyo para la defensa de la parte Cloud. Se basa en la rama `release/wildfiresense-v4-final` (entrega técnica del 8 dic.), en el código de `demos/edge1000-v4/` y en el informe R8. Solo añade documentación: no cambia código, modelo ni evidencias.

Material de esta carpeta:

| Archivo | Para qué |
|---|---|
| `1_cloud_sqlite.png/.svg` | Diapositiva de arquitectura Cloud y SQLite |
| `2_scheduler_gate_rollback.png/.svg` | Diapositiva de reentrenamiento, gate y rollback |
| `capturas/01..06_*.png` | Capturas reales del dashboard (ver condiciones abajo) |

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

**Hueco en el informe R8:** cita C6 y C7 pero **no nombra C5**. El contenido está en el apartado 4.3 ("incident evidence") sin la etiqueta. Si podéis tocarlo, bastaría con añadir "(C5)" en ese apartado y en el mapa de experimentos de la introducción.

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

**Lo que falta y solo se puede sacar del PC Linux (Joan o Abel):** la pantalla del planificador con su estado real, que según la aceptación del 8 dic. muestra "1/10 etiquetas nuevas, 1/2 clases efectivas, sin promoción automática". Pídeles esa captura.

---

## 4. Pantallas para la demo (en este orden, unos 4 min)

1. **Resumen (KPIs):** MQTT conectado, modelo `rf-a288fc78989a` y totales. Sirve para "Cloud architecture".
2. **Propagación del incendio:** elegir "TODOS LOS FOCOS" del run de doble foco y pulsar Reproducir. Sirve para "dashboard and history".
3. **Incidentes y etiquetas:** enseñar un incidente agrupado y su etiqueta manual. **No modificar etiquetas en directo** (lo dice el guion de defensa). Sirve para "labelling".
4. **Zonas e historial:** de pasada, para el "archive". Las evidencias son las lecturas alrededor de cada alarma.
5. **Modelo y reentrenamiento:** estado del planificador, cuántas etiquetas faltan y que no hay promoción automática. Después, el recibo C7 ya registrado (tabla del gate). Sirve para "periodic retraining" y "validation and transfer".

Reglas del guion oficial (`DEFENSA_Y_RESULTADOS.md`): no forzar un candidato, no reiniciar servicios y no cortar el SSH durante la presentación.

---

## 5. Pendiente para el grupo

- **Contribuciones individuales:** la sección está vacía en el informe R8.
- **Confirmar si la memoria final es la R6 o la R8** y dónde está el anexo, que no está en el repo.
- **Captura del planificador** en el PC Linux (estado real del timer).
- **Nombrar C5** en el apartado 4.3 del informe y en el mapa de experimentos.
