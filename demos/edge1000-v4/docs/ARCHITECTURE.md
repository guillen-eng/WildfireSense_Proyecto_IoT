# Arquitectura y decisiones de diseño

## Seis roles lógicos y dos ordenadores físicos

```mermaid
flowchart TB
 subgraph W["PC1 · Windows / Docker Desktop"]
 S["1 · Simulador: 1000 nodos"] --> B["2 · Mosquitto"]
 B <-->|"MQTT: lecturas / datos seleccionados"| E["3 · Edge gateway"]
 E <-->|"Características / decisión"| I["4 · RF local"]
 E <--> J["Journal SQLite + modelo RO"]
 end
 subgraph L["PC2 · Linux / Docker + host"]
 C["5 · Receptor Cloud + API"] <--> D["SQLite: histórico y archivo"]
 D -->|"Snapshot consistente"| T["6 · Scheduler host + trainer aislado"]
 T -->|"JSON estado RO"| C
 end
 B <-->|"LAN: PUBLISH, ACK, ping/pong"| C
 T -.->|"Transferencia aprobada manual; ensayada en copias"| I
```

| Interfaz | Campaña original P1–P10 | Instalación separada del 8 dic. |
|---|---|---|
| Broker PC1, puerto host | TCP 1883 | TCP 18883 → contenedor 1883 |
| Cloud PC2 HTTP | loopback 8090 | loopback 8091 → contenedor 8080 |
| Navegador PC1 | túnel SSH | túnel SSH local 18092 |
| Estado | volumen original | volumen separado REPRO |

Los puertos no son requisitos universales; la guía permite configurar el enlace. El navegador no es parte de la cadena de detección. PC2 es emulador Cloud local, no proveedor público.

## Decisión y offloading

```mermaid
flowchart TD
 A["Lectura válida"] --> F["Características causales + RF"]
 F --> P["Reglas: score, partículas, persistencia, salud, vecindad"]
 P --> L["Preaviso / sospecha / salud"]
 S["SOS independiente"] --> L
 A --> Z["64 zonas: todas las lecturas aceptadas"]
 A --> G["Muestra PM2.5: una de cada diez"]
 G --> Q{"Pong reciente y RTT <= 250 ms?"}
 Q -->|Sí| C["Cloud calcula media/máximo"]
 Q -->|No| E["Edge calcula media/máximo"]
 Z --> M["Publicar resumen por MQTT"]
 C --> H["Cloud almacena"]
 E --> M
 M --> H
 L --> J["Journal y alerta local"]
 J --> B["MQTT: entrega cuando disponible"]
 B --> H
```

Periodo nominal 10 s simulados; 100 lecturas/s para 1.000 nodos activos. Rejilla 32×32, pitch 126 m hipotético. Ventanas global y zonal cada 5 s reales; global también al llegar a 512 muestras. Ping 2 s, pong máximo 6 s. Ocho características, seis clases, RF 19 árboles/profundidad máxima 8, 118.586 filas de entrenamiento; evaluación sintética 525.939 filas. Gates nominales: score ≥0,65; PM2.5 ≥18; fracción fina ≥0,36; persistencia 30 s; TTL vecino 180 s; ocho vecinos. El RF no es una probabilidad calibrada de incendio. B2 y reordenación experimental no son políticas activas. La confirmación de incendio real requiere observación independiente.

## Cloud AI y límites

```mermaid
flowchart TD
 A["Evidencia seleccionada + etiqueta revisada"] --> B["Snapshot consistente"]
 B --> C{"10 nuevas/modificadas, 2 clases efectivas, cooldown 6 h?"}
 C -->|No| D["Registrar motivo; repetir comprobación"]
 C -->|Sí| T["Trainer aislado: 1 CPU / 3 GiB / sin red"]
 T --> G{"Puertas sintéticas y escenarios"}
 G -->|Rechazo| R["Conservar resultado; no desplegar"]
 G -->|Aceptación| V["Candidato: revisión adicional y autorización"]
 V -.-> M["Transferencia controlada; no promoción automática"]
```

Timer: 15 min desde final de la invocación, no 15 min de reentrenamiento obligatorio. La prueba C7 usa tres etiquetas offline de una clase; la política habitual no se reduce. El scheduler controla espacio libre, bloqueo, reintentos y fingerprint; la recepción se mantiene separada. El archivo de entrenamiento no tiene cap global. La interfaz muestra el último estado, no comprueba por sí sola el timer.

## Mapa del código

| Pregunta | Implementación |
|---|---|
| Qué generan y cuándo | [lab](../lab/), [data/scenarios](../data/scenarios/) |
| Qué publica y cuándo | [edge/main.py](../edge/main.py), [edge/transport.py](../edge/transport.py) |
| Cómo decide | [edge/logic.py](../edge/logic.py), [models](../models/) |
| Cómo selecciona evidencias y zonas | [edge/evidence.py](../edge/evidence.py), [edge/zones.py](../edge/zones.py) |
| Qué guarda y muestra | [cloud/app.py](../cloud/app.py), [cloud/readings.py](../cloud/readings.py), [cloud/dashboard.html](../cloud/dashboard.html) |
| Cómo aprende | [cloud/labels.py](../cloud/labels.py), [ops/scheduler](../ops/scheduler/), [lab](../lab/) |

Ver [contrato detallado](CLOUD_CONTRATO_EDGE.md) y [resultados y defensa](DEFENSA_Y_RESULTADOS.md).
