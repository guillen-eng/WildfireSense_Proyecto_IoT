# Guía de resultados y defensa

Cada afirmación debe vincularse a una prueba, sus unidades y su limitación. No utilizar números históricos para describir una configuración diferente.

| Estudio | Pregunta / conclusión verificable | Límite |
|---|---|---|
| P1 | Descomposición de tiempos de procesamiento, entrega y etapas | No sumar medias de etapas incompletas ni confundir TTD |
| P2 | 1.999,58 msg/s sostenidos 300 s, PDR 100%, entrega p95 272,78 ms; x30 PDR 41,35% | No equivale a cumplir objetivo de 100 ms ni a localizar causa de saturación |
| P3 | Omisiones independientes y espaciales; 13 ventanas globales en referencia (0 Edge/13 Cloud); 128 kbit/s (6/7), 32 (10/3), 150 ms por sentido (13/0) | Inyección de aplicación y NetEm, no propagación radio |
| P4 | RF/reglas, mismas puertas: 60/60 cada uno, FP 0/120 vs 34/120, TTD medio 595,67 vs 581,11 s | RF no más rápido; comparación sintética con reglas fijas |
| P5 | Periodos 10/30/60/120 s: detecciones limpias 60/60/58/60; FP 0/5/3/3 de 120 | Sensibilidad a periodo, no velocidad de reproducción |
| P6 | Geometría y cobertura modifican corroboración y detección | No optimización de densidad forestal |
| P7 | Fallos de sensor y corrupción afectan estado de salud/detección | Sin modelo instrumental calibrado |
| P8 | 12/12 focos offline; dual online genera dos incidentes | No generalizar a incendios arbitrarios |
| P9 | 360.000/360.000, 1 h a 100 msg/s; 88,09% reducción PUBLISH; p95 entrega 18,50 ms | Estabilidad observada, no duración ilimitada ni ahorro energético |
| P10 | 47.981/47.981 publicadas; 9 sospechas y SOS; 87,79% reducción PUBLISH | 19 posiciones temporales no generadas por destrucción virtual |

Fuentes: [índice experimental](../evidencia/INDICE_EXPERIMENTOS.csv), [trazabilidad](../evidencia/LEEME.md), [índice documental](INDEX.md). P1–P10 son registros congelados, no resultados del scheduler.

## Validez científica

| Fondo C4, RF sin modificar | Detección limpia de 60 | Negativos con sospecha de 120 |
|---|---:|---:|
| Original | 60 | 0 |
| PM empírico | 38 | 45 |
| Clima | 60 | 0 |
| Conjunto | 37 | 46 |

Ver [C4](DATOS_C4_ESTUDIO_CONJUNTO.md). Los datos reales externos informan modelos de fondo; no forman un dataset forestal conjunto validado. No ocultar la degradación. Las semillas separadas de entrenamiento y test no prueban una evaluación ciega de los gates. El RF tiene 19 árboles, profundidad 8, seis clases y ocho características; evaluación por lectura accuracy 79,4575%, macro-F1 77,0705%. La sensibilidad por episodio es otra métrica.

## Cloud AI: separar candidatos y pruebas

| Modelo | Estado y evidencia |
|---|---|
| rf-a288fc78989a | Baseline operativo inalterado |
| rf-4928704aa2cc | Candidato anterior; pruebas OOD adicionales y degradación bajo humedad; no autorizado |
| rf-fea9148293b0 | C7 posterior, 3.234 filas, 3 etiquetas fast_fire; 9/9 escenarios, no promovido, OOD adicional pendiente |

Gate C7 (36 episodios, 104.915 observaciones): accuracy 81,3573→81,8710%; macro-F1 76,0281→77,5369%; detección 12/12 y FP 0/24 ambos; TTD medio 629,99→638,32 s, +8,33 dentro de tolerancia 10 s. No demuestra superioridad general. El despliegue actual mantiene una etiqueta efectiva/99 filas exportables, por debajo de política 10/2. Ver [aceptación](CLOUD_AI_ACCEPTANCE_20261208.md).

## Preparación individual propuesta (no atribución de autoría)

| Estudio | Responsable sugerido de preparar la explicación |
|---|---|
| Topología, MQTT, Edge, offloading, P1/P2/P3/P9/P10 | Joan |
| RF, características, puertas, P4/P5, sensibilidad y reproducibilidad | Abel |
| Fuentes ambientales, generación, geometría, P6/P7 y límites | Lola |
| Cloud, SQLite, agrupación P8, scheduler, C7 y transferencias | Yousuf |

Todos deben comprender la arquitectura completa. La distribución es una sugerencia de estudio, no una declaración de contribuciones efectivas.

**Demostración:** mostrar servicios y hashes sin reiniciar; normal corto; fast_fire a tasa nominal si el tiempo lo permite (480 s simulados/reales a velocidad 1); explicar incidencia y etiquetas sin modificarlas; mostrar estado del timer y recibo C7 ya registrado; explicar los ensayos de pérdida mediante resultados archivados. No forzar un candidato ni provocar una desconexión del acceso SSH durante la presentación.

## Comprobación de instalación limpia adicional

[CI de cierre](https://github.com/guillen-eng/WildfireSense_Proyecto_IoT/actions/runs/48165693883) concluyó ambos trabajos con éxito. La prueba de un runner Linux aceptó 2.000/2.000 lecturas normales de 1.000 clientes, almacenó agregados y comprobó el estado skipped_no_new de una invocación del scheduler. No mide la latencia Windows–Linux ni sustituye la campaña de incendios. Ver [recibo](CI_ACCEPTANCE_20261208.md).
