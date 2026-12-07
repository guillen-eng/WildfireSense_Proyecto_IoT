# WildfireSense — estudio exploratorio de fuentes ambientales (fase 1)

Análisis reproducible de `Dataset.zip`, independiente del generador V4 y del Random Forest operativo. Los notebooks incluyen resultados ejecutados y comentarios en español.

## Ejecutar
1. Colocar el `Dataset.zip` original (no incluido) en el directorio de trabajo del estudio o en su directorio padre, sin descomprimirlo.
2. Desde el directorio de trabajo `evidencia/research/`, crear un entorno e instalar dependencias:

```bash
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
jupyter lab
```

3. Abrir `notebooks/00_inventory.ipynb`, ejecutar todas las celdas; repetir con `01_exploratory_analysis.ipynb`. Los resultados se escriben en `results/` (se reemplazan los CSV del mismo nombre).

En Colab: subir el ZIP original a `/content/Dataset.zip`, abrir cada notebook y, si falta alguna dependencia, instalarla con `%pip install pandas numpy scipy matplotlib h5py openpyxl`. Los resultados quedarán en `/content/results` si se ejecuta desde `/content`.

## Entregables
- `00_inventory.ipynb`: hashes SHA-256, inventario de archivos, esquemas y procedencia.
- `01_exploratory_analysis.ipynb`: calidad, estadísticos, relaciones, retardos exactos, bloques de Smoke, sensibilidad a ceros y reanálisis chino submuestreado.
- `results/parameter_provenance.csv`: valores V4 y candidatos exploratorios, NO parámetros V5 aprobados.
- `results/figures/`: gráficos reproducibles (histogramas P1–P99, parejas y serie de humo).
- `docs/FINDINGS.md`: hallazgos y decisiones pendientes.

## Alcance
Madrid se empareja por estación/fecha/hora y bandera V; no se establece una zona horaria sin verificar documentación. CN-Reanalysis: 48 archivos, paso espacial 8; unidades nativas sin confirmar. RESISTO y Brindisi originales no incluidos. El Excel no tiene procedencia verificada. El notebook externo Colab no se ha inspeccionado; no se ejecuta código de terceros. No se genera ni valida un dataset de incendios reales. Antes de calibrar: separar periodos, estaciones y familias de sesiones; fijar criterios de aceptación y reservar test independiente.
