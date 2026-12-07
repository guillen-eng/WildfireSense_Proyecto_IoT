# E1 — Entrenamiento experimental mixto, curva de aprendizaje y rechazo del candidato

> **Registro histórico de ingeniería.** Los estados y las verificaciones previstas corresponden a la revisión documentada. La configuración vigente y su aceptación se recogen en [despliegue definitivo](DESPLIEGUE_FINAL.md) y [aceptación final](FINAL_ACCEPTANCE_20261207.md).

Ejecutado 06/12/2026 en entorno de análisis, no sobre PC1 ni PC2. Complementa C4. Modelo operativo permanece rf-a288fc78989a, blob 346b4eff673b3c888efad4b3a98b9d0b8427801e. No se modifica la política Edge, no se promueve ni distribuye candidato.

## Diseño reproducible
Entrenamiento con semillas 1701–1724; por semilla y variante se generan seis escenas, cinco nodos a 10 s; se usan Filters originales y etiquetas sintéticas. Mixto: escenas A (originales) y D (PM Madrid verano 2025 y T/RH RESISTO), hasta 550 vectores por clase/semilla/variante; control: sólo A hasta 1100. Los tamaños finales no son idénticos porque las clases escasas agotan sus observaciones; el contraste incluye cambios de distribución y cantidad, no demuestra efecto puro de los fondos. Se conservan 19 árboles, max_depth=8, min_samples_leaf=14, random_state=118, class_weight=balanced, n_jobs=1. Paridad de exportación sklearn/JSON en subconjunto de entrenamiento cada 43 filas comprobada para los cuatro modelos, no es prueba de generalización. Se entrena con 6/12/24 semillas anidadas para curva de aprendizaje. 24 semillas fijadas de antemano como candidato. No optimización de hiperparámetros histórica ni actual.

Desarrollo 1751–1760 (Madrid 2025); referencia 1801–1820 (Madrid 2026), A y D; mismos episodios para todos los modelos dentro del split. No se selecciona umbral con estos resultados. RESISTO reutiliza residuos de desarrollo; Madrid ya explorado. Las semillas no se solapan con el entrenamiento ni con C4. 600 evaluaciones modelo-episodio en desarrollo, 720 en referencia. Los episodios comparten fondo por semilla: no tratarlos como observaciones independientes de campo. Etiquetas siguen siendo sintéticas.

## Resultados
Curva: 32382, 64852 y 130086 vectores; ajuste RF .8187, 1.9354 y 4.1701 s (entorno de análisis; excluye generación/exportación). En D de desarrollo: post-onset 18/20,20/20,20/20; sin prematura 18/20,18/20,19/20; falsas sospechas 5/40,7/40,5/40. No demuestra óptimo ni monotonicidad de falsos positivos. Control 117843 muestras, 3.5343 s. En referencia A todos los modelos 40/40 sin prematuras, 0/80 negativos; D, modelo actual 30/40 post y 27/40 sin prematura, 33/80 negativos; control 30/40 y 26/40, 30/80; mixto 38/40 y 34/40, 14/80. Mejora parcial, no validación real.

## Decisión de aceptación
Puerta exploratoria previa (comparación referencia A/D, no pérdida de recall limpio o aumento FP en A, mejora recall limpio y FP en D y no pérdida post-onset D): 5/5 criterios. NO autoriza despliegue. Puerta existente lab/model_gate.py semillas 301–306: accuracy 0.81357→0.80775, macro-F1 .76028→.78047, 12/12 y 0/24 ambos; demora media 629.99→814.15 s (+184.16 s), supera tolerancia +10 s. Resultado RECHAZADO, no promovido. Gate estructural e integridad válido. No relajar tolerancia retrospectivamente.

Estrés lab/ood_stress.py semillas nuevas 1901–1906 (seis modos, 12 incendios y 24 negativos por modo/modelo). Alta contaminación común: 0→10/12 detectados posteriores, pero 24→23/24 falsos episodios; alta humedad: 11→0/12 detectados, regresión crítica. Mezcla gruesa y único nodo: 0/12 ambos por comportamiento/gates existentes; sublectura PM2.5 10/12 ambos. No afirmar que todo se debe a RF: gates permanecen fijos, y las perturbaciones son hipotéticas. Mantener V4 como baseline operativo, registrar también sus fallos. El candidato queda exclusivamente para investigación. Si se desarrolla otro, usar nuevos conjuntos de evaluación, condiciones adversariales de desarrollo, y comparar con gates comunes; no reutilizar referencia como test ciego. No ampliar alcance sin revisar tiempo de entrega.

## Reproducción
Entorno aislado Python 3.13.5, numpy 2.3.5, pandas 2.2.3, scipy 1.17.0, sklearn 1.8.0. No instalar en host ni alterar otros servicios independientes del host. Desde demos/edge1000-v4:
```bash
python -m lab.robust_training_study /ruta/Dataset.zip /ruta/climate_fit.json --out resultados/robust_training
python -m lab.model_gate --candidate resultados/robust_training/mixed24.json --baseline models/forest.json --out resultados/robust_training/gates/model_gate.json
python -m lab.ood_stress --seeds 1901 1902 1903 1904 1905 1906 --out resultados/robust_training/gates/stress_baseline
python -m lab.ood_stress --seeds 1901 1902 1903 1904 1905 1906 --model resultados/robust_training/mixed24.json --out resultados/robust_training/gates/stress_candidate
```
El gate sale con código 1 por rechazo previsto; NO usar --promote. Script comprueba los hashes de Madrid y climate_fit. Artefactos completos entregados al operador en ZIP; repositorio registra tablas resumidas y código. Hash SHA256 training_runs.csv ea4765ad3e254b940b4569ce0f48619eefde539450bc8269701b4eca95c4d7e7; training_summary.json 885c43ab133fa513e3f89cbfc5842f49247f41713a2325f1686038049a58ba10; candidato mixed24.json ca6b4833d7f4b7c335a8f3f55b31176c8c3ac359582a616dfb84eeedde3e90d1. 122.684 s total estudio entrenamiento/evaluación en entorno de análisis; no tiempo del Edge. Código de gate, promote, ood_stress y threshold_sensitivity comprobado por hash contra release. Tests aislados existentes 10/10 con wheel Paho vendorizado. No se ejecutó suite completa de la release ni E2E MQTT para candidato.

## Prioridad de cierre
No sustituir modelo desplegado. Cerrar evidencias Cloud, resúmenes zonales y transferencia con integridad/rollback; profiling por componente, comparación justa RF/reglas, capacidad y pérdidas MQTT, escenarios y modelo de humo con límites explícitos. Los resultados negativos son resultados científicos, no ocultarlos ni retrasar demo funcional por entrenamiento indefinido.
