# evidencia/ — paquete de evidencias WildfireSense (07/12/2026)

Base: rama `release/wildfiresense-v4-final` @ `31806bf1f0ce50e3b1208d44fe5fad96ebe789b1`. El paquete original añadió evidencias sin modificar el código ni los resultados existentes. Las revisiones editoriales de estos índices se registran en Git; los datos experimentales permanecen intactos.
Verificar: `cd demos/edge1000-v4/evidencia && sh scripts/verificar_paquete.sh`.

| Carpeta | Contenido | Nivel |
|---|---|---|
| `r2_20261207/` | 28 runs crudos P1-P8, tablas derivadas, scripts de reconstruccion, 4 figuras | primario (crudo) / derivado |
| `historico_20261130/` | linea base 30-nov (build previo a C5/C6): x5 crudo; x10/x20/x30 transcritos | x5 primario; resto **secundario** |
| `p3e_p3f/` | P3e (cuotas Broker/Cloud) y P3f (NetEm rate32/rate128/delay150): 5 runs | primario |
| `p4_p5/` | 1.260 evaluaciones pareadas RF/reglas + muestreo; `piloto_smoke/` | primario / piloto |
| `p6_p7/` | 84 geometria + 504 corrupcion; `piloto_smoke/` | primario / piloto |
| `p8_offline/` | 9 ensayos multi-fuego offline (3 escenas x semillas 42-44) | primario |
| `p8_online/`, `p9/`, `p10/` | runs crudos online multi-fuego, 1 h nominal, incendio nominal | primario |
| `red_logs/` | before/after cgroup, series CPU/RAM, estado edge P3f | primario |
| `incidentes/` | `incidents_p3.json`, `p8_online_incidents.json`, stats | primario (API Cloud) |
| `research/` | notebooks 00/01, resultados, FINDINGS (sin Dataset.zip ni venv) | primario (analisis datos) |
| `historico_edge_final_antiguo/` | 17 JSON de EDGE_FINAL distintos de los del repo (versiones antiguas) | **secundario** |
| `INDICE_EXPERIMENTOS.csv` | 37 runs: campana, run_id, commit, escena, semilla, velocidad, ciclos, red, perdida, PDR, donde se cita | indice |
| `INDICE_OTROS_CONJUNTOS.csv` | conjuntos sin run_id (P4-P7, P8 offline, series) | indice |
| `TRAZABILIDAD_INFORME.md` | cada resultado del informe -> evidencia -> script | indice |
| `PROCEDENCIA.md`, `FALTAN.md`, `MANIFEST_SHA256.txt` | origen, lo no incluido, hashes | control |

## Reglas de publicacion
- NO incluidos: PCAP, bases SQLite, ZIP originales, `fuentes_equipo` (guidelines, diapositivas, TFG, correo: privados/docentes), `Dataset.zip`.
- Las cifras x10/x20/x30 de los registros textuales de ejecución constituyen evidencia secundaria: no se dispone de sus JSON originales.
- Versiones: P3e corre con `c39702d`; P3f con `f711b82`; P8 online, P9 y P10 con `297a3db`; R2 mezcla `0959341`, `52162d2` y otros (ver `INDICE_EXPERIMENTOS.csv`, columna `commit`). Las comparaciones deben tener en cuenta estas diferencias de revisión.
