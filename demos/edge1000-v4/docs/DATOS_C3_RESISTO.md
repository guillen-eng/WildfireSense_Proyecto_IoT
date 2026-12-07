# C3 — Protocolo de fondo meteorológico RESISTO

> **Registro histórico de ingeniería.** Los estados y las verificaciones previstas corresponden a la revisión documentada. La configuración vigente y su aceptación se recogen en [despliegue definitivo](DESPLIEGUE_FINAL.md) y [aceptación final](FINAL_ACCEPTANCE_20261207.md).

Estado 06/12/2026: **script preparado y probado con fixture sintético; ajuste real pendiente**. El CSV íntegro no está en Dataset.zip y la descarga en el entorno de análisis falló. No se han calculado coeficientes RESISTO definitivos ni se cambia el modelo operativo.

Fuente primaria: IREC / RESISTO, Real-Time Dataset of Fire Sensor Measurements Collected During the Resisto Project, DOI https://doi.org/10.5281/zenodo.14169469, versión 1.0.0, 15/11/2024. CSV 74.8 MB, MD5 publicado 75a9b666692241e847dd084deb5bf22d. Incluye temperatura/humedad, localización y estado de alerta del sensor; no PM ni etiqueta independiente de ignición.

## Contraste preliminar con extractos existentes
ZIP anterior WildfireSense_EDGE_FINAL, scenario/data/resisto_sample.csv y zenodo_holdout_mayo/octubre.csv (360 filas por extracto, cinco sensores por extracto). Valores calculados directamente de dichos CSV, sin imputar humedad.
 
| Extracto | T min/mediana/max (°C) | HR mediana (%) | Parejas T/RH |
|---|---|---:|---:|
| Mayo, 8/05/2024 | 27.2/33.25/43.7 | 27 | 12 |
| Octubre, 31/10/2024 | 15/21/28 | 93.75 | 12 |
| Noviembre, 9/11/2024 | 15/23/30 | 75 | 16 |
 
No son muestras representativas del ciclo completo ni de verano; no ajustar a ellas. Los extractos de mayo/octubre se seleccionaron por cobertura en el prototipo anterior, no constituyen test ciego de V4. El fondo determinista original T 10–26 °C, HR 45–95%, no abarca todos los ambientes observados. No confundir con rango completo de las lecturas simuladas (añaden sesgo, ruido y eventos).

## Modelo propuesto y criterios fijados antes de ejecutar
1. Verificar MD5, interpretar hora local según offset de origen, eliminar claves duplicadas completas por sitio/sensor/instante UTC, fechas anteriores a 2020 o sin zona horaria, T fuera [-30,60] °C y HR fuera [0,100]%. Límites de control de calidad amplios, hipótesis explícitas. Seleccionar pares simultáneos de T/RH con estado de alerta 0 (no equivale a ausencia de incendio verificada) y junio–agosto.
2. Promediar pares por sensor-hora; mediana por variable de los promedios de sensores dentro de cada sitio-hora para limitar el peso de dispositivos que reportan más frecuentemente. La pareja agregada representa un sitio-hora, no un sensor físico; no infiere ruido a 10 s.
3. Separar fechas completas cronológicamente 70/30 (desarrollo/referencia), sin dividir el mismo día entre bloques. Exigir al menos 20 fechas globales; por sitio >=10 fechas desarrollo, >=5 referencia y >=18 horas del reloj distintas en cada bloque; excluir sitios sin cobertura, no inventar valores. División retrospectiva temporal, no holdout ciego ni espacial.
4. Ajuste por mínimos cuadrados, por sitio y variable: y(h)=b0+b1 sin(2πh/24)+b2 cos(2πh/24). Amplitud sqrt(b1²+b2²); fase libre. Conservar parejas de residuos de desarrollo para remuestreo conjunto. Recortar HR a 0–100. Semilla 6812. Remuestreo independiente de residuos para este primer contraste marginal, no serie temporal validada.
5. Contrastar RMSE del ciclo medio a horas de referencia, cuantiles 5/50/95, Pearson y Wasserstein por variable para distribución original y empírica. RMSE mide predicción del fondo medio, Wasserstein similitud marginal. No elegir modelo por referencia si se pretende conservarla como test.
6. Si cobertura insuficiente o errores altos, declarar limitación y reconsiderar método con datos adicionales. Sólo integrar variante meteorológica en episodes tras revisar resultados. Evaluar luego diseño factorial PM original/empírico x meteorología original/empírica; no unir las fuentes Madrid/RESISTO por timestamp ni afirmar correlación conjunta PM–T/RH real. Mantener RF congelado.

## Ejecución
En Linux usar el contenedor training ya construido, montar el script, datos y carpeta de resultados. No instalar paquetes en host ni alterar otros servicios independientes del host ni contenedores operativos. El script necesita NumPy y SciPy (ya incluidos en training). Ejecutar lab/resisto_climate.py CSV --out DIRECTORIO. Salidas: quality.json, climate_fit.json, climate_summary.csv. No subir CSV crudo. Revisar resultados antes de publicar coeficientes.

Prueba local ejecutada: fixture de 30 días x 24 horas con T=25+6sin y HR=55−15sin, duplicado equivalente con distinta representación temporal y humedad -1. 722 filas, 719 pares válidos, 1 clave duplicada excluida, 1 fila inválida, corte 22/06/2024, RMSE de ajuste <1e-10 en ambas variables. Rechazo de cobertura insuficiente comprobado. No prueba sobre CSV íntegro. Hash Git del script probado: f4b83d775a5b69c972eb859e6146da2e340592f5.
