# WildfireSense

**Detección temprana de anomalías compatibles con incendios mediante IoT e inteligencia distribuida Edge–Cloud**

Proyecto académico de la asignatura IoT y V2X · Universidad de Málaga · Curso 2026/2027.

Equipo: Joan, Lola, Abel y Yousuf.

## 1. Objetivo y alcance

WildfireSense permite estudiar la viabilidad de una arquitectura IoT distribuida para monitorizar variables ambientales y emitir avisos tempranos de riesgo. El objetivo principal es evaluar la asignación del procesamiento entre Edge y Cloud bajo restricciones de comunicación y recursos computacionales, manteniendo la decisión crítica cerca de los sensores.

La implementación V4 se ha evaluado con datos sintéticos, fondos ambientales derivados de mediciones y una topología de dos ordenadores físicos. El sistema es un prototipo de laboratorio, no un dispositivo certificado ni un sistema de protección forestal validado en campo.

## 2. Arquitectura

```mermaid
flowchart LR
  subgraph PC1["PC1 · Windows"]
    S["Simulador de sensores"] --> B["Broker MQTT"]
    B --> E["Edge AI · Random Forest"]
    E --> J["SQLite · cola persistente"]
    E --> B
  end
  subgraph PC2["PC2 · Linux"]
    C["Receptor Cloud"] --> D["SQLite · histórico"]
    D --> V["Dashboard"]
    D -. "Snapshot" .-> T["Entrenamiento aislado"]
  end
  B <-->|"MQTT LAN · ACK de aplicación"| C
  T -. "Transferencia verificada y manual" .-> E
```

- Telemetría: PM2,5, PM10, temperatura y humedad relativa.
- Edge: clasificación, filtros causales, persistencia, corroboración espacial y estado de salud de nodos. SOS independiente.
- Cloud: almacenamiento de alertas, evidencias seleccionadas y agregados, visualización espacial y temporal.
- Adaptación: la disponibilidad del enlace condiciona la ubicación de las agregaciones globales; la inferencia de incendios permanece en Edge.
- Entrenamiento: ejecución aislada sobre una copia de SQLite, validación de candidatos, transferencia controlada y rollback. No existe promoción automática en el despliegue definitivo.

| Componente | Cuota CPU (núcleos lógicos) | RAM |
|---|---:|---:|
| Broker MQTT | 0,5 | 64 MiB |
| Edge | 0,5 | 512 MiB |
| Cloud | 0,5 | 128 MiB |
| Entrenamiento aislado | 1 | 3 GiB |

Las cuotas del sistema operativo no equivalen a procesadores físicos dedicados. El simulador y el host quedan fuera de estos presupuestos. Broker, Cloud y trainer no tienen swap adicional; Edge conserva la política de swap de los ensayos.

## 3. Resultados principales

| Estudio | Resultado observado |
|---|---|
| P9: funcionamiento nominal, 1 h | 360 000/360 000 lecturas aceptadas; 1000 clientes; 100 mensajes/s |
| P10: incendio nominal | 47 981/47 981 lecturas aceptadas; nueve sospechas corroboradas; backlog final cero |
| Reducción de bytes MQTT PUBLISH | 88,09 % (normal nominal) y 87,79 % (incendio nominal) |
| P2: capacidad sostenida | 1999,58 mensajes/s durante 300 s, CPU próxima a la cuota; degradación a 3000 mensajes/s |
| P4: RF frente a reglas, mismos umbrales V4 | 60/60 incendios detectados en ambos; 0/120 frente a 34/120 episodios negativos con sospechas |
| P8: multifoco | 12/12 focos detectados offline en nueve ensayos; dos incidentes separados en la demostración dual online |
| Aceptación final | Integración de dos ordenadores, persistencia de nueve tablas SQLite y entrenamiento aislado verificados mediante recibos |

Los resultados corresponden a revisiones y condiciones de ensayo identificadas en el índice experimental. PDR se refiere a recepción de aplicación condicionada a la publicación cuando existe omisión intencionada. La reducción PUBLISH no representa todos los bytes del enlace. No se generaliza la capacidad máxima ni el rendimiento de detección fuera de los escenarios ensayados.

## 4. Instalación, reproducción y documentación

La implementación vigente está en [demos/edge1000-v4](demos/edge1000-v4/). Los componentes situados fuera de ese directorio corresponden a prototipos históricos. Para obtener la rama vigente de forma explícita:

```bash
git clone --branch release/wildfiresense-v4-final --single-branch https://github.com/guillen-eng/WildfireSense_Proyecto_IoT.git
cd WildfireSense_Proyecto_IoT/demos/edge1000-v4
```

| Recurso | Contenido |
|---|---|
| [Guía de la implementación](demos/edge1000-v4/README.md) | Componentes, instalación y prueba de integración |
| [Despliegue definitivo](demos/edge1000-v4/docs/DESPLIEGUE_FINAL.md) | Configuración de dos ordenadores, restricciones y persistencia |
| [Reproducción](demos/edge1000-v4/docs/REPRODUCIR.md) | Pruebas y estudios offline independientes |
| [Índice técnico](demos/edge1000-v4/docs/INDEX.md) | Contratos, decisiones, protocolos y resultados |
| [Aceptación final](demos/edge1000-v4/docs/FINAL_ACCEPTANCE_20261207.md) | Recibos de aceptación y alcance |
| [Evidencias](demos/edge1000-v4/evidencia/LEEME.md) | Registros, procedencia, manifiesto y scripts |
| [Resultados](demos/edge1000-v4/resultados/) | Tablas y métricas publicadas |
| [Revisión documental](demos/edge1000-v4/docs/REVISION_DOCUMENTAL.md) | Integridad y alcance de la edición de entrega |

La instalación de referencia requiere Docker con Compose, conexión LAN de confianza entre ambos equipos y SSH para el acceso al dashboard. El modelo exportado permite inferencia sin scikit-learn en el Edge.

## 5. Limitaciones

La validación se basa en escenarios sintéticos y no constituye una evaluación sobre incendios reales. El cambio de distribución de las partículas ambientales y los fallos correlacionados de sensores producen falsas alarmas; la corroboración espacial depende de la geometría y cobertura. Los ensayos de pérdida y NetEm no reproducen un canal radio real. No se ha medido el consumo energético físico. El MQTT de laboratorio no utiliza TLS ni autenticación de clientes y no debe exponerse a Internet. La política de almacenamiento a largo plazo y la automatización segura de actualizaciones quedan fuera del alcance validado.

## 6. Versionado y trazabilidad académica

La etiqueta [wildfiresense-v4-final](https://github.com/guillen-eng/WildfireSense_Proyecto_IoT/tree/wildfiresense-v4-final) identifica la revisión técnica aceptada. Las revisiones documentales posteriores no modifican el modelo ni los resultados archivados. Las etapas anteriores se conservan para facilitar la comparación y la reproducción.

La memoria académica y su anexo recogen la metodología, referencias y contribuciones. Durante el desarrollo se utilizaron herramientas de IA generativa como apoyo al trabajo técnico y documental; la declaración académica y la atribución de contribuciones deben ajustarse a las normas de la asignatura y a la participación efectiva de cada integrante.
