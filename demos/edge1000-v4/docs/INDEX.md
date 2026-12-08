# Índice de documentación técnica

## Referencia vigente

| Documento | Descripción |
|---|---|
| [Instalación vigente con planificador](CLOUD_AI_SCHEDULER.md) | Despliegue dedicado, systemd, archivo de evidencias y dashboard |
| [Aceptación Cloud AI](CLOUD_AI_ACCEPTANCE_20261208.md) | Registro del 8 de diciembre: migración, entrenamiento C7 y concurrencia |
| [Despliegue técnico previo](DESPLIEGUE_FINAL.md) | Topología y restricciones de referencia de las campañas anteriores |
| [Reproducción](REPRODUCIR.md) | Pruebas y evaluación reproducible |
| [Independent reproduction](INDEPENDENT_REPRODUCTION_20261208.md) | Resultados de la auditoría independiente y límites |
| [Aceptación final](FINAL_ACCEPTANCE_20261207.md) | Cierre físico en ambos ordenadores |
| [Contrato Edge–Cloud](CLOUD_CONTRATO_EDGE.md) | Contrato de comunicación |
| [Evidencias experimentales](../evidencia/LEEME.md) | Índices, procedencia, datos y manifiesto |
| [Resultados](../resultados/) | Métricas y tablas publicadas |
| [Revisión documental](REVISION_DOCUMENTAL.md) | Versionado e integridad de la edición de entrega |

## Estudios y protocolos

| Bloque | Referencias |
|---|---|
| C2–C4: fondo ambiental | [Partículas](DATOS_C2_FONDO_EMPIRICO.md), [Protocolo RESISTO](DATOS_C3_RESISTO.md), [resultados RESISTO](../resultados/resisto_climate/README.md), [estudio factorial](DATOS_C4_ESTUDIO_CONJUNTO.md) |
| C5–C6: evidencia y zonas | [Evidencia](CLOUD_C5_ACEPTACION_DOS_PC.md), [zonas](CLOUD_C6_ACEPTACION_DOS_PC.md) |
| C7: entrenamiento y distribución | [Entrenamiento](CLOUD_C7_REENTRENAMIENTO_20261206.md), [robustez](CLOUD_C7_ROBUSTEZ_20261206.md), [transferencia](CLOUD_C7_ACEPTACION_TRANSFERENCIA.md) |
| P1: profiling | [Aceptación](P1_ACEPTACION_PROFILING_20261206.md), [perfil de incendio](P2C_PERFIL_INCENDIO_20261206.md) |
| P2: capacidad | [Carga breve](P2_CAPACIDAD_NORMAL_20261206.md), [fallo sostenido](P2D_FALLO_SOSTENIDO_20261206.md), [capacidad sostenida](P2F_CAPACIDAD_SOSTENIDA.md) |
| P3: comunicación y recursos | [Pérdidas](P3A_ACEPTACION_PERDIDAS_20261207.md), [TTD](P3B_TTD_CONTROL_ESPACIAL.md), [capturas](P3D_CAPTURA_INTERNA_FIRE_V2_CIERRE.md), [cuotas](P3E_RECURSOS_RESTRINGIDOS_20261207.md), [NetEm](P3F_NETWORK_STATUS_20261207.md) |
| P4–P5: comparación y frecuencia | [Protocolo](P4_PAIRED_DETECTOR_PROTOCOL_20261207.md), [resultados](P4_P5_RESULTS_20261207.md) |
| P6–P7: geometría y corrupción | [Protocolo](P6_P7_SPATIAL_FAULT_PROTOCOL_20261207.md), [resultados](P6_P7_RESULTS_P8_PROTOCOL_20261207.md) |
| P8: multifoco | [Offline](P8_MULTI_FIRE_RESULTS_20261207.md), [online](P8_ONLINE_RESULTS_P9_PROTOCOL_20261207.md) |
| P9–P10: ensayos nominales | [Estabilidad](P9_ENDURANCE_RESULTS_20261207.md), [incendio nominal](P10_NOMINAL_FIRE_RESULTS_20261207.md) |

## Interpretación del historial

Los documentos fechados y los protocolos de fases anteriores se conservan como registros contemporáneos de las decisiones, resultados y limitaciones de cada etapa. Una tarea descrita como pendiente en un registro histórico no representa necesariamente una tarea pendiente en la versión final. Los despliegues históricos de un solo ordenador, las políticas alternativas y los candidatos experimentales no forman parte de la configuración operativa aceptada.

La aceptación final se realizó sobre la revisión `1e08f9e`; la etiqueta técnica `wildfiresense-v4-final` incorpora la documentación de cierre sin cambios de runtime. La consolidación del código Cloud AI se publicó posteriormente en `a071eb31e71f4e7d906903483aa6740571eac356`. El recibo de aceptación describe el estado local en el momento de la prueba; su referencia a cambios todavía no publicados es histórica. Para conocer el estado vigente se utilizan los documentos de la primera sección.
