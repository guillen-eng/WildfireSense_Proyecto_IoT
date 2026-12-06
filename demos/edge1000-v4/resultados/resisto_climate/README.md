# C3 — Ejecución RESISTO (06/12/2026)

Se ejecutó lab/resisto_climate.py en el PC Linux del equipo mediante la imagen wildfiresense-cloud-final:v4, montando el script de la release, con 1 CPU, 3 GiB de memoria y sin red. MD5 observado del CSV original: 75a9b666692241e847dd084deb5bf22d (coincide con la referencia). El operador comunicó la salida de terminal reproducida en quality.json y climate_summary.csv de esta carpeta. No se ha recibido todavía climate_fit.json ni se ha ejecutado de nuevo el análisis por parte del auditor.

Protocolo previo: docs/DATOS_C3_RESISTO.md, commit 231c4620a1955c672ec602f7f96a55f33fa50333. Fuente: https://doi.org/10.5281/zenodo.14169469.

## Calidad y cobertura
497749 filas originales; 12905 filas adicionales con claves repetidas, 6120 claves duplicadas descartadas completas; 68 fechas/IDs inválidos; 260088 pares inválidos según los filtros del script; 192885 fuera de verano; 2 excluidos por estado de alerta; 25681 pares válidos de verano. Las categorías cuentan filas o claves en distintas fases: no sumar como si fueran categorías homogéneas. 24443 sensor-horas y 1607 sitio-horas agregadas. Solo un sitio superó los criterios predefinidos de cobertura, con 1115 sitio-horas de desarrollo y 82 de referencia. El corte 70/30 se realiza por fechas globales, no por filas; el desequilibrio y la falta de cobertura de otros sitios limitan la generalización. Fecha exacta del corte y sitios excluidos pendientes de inspección de climate_fit.json.

## Resultado
| Magnitud | V4 | Ajuste RESISTO |
|---|---:|---:|
| Intercepto T (°C) | 18 | 22.95763 |
| Amplitud T (°C) | 8 | 8.32838 |
| Intercepto HR (%) | 70 | 57.47338 |
| Amplitud HR (pp) | 25 | 23.62795 |
| RMSE T (°C) | 10.20574 | 5.88828 |
| RMSE HR (pp) | 23.81147 | 14.17866 |
| Wasserstein T (°C) | 9.13157 | 4.62404 |
| Wasserstein HR (pp) | 19.57617 | 7.08190 |

RMSE evalúa ciclo medio; Wasserstein evalúa la distribución marginal con remuestreo de residuos en el ajuste. Los interceptos no son necesariamente las medias observadas (muestreo horario irregular). Comparación retrospectiva sobre las mismas 82 sitio-horas de referencia. No se ha demostrado una serie a 10 s, calibración instrumental, independencia espacial, correlación PM–meteorología ni validación de incendios reales. El siguiente paso requiere coeficientes sin/cos y residuos conjuntos completos, cobertura por sitio y fechas del JSON antes de integrar una variante experimental. Mantener RF y generador operativo congelados. No subir CSV crudo ni modificar el entorno de Sixport.
