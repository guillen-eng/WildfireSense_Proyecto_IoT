# C7 — Aceptación física de transferencia y rollback aislados (06/12/2026)

> **Registro histórico de ingeniería.** Los estados y las verificaciones previstas corresponden a la revisión documentada. La configuración vigente y su aceptación se recogen en [despliegue definitivo](DESPLIEGUE_FINAL.md) y [aceptación final](FINAL_ACCEPTANCE_20261207.md).

Fuente: terminales Linux y Windows recogidas en registros textuales de ejecución. Candidato real rf-4928704aa2cc, gate original aprobado pero no autorizado para uso operativo por regresión OOD en humedad alta. Modelo de referencia rf-a288fc78989a.

1. Linux: Retrainer.promote sobre snapshot independiente de SQLite y forest.json, no sobre Cloud operativo. Primera exportación falló con sqlite3.OperationalError al montar directorio :ro (compatible con requisitos WAL de SQLite); redirección produjo fichero vacío. Corregido usando montaje escribible del directorio experimental y UID/GID del operador, manteniendo script :ro. El código registry abre DB en mode=ro.
2. Dos exportaciones correctas produjeron bundle de 255K (ls -lh), SHA256 07aab64dcbd324fc3fee58e278fe75c0fe0e27fed56b2128814eb2f5b4ba3da8.
3. SCP Linux→Windows: 255KB, 8.6MB/s reportados, 00:00 redondeado; no medición precisa de latencia ni benchmark. Hash del bundle idéntico en Windows.
4. Contenedor efímero Windows sin red, directorio experimental independiente. Apply mode active sobre copia forest.json: validated_and_installed, rf-4928704aa2cc, SHA256 b8e3da5e55696c8eaf60670c228645082116c2418f107236be35dc99327c939b, previous rf-a288fc78989a, restart_required true. Proceso Python independiente Forest cargó versión candidata.
5. Rollback Windows: restored, rf-a288fc78989a, SHA256 31fc35607f7dd8b147b6cb0bdcbd86e24484c8b8046f015c71fba614757c4a7b; Get-FileHash confirma bytes originales.
6. Rollback Linux: Retrainer.rollback devolvió rf-a288fc78989a; hash de copia experimental y de modelo Cloud operativo idénticos al original.

Aceptado el recorrido físico de distribución manual, integridad, carga de candidato real en proceso independiente y restauración en ambas copias. No se ha actualizado ni reiniciado el Gateway operativo ni demostrado actualización en caliente; no se ha medido inferencia del candidato por MQTT. SHA256 no sustituye autenticación SSH. No afirmar despliegue productivo, ni mejora general del candidato. Pendientes disparo automático a 10 etiquetas (ensayo separado), suite completa de regresión y confirmación de estado operativo final. El candidato conserva estado candidate en copia tras rollback por diseño del registro existente; decisión OOD no autoriza distribución productiva. Conservar originales y recibos localmente, no publicar bundle ni SQLite. No modificar main, otros servicios independientes del host ni detector operativo.
