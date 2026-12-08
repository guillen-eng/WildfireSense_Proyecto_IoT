# WildfireSense

**Detección temprana de anomalías compatibles con incendios mediante IoT e inteligencia distribuida Edge–Cloud.**

Universidad de Málaga · IoT y V2X · Curso 2026/2027  
Joan Alejandro Guillen Muñoz · Lola Ruiz Verdugo · Abel Tamsamani Molina · Yousuf Harkaoui Ftili

> Prototipo académico evaluado con simulación. No constituye un sistema certificado de protección forestal ni una validación con incendios reales.

## Empieza aquí

| Objetivo | Documento |
|---|---|
| Entender el sistema y los flujos | [Arquitectura y decisiones](demos/edge1000-v4/docs/ARCHITECTURE.md) |
| Instalar en dos ordenadores | [Guía Edge–Cloud con planificador](demos/edge1000-v4/docs/CLOUD_AI_SCHEDULER.md) |
| Reproducir pruebas y experimentos | [Reproducción](demos/edge1000-v4/docs/REPRODUCIR.md) |
| Interpretar y defender resultados | [Resultados y defensa](demos/edge1000-v4/docs/DEFENSA_Y_RESULTADOS.md) |
| Comprobar la aceptación | [7 de diciembre](demos/edge1000-v4/docs/FINAL_ACCEPTANCE_20261207.md) · [8 de diciembre](demos/edge1000-v4/docs/CLOUD_AI_ACCEPTANCE_20261208.md) |
| Navegar por toda la documentación | [Índice técnico](demos/edge1000-v4/docs/INDEX.md) · [Evidencias](demos/edge1000-v4/evidencia/LEEME.md) |

## 1. Arquitectura

```mermaid
flowchart LR
  S["1 · Fuente: sensores virtuales"] -->|"Telemetría / SOS"| B["2 · Broker MQTT"]
  B -->|"Lecturas y SOS"| E["3 · Servicio Edge"]
  E -->|"Alertas, agregados, evidencia"| B
  E <-->|"Características / decisión"| I["4 · IA Edge: RF"]
  B -->|"Datos seleccionados / ping"| C["5 · Cloud: SQLite y dashboard"]
  C -->|"ACK / pong"| B
  C -->|"Snapshot y etiquetas"| T["6 · IA Cloud: scheduler y trainer"]
  T -->|"Estado de comprobación"| C
  T -.->|"Bundle aprobado; transferencia manual"| I
```

El broker encamina mensajes por suscripciones MQTT; **Edge decide qué datos publica**. La IA de incendios, persistencia, corroboración espacial y SOS no dependen de la disponibilidad de Cloud. La única tarea desplazable es el cálculo global sobre una muestra de PM2.5. La agregación zonal de las cuatro variables permanece en Edge. Cloud recibe datos seleccionados, mantiene el histórico y permite revisar incidentes; un planificador Linux puede iniciar entrenamiento aislado, sin promoción automática.

## 2. Configuración de referencia

| Servicio | Equipo | Cuota CPU (núcleos lógicos) | RAM |
|---|---|---:|---:|
| Mosquitto 2.0.21 | PC1 Windows | 0,5 | 64 MiB |
| Edge / Random Forest | PC1 Windows | 0,5 | 512 MiB |
| Receptor Cloud | PC2 Linux | 0,5 | 128 MiB |
| Trainer aislado | PC2 Linux | 1 | 3 GiB |

Sensor virtual: PM2.5, PM10, temperatura y humedad relativa; 1.000 posiciones activas de una rejilla 32×32. Periodo nominal 10 s → 100 lecturas/s si todos los nodos están activos. Las cuotas no incluyen los hosts ni el simulador. Edge conserva hasta 512 MiB de swap adicional observado; los demás servicios indicados no tienen swap adicional. El entrenador no tiene red.

## 3. Resultados principales

