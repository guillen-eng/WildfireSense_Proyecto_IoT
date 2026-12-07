# P3e — Comprobación cgroup previa a cuotas (07/12/2026)

> **Registro histórico de ingeniería.** Los estados y las verificaciones previstas corresponden a la revisión documentada. La configuración vigente y su aceptación se recogen en [despliegue definitivo](DESPLIEGUE_FINAL.md) y [aceptación final](FINAL_ACCEPTANCE_20261207.md).

Fuente: terminales Windows/Linux recogidas en los registros de ejecución. Broker y Cloud sin cuota explícita antes de este paso. No se ha aplicado docker update ni ejecutado el ensayo restringido.

| Componente | memory.current bytes | memory.peak bytes | current MiB | peak MiB | memory.events max/oom/oom_kill | CPU usage_usec acumulado |
|---|---:|---:|---:|---:|---|---:|
| Broker | 15548416 | 25432064 | 14.828125 | 24.25390625 | 0/0/0 | 1169579442 |
| Cloud | 42344448 | 45809664 | 40.3828125 | 43.6875 | 0/0/0 | 140860186 |

low/high/oom_group_kill también cero en ambos. nr_periods/nr_throttled/throttled_usec cero bajo configuración sin cuota; no inferir ausencia de contención de host. CPU usage_usec es acumulado de contenedor, no media por ensayo. memory.peak es máximo histórico observado en cgroup (no del intervalo P3e), y memory.current incluye caché contabilizada; no equiparar a RSS ni docker stats.

Las cuotas candidatas derivadas en P3E_RECURSOS_BASELINE_20261207.md (factor4 sobre máximos *muestreados* de docker stats, no sobre memory.peak) son viables para un ensayo: Broker .5CPU/64MiB, Cloud .5CPU/128MiB. Memoria actual/peak histórico por debajo de mitad de cuota en ambos: Broker 23.17%/37.90%, Cloud31.55%/34.13%. Margen cuota/peak histórico 2.64x/2.93x. No prometer que jamás habrá OOM. No confundir margen con norma o hardware real. Edge permanece .5CPU/512MiB. Cloud entrenamiento aislado1CPU/3GiB. Sin cambiar modelo, broker ni Cloud runtime hasta nueva sesión. Las cuotas propuestas se verifican bajo carga; no son las de las pruebas anteriores.

Plan de la fase (histórico): confirmar servicio y backlog0, comprobar límites efectivos y memoria.swap.max; aplicar docker update sólo al broker y Cloud existentes (swap total igual RAM), verificar cgroups/inspect; guardar memory.events/cpu.stat antes y después y monitorizar ambos, repetir normal/fast_fire x8 con seed42,48 ciclos. Registrar si se cambia cuota o si hay reinicio/OOM. Si la carga actual cambia o se supera mitad de la cuota candidata, revisar antes de aplicar. No hacer entrenamiento dentro de Cloud limitado, no tocar otros servicios independientes del host ni volúmenes.

Informe: mantener fuentes LaTeX separadas de código/datasets en repositorio documental privado o actualización selectiva por archivos. No publicar borrador del equipo en repositorio público sin autorización. 
