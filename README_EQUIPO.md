# Colaboración, mantenimiento y entrega

La entrada académica es [README.md](README.md). La guía vigente está en [CLOUD_AI_SCHEDULER.md](demos/edge1000-v4/docs/CLOUD_AI_SCHEDULER.md); los ensayos y los comandos de comprobación se encuentran en [REPRODUCIR.md](demos/edge1000-v4/docs/REPRODUCIR.md).

- La rama `release/wildfiresense-v4-final` contiene la entrega técnica depurada; `release/wildfiresense-academic-rc1` conserva el commit ensayado en CI. El detector, modelo y evidencias históricas no se modifican. Las instalaciones existentes deben actualizar solo cuando el equipo confirme sus rutas y configuración.
- La etiqueta técnica anterior no se mueve. [Archivo histórico completo](https://github.com/guillen-eng/WildfireSense_Proyecto_IoT/tree/fa8ad009e24119eadd52be01c35e85820dc062ea) y sus ramas permiten reproducir los prototipos retirados del árbol de entrega.
- Cada nueva ejecución registra commit, configuración, run ID, versión/hash del modelo, hardware, métricas y límites. No sobrescribir evidencias ni reutilizar resultados como si pertenecieran a otra versión.
- Mantener snapshots SQLite, credenciales, logs privados y capturas originales fuera del repositorio público. No borrar volúmenes ni promover candidatos automáticamente.
- Las contribuciones individuales y la declaración de uso de IA se confirman por los autores; el mapa de defensa propone preparación, no atribuye trabajo.
