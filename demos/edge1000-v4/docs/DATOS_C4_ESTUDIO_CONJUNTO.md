# C4 — Sensibilidad factorial PM y meteorología (06/12/2026)

> **Registro histórico de ingeniería.** Los estados y las verificaciones previstas corresponden a la revisión documentada. La configuración vigente y su aceptación se recogen en [despliegue definitivo](DESPLIEGUE_FINAL.md) y [aceptación final](FINAL_ACCEPTANCE_20261207.md).

Estudio offline ejecutado en el entorno de análisis, no sobre MQTT ni los portátiles. Modelo V4 congelado rf-a288fc78989a; sin cambios de gates, generador operativo fleet.py, fire_model ni Cloud. Se extiende sólo lab/episodes.py con argumento opcional climate. Los blobs de Engine, Forest, filtros, generador y evaluador se comprobaron contra la release. Se comprobaron 36 streams completos (semillas 101, 201, 1401, seis escenas, con y sin PM empírico): comportamiento previo idéntico. Dos nuevos tests pasan incluso sin dependencias de entrenamiento (python -S). 9 tests de test_edge.py y 7 de test_threshold_policy.py pasan; no es la suite completa de la release.

## Diseño
30 semillas nuevas 1501–1530, seis escenas por semilla y cuatro variantes emparejadas = 720 ejecuciones, cinco nodos por episodio, 10 s. A: V4; B: PM empírico de verano Madrid 2025; C: meteorología RESISTO; D: ambos. No se modifican los eventos ni su verdad sintética. Se muestrea una pareja PM (misma estación-hora) y una pareja de residuos T/RH por semilla, con RNG independientes seed+81000 y seed+82000, y se reutilizan en las seis escenas para control experimental. El residuo meteorológico se mantiene constante durante cada episodio y sustituye los sesgos originales; no se presenta como ruido a 10 s. Se conservan fase, ruido instrumental, dinámica de incendio, geometría y etiquetas V4. Se recorta RH a 0–100. No se modela dependencia PM–meteorología entre fuentes, ni autocorrelación temporal medida.

Coeficientes RESISTO de climate_fit.json (corte 22/07/2024, 51/23 fechas globales; 1115/82 sitio-horas del único sitio elegible):
T = 22.95762851 − 6.75442642 sin(2πh/24) − 4.87233754 cos(2πh/24) + residuo.
RH = 57.47338152 + 19.70179966 sin(2πh/24) + 13.04298020 cos(2πh/24) + residuo.
1115 parejas de residuos de desarrollo, Pearson -0.81968. La otra ubicación tenía 0 horas de desarrollo y 410 de referencia, excluida. No es una calibración forestal completa. Madrid y RESISTO proceden de distintos entornos y resoluciones. Los datos no están emparejados artificialmente por fecha.

## Resultado
| Variante | Detección posterior /60 | Detección posterior sin alarma prematura /60 | Negativos con sospecha /120 | Incendios con alarma prematura /60 | Mediana de demora sin alarma prematura (s) |
|---|---:|---:|---:|---:|---:|
| A | 60 | 60 | 0 | 0 | 291.015 |
| B | 47 | 38 | 45 | 22 | 394.545 |
| C | 60 | 60 | 0 | 0 | 291.015 |
| D | 46 | 37 | 46 | 23 | 408.75 |

Las sospechas anteriores a t0 no cuentan como detección válida. La demora es condicional a los episodios detectados, no un promedio con los no detectados; no interpretar menor mediana post-onset de B/D como mejora. La degradación está asociada sobre todo al cambio de PM. 30 fondos, no 720 ambientes independientes; misma familia sintética, no inferencia de rendimiento real. Es un conjunto exploratorio, no test ciego para futuras decisiones. No autoriza despliegue.

## Reproducción
Entorno aislado: Python 3.13.5, numpy 2.3.5, pandas 2.2.3, scipy 1.17.0. No instalar en host ni alterar otros servicios independientes del host. Desde demos/edge1000-v4:
```bash
python -m lab.joint_background_study /ruta/Dataset.zip /ruta/climate_fit.json --out resultados/joint_background
python -m unittest discover -s tests -p test_joint_background.py -v
```
El script comprueba SHA256 de las fuentes. El JSON meteorológico original lo conserva el operador (no se sube aquí). Resumen reproducido en joint_summary.json; CSV original de 720 ejecuciones entregado al operador en paquete de resultados. SHA256 CSV b89965be1a57fc104fbea5878a9a9984bee3858c770c8dcc9548e205963fbfa7. Dos ejecuciones dieron CSV idéntico byte a byte (64.7 y 59.774 s en entorno de análisis; no tiempos de inferencia del Edge). El segundo script desplaza las importaciones pesadas al interior de las funciones para no romper CI runtime. No se suben fuentes crudas.
