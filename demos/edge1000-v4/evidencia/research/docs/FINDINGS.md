# Resultados preliminares (fase 1)

- Madrid: 169.402 parejas de PM2.5/PM10 válidas; Pearson 0,835 y Spearman 0,879. Medianas marginales 8 y 16 µg/m³; mediana del cociente 0,5. Son referencias urbanas horarias, no calibración forestal a 10 s. 1.309 parejas presentan PM2.5 > PM10 y se conservan como bandera de calidad.
- Excel: 6.200 filas, 736 parejas con PM2.5 > PM10 y un valor negativo en cada variable PM. Status y origen sin confirmar.
- Smoke: 62.630 filas, cinco bloques candidatos. Bloques 1/2 (24.994 filas cada uno) y 4/5 (5.744 cada uno) coinciden exactamente por posición en PM2.5, PM1.0, humedad y etiqueta de alarma; la temperatura no coincide plenamente. No se conoce la causa. No son réplicas independientes verificadas; no deben separarse entre entrenamiento y prueba. Falta PM10.
- CN: 48 rejillas; 111.456 celdas-tiempo en muestra sistemática de paso 8. Unidades sin atributos explícitos; valores nativos exploratorios. Enero, dos días, no representativo del verano mediterráneo. Sin inferencia estadística IID.
- Air4Thai: HR calculada desde temperatura y punto de rocío; no medida directa independiente.
- China ciudades: estadísticas diarias por ciudad y sensibilidad excluyendo ceros simultáneos, sin asumir que sean errores.

## Próximo paso
Descargar y verificar RESISTO y Brindisi, completar fuentes rurales y de combustión, reservar bloques independientes, ajustar parámetros con incertidumbre, comprobar distribuciones y dependencias a resoluciones compatibles. No usar `parameter_provenance.csv` como configuración operativa hasta aprobar las estimaciones.

## Referencias metodológicas
- Morris, White y Crowther (2019). Using simulation studies to evaluate statistical methods. https://doi.org/10.1002/sim.8086
- Ayuntamiento de Madrid. Datos horarios de calidad del aire. https://datos.madrid.es/dataset/201200-0-calidad-aire-horario/information
- Berrisford, Barbosa y Menezes (2025). A data-driven supervised machine learning approach to estimating global ambient air pollution concentrations with associated prediction intervals. https://doi.org/10.1098/rsos.241288
- Smoke Detection Dataset (fuente de distribución). https://www.kaggle.com/datasets/deepcontractor/smoke-detection-dataset
- Barkjohn et al. (2021). Development and application of a United States-wide correction for PM2.5 data collected with the PurpleAir sensor. https://doi.org/10.5194/amt-14-4617-2021