| Ensayo | Resultado | Interpretación |
|---|---|---|
| P9 normal, una hora | 360.000/360.000 aceptadas; 1.000 clientes; p95 entrega 18,50 ms | Estabilidad nominal en laboratorio |
| P10 incendio nominal | 47.981/47.981; 9 sospechas, 1 SOS; p95 entrega 14,58 ms | 19 lecturas previstas no generadas por destrucción virtual |
| Reducción MQTT PUBLISH | P9 88,09%; P10 87,79% | Bytes PUBLISH, no energía ni tráfico total |
| P2 carga sostenida | 1.999,58 mensajes/s durante 300 s; p95 272,78 ms | Recepción completa, fuera del objetivo de 100 ms; a x30 PDR 41,35% |
| P4 RF / reglas | 60/60 ambos; FP 0/120 vs 34/120; TTD 595,67 vs 581,11 s | Ventaja de especificidad sintética, no de rapidez |
| P8 multifoco | 12/12 focos offline; dos incidentes separados online dual | Agrupación bajo geometrías ensayadas |
| 8 dic. reinstalación | 2.000/2.000 normal y 47.981/47.981 incendio; 413 evidencias migradas intactas | Mismos dos equipos, entorno separado |
| C7 automático offline | 3 etiquetas, 3.234 filas; candidato rf-fea9148293b0, 9/9 escenarios | Mecanismo demostrado; no promoción |
| Concurrencia | +3.661 lecturas Edge y +7 ventanas globales y zonales en 36,3 s; 19 observaciones | Recepción observada durante entrenamiento, no equivalencia de latencias |

Los denominadores, revisiones y límites se detallan en [resultados y defensa](demos/edge1000-v4/docs/DEFENSA_Y_RESULTADOS.md). El PDR de aplicación es aceptadas/publicadas, no aceptadas/planificadas cuando hay omisión o destrucción. Los resultados P1–P10 no se sustituyen por las pruebas de aceptación posteriores.

## 4. Reproducción

```bash
git clone --branch release/wildfiresense-v4-final https://github.com/guillen-eng/WildfireSense_Proyecto_IoT.git
cd WildfireSense_Proyecto_IoT/demos/edge1000-v4
```

La instalación vigente utiliza los Compose `docker-compose.scheduler-edge.yml` y `docker-compose.scheduler-cloud.yml`. Los Compose anteriores conservan la referencia de la campaña y de estudios experimentales; no mezclar sus volúmenes o nombres de servicios.

La versión operativa validada es el RF `rf-a288fc78989a`, SHA-256 `31fc35607f7dd8b147b6cb0bdcbd86e24484c8b8046f015c71fba614757c4a7b`. La revisión de código consolidado es `a071eb31e71f4e7d906903483aa6740571eac356`. La etiqueta técnica anterior [wildfiresense-v4-final](https://github.com/guillen-eng/WildfireSense_Proyecto_IoT/tree/wildfiresense-v4-final) identifica la aceptación original, no el scheduler posterior. Los prototipos retirados del árbol académico se conservan íntegros en [la revisión histórica](https://github.com/guillen-eng/WildfireSense_Proyecto_IoT/tree/fa8ad009e24119eadd52be01c35e85820dc062ea); no se ha reescrito el historial.

## 5. Validación de la entrega técnica

[Recibo de CI](demos/edge1000-v4/docs/CI_ACCEPTANCE_20261208.md): 137 tests del repositorio y 31 del planificador, JavaScript, 408 hashes de evidencia, reconstrucción de tres tablas, 254 enlaces relativos y 96 fuentes Python en la revisión probada. Ambos trabajos CI concluyeron con éxito. La prueba de arranque verificó también la política operativa sin etiquetas nuevas. Los resultados se vinculan al commit probado, no a futuros cambios.

## 6. Límites y estado de entrega

- El entrenamiento positivo periódico se demostró sobre una copia C7 de una sola clase; la política operativa requiere diez etiquetas nuevas/modificadas y dos clases efectivas, con seis horas de separación entre ciclos completados. Con una etiqueta el scheduler correctamente no entrena.
- Cambio de distribución, sensores correlacionados y cobertura limitada pueden producir falsas sospechas o ausencia de detección. La selección de evidencia introduce sesgo; el archivo persistente no tiene un límite global de tamaño.
- MQTT anónimo y sin TLS y API local: solo laboratorio LAN de confianza; dashboard por túnel SSH. No exposición pública.
- La aceptación física utilizó variantes locales equivalentes. El [CI de cierre](https://github.com/guillen-eng/WildfireSense_Proyecto_IoT/actions/runs/48165693883) validó las plantillas exactas en un runner Linux desechable: 1.000 clientes, 2.000/2.000 lecturas, Cloud conectado y scheduler sin nuevas etiquetas. No equivale a repetir toda la campaña en dos equipos.
- Los permisos de redistribución de fuentes externas deben respetarse: [notas de procedencia](demos/edge1000-v4/docs/THIRD_PARTY.md). Las contribuciones y el uso de IA generativa deben confirmarse por los autores.

La memoria académica R6 y su anexo se entregan por separado. Esta es la entrega técnica depurada. La entrega académica requiere confirmación de los autores, contribuciones y condiciones de datos externos; no se presenta como certificación de campo.
