# C2 — Piloto de fondo PM empírico (06/12/2026)

> **Registro histórico de ingeniería.** Los estados y las verificaciones previstas corresponden a la revisión documentada. La configuración vigente y su aceptación se recogen en [despliegue definitivo](DESPLIEGUE_FINAL.md) y [aceptación final](FINAL_ACCEPTANCE_20261207.md).

**Resultado experimental offline, NO calibración forestal ni nueva versión operativa.** Baseline `f2a253bc9d59edbba0276ab9a63e02f81f5dec59`. El RF `rf-a288fc78989a` (blob 346b4eff673b3c888efad4b3a98b9d0b8427801e), sus gates, MQTT, fleet y fire_model permanecen intactos. Se añade sólo un argumento opcional a lab/episodes.py. Se verificaron 18 episodios completos (semillas 101, 201 y 1401, seis clases): salida por defecto exactamente igual a la anterior.

## Objetivo y diseño (ADEMP)
A: comprobar sensibilidad al fondo ambiental y evaluar la representatividad marginal de los parámetros base. D: pares de PM2.5/PM10 horarios de Madrid (CSV del Dataset.zip, SHA256 en JSON); magnitudes 9/10, bandera V, valores finitos no negativos, exclusión de claves duplicadas, misma estación/día/hora. Para esta variante, además, junio–agosto, PM10 > 0 y PM2.5 <= PM10. Desarrollo 2025: 22623 parejas; referencia temporal 2026: 23173. Ambos años ya se habían explorado, no es holdout ciego ni espacialmente independiente.

E: distribución conjunta de los parámetros de fondo y rendimiento por episodio. M: comparar el fondo latente original de lab/episodes.py (PM2.5 uniforme 5–13, PM10=2*PM2.5) frente al remuestreo con reemplazo de parejas de 2025. Comparación de 10000 muestras de parámetros base, no de lecturas sintéticas a 10 s. En episodios se toma una pareja por semilla, común a los cinco nodos y seis escenas; se conservan variación sinusoidal, offsets, ruido, dinámica de eventos y etiquetas de V4. No se modela la autocorrelación horaria ni se interpola la observación como una medición a 10 s. Temperatura y humedad siguen siendo hipotéticas; la propagación también. P: cuantiles 5/50/95, Pearson, Wasserstein marginal (µg/m³); 15 semillas exploratorias 1401–1415, 6 escenas, dos variantes, 180 ejecuciones. Pares por semilla, no 180 realizaciones ambientales independientes. No usar estos datos como test final para seleccionar umbrales.

| Métrica de fondo base | Original | Empírico | Madrid 2026 |
|---|---:|---:|---:|
| PM2.5 P05/P50/P95 | 5.38/8.97/12.59 | 3/13/31 | 2/10/26 |
| PM10 P05/P50/P95 | 10.77/17.94/25.19 | 8/25/62 | 8/23/61 |
| Pearson PM2.5–PM10 | 1 | .803 | .824 |
| Wasserstein PM2.5 vs referencia | 3.904 | 2.600 | — |
| Wasserstein PM10 vs referencia | 10.147 | 1.450 | — |

| Rendimiento RF | Original | Empírico |
|---|---:|---:|
| Incendios con alarma posterior al onset | 30/30 | 28/30 |
| Incendios con alarma posterior y ninguna prematura | 30/30 | 22/30 |
| Negativos con alguna sospecha | 0/60 | 14/60 |
| Incendios con sospecha prematura | 0/30 | 8/30 |
| Mediana de demora condicional a alarma posterior (s) | 387.24 | 249.76 |

El menor tiempo condicional NO demuestra mejora: existen alarmas antes del onset y dos no detecciones posteriores. Se conservó una pareja extrema 242/267 (semilla 1415); no se ha verificado su causa ni representa necesariamente aire sin incendio. Se necesita sensibilidad por estratos y calidad, más semillas y fondos rurales independientes. Las 14 falsas sospechas en episodios negativos se concentran en determinados fondos; no equivalen a una tasa poblacional ni a 14 incendios reales. El experimento complementa el estudio adversarial de PM compartida. No desplegar ni reentrenar automáticamente.

## Reproducción
Desde demos/edge1000-v4, entorno Python aislado de investigación con pandas y scipy, usar:
```bash
python -m lab.background_study /ruta/Dataset.zip --out resultados/background_pilot
```
No subir Dataset.zip ni instalar dependencias en runtime Edge. Se adjuntan background_runs.csv y background_summary.json originales del piloto. Prueba ejecutada en entorno de análisis, no sobre los dos ordenadores ni con MQTT. Hashes Git de archivos probados: episodes de849d4879716244eb7c92c6e05916532766c87b; background_study aa2962f1908435e70c18af253dffa89b0160ae19. Antes de entrega, repetir con entorno fijado, registrar versiones y tests completos.

## Siguiente trabajo
1. Obtener y comprobar RESISTO, ajustar T/RH por sitio y día, comprobar residuales conjuntos y limitaciones horarias.
2. Contrastar perfiles de humo con EPA; separar hipótesis espaciales e instrumentales de parámetros empíricos.
3. Ampliar escenarios y semillas; evaluar sensibilidad por fondo y geometría. Mantener test nuevo reservado para selección/validación final.
4. Curva de aprendizaje y comparación RF/reglas con gates comunes, sin cambiar el RF activo hasta superar una puerta de aceptación.

Fuentes: Ayuntamiento de Madrid, datos horarios de calidad del aire (https://datos.madrid.es/dataset/201200-0-calidad-aire-horario/information); Morris et al. (2019), ADEMP, https://doi.org/10.1002/sim.8086.
