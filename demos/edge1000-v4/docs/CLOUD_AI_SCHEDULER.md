# Dedicated two-PC deployment with Cloud AI scheduler

The host scheduler is the tested V3.1 implementation. It is intentionally restricted to Compose project `wf-repro-cloud`, service `cloud`, and a named volume beginning with `wf-repro-`. The frozen model is `rf-a288fc78989a`; model SHA-256 is checked at each invocation. Do not remove these safety checks to use the original receiver. These files are a portable deployment template derived from the accepted REPRO installation; do not start a second receiver against the same volume. Existing installations should keep their validated Compose and systemd configuration until a planned migration. Commands below are for a fresh dedicated installation on a trusted LAN; MQTT is anonymous and not TLS-protected. Restrict the Windows firewall to the Linux peer and do not expose ports publicly.

## PC1 Windows (PowerShell)

From `demos/edge1000-v4`, choose the actual Windows LAN IPv4 (replace the example) and a free host port. Use the same port on PC2.

```powershell
$env:EDGE_MQTT_BIND_IP = "192.168.1.128" # example; replace
$env:EDGE_MQTT_PORT = "18883"
docker compose -f docker-compose.scheduler-edge.yml config --quiet
docker compose -f docker-compose.scheduler-edge.yml build edge
docker compose -f docker-compose.scheduler-edge.yml up -d mosquitto edge
docker exec wf-repro-edge-edge-1 sha256sum /app/models/forest.json
```

Expected SHA-256: `31fc35607f7dd8b147b6cb0bdcbd86e24484c8b8046f015c71fba614757c4a7b`.

## PC2 Linux (local Docker, systemd)

Clone the same revision. From `demos/edge1000-v4` use a local checkout path without spaces or special characters. The separate model directory must not overwrite an existing deployment's model. Commands below assume a fresh dedicated installation; inspect any existing service/volume before proceeding.

```bash
REPO="$PWD"
export EDGE_MQTT_HOST="192.168.1.128" # replace with PC1 LAN IPv4
export EDGE_MQTT_PORT=18883
export CLOUD_HTTP_PORT=8091
export CLOUD_STATE_VOLUME=wf-repro-cloud-state
export CLOUD_MODELS_DIR="$HOME/wildfiresense-repro-models"
mkdir -p "$CLOUD_MODELS_DIR"
# Copy only if the independent model does not already exist.
test -e "$CLOUD_MODELS_DIR/forest.json" || cp models/forest.json "$CLOUD_MODELS_DIR/forest.json"
sha256sum "$CLOUD_MODELS_DIR/forest.json"
sudo install -d -m 755 /var/lib/wildfiresense-cloud-status
# STOP if this volume or the named REPRO receiver already belongs to an existing deployment.
sudo docker volume ls --filter name="$CLOUD_STATE_VOLUME"
sudo docker ps -a --filter name=wf-iot-cloud-repro
# Only on the fresh dedicated installation:
sudo docker volume create "$CLOUD_STATE_VOLUME"
wf() {
  sudo --preserve-env=EDGE_MQTT_HOST,EDGE_MQTT_PORT,CLOUD_HTTP_PORT,CLOUD_STATE_VOLUME,CLOUD_MODELS_DIR \
    docker compose -f docker-compose.scheduler-cloud.yml "$@"
}
wf --profile training config --quiet
wf --profile training build cloud trainer
wf up -d --no-deps --no-build cloud
curl -fsS http://127.0.0.1:8091/api/health
TRAINER_IMAGE=$(sudo docker image inspect wildfiresense-cloud-ai:trainer-archive-repro --format '{{.Id}}')
```

Verify the trainer contains archive-aware export, run the regression before enabling any service, and verify that the host is the intended dedicated receiver. Image IDs are machine-local; record the actual ID, source revision, Python base image and dependency versions. The existing Dockerfile does not guarantee bit-identical images across dates/platforms.

```bash
sudo docker run --rm --network none "$TRAINER_IMAGE" python -c 'import inspect; from cloud.labels import training_rows; assert "training_evidence" in inspect.getsource(training_rows)'
sudo docker run --rm --network none --mount "type=bind,source=$REPO,target=/app,readonly" -e PYTHONPATH=/app "$TRAINER_IMAGE" python -m unittest discover -s /app/tests -v
PYTHONPATH="$REPO" python3 -m unittest discover -s ops/scheduler -v
```

Reference counts: 137 repository tests reported on Linux and 31 host-package tests executed separately in the analysis environment. Record the actual fresh test counts and failures rather than accepting a count alone. Generate units without installing anything, review them, and install only on the fresh dedicated deployment. The unit runs as root to access the local Docker daemon; keep the installed scripts root-owned and never mount the Docker socket into the receiver. Verify that no other scheduler is using the same state directory or receiver.

```bash
UNIT_DIR=$(mktemp -d)
python3 ops/scheduler/render_units.py --repo "$REPO" --baseline "$CLOUD_MODELS_DIR/forest.json" --trainer-image "$TRAINER_IMAGE" --out-dir "$UNIT_DIR"
cat "$UNIT_DIR"/*.service "$UNIT_DIR"/*.timer
sudo install -d -m 755 /opt/wildfiresense-scheduler
sudo install -d -m 700 /var/lib/wildfiresense-scheduler-operational
sudo install -o root -g root -m 500 ops/scheduler/cloud_scheduler.py ops/scheduler/scheduler_status.py /opt/wildfiresense-scheduler/
sudo install -o root -g root -m 644 "$UNIT_DIR"/*.service "$UNIT_DIR"/*.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemd-analyze verify /etc/systemd/system/wf-scheduler-operational.service /etc/systemd/system/wf-scheduler-operational.timer
sudo systemctl enable --now wf-scheduler-operational.timer
```

After the first check finishes, query `curl -fsS http://127.0.0.1:8091/api/scheduler`, inspect `sudo systemctl list-timers --all` and `sudo journalctl -u wf-scheduler-operational.service --no-pager -n 100`. A fresh database should produce `skipped_no_new`; an insufficiently labelled one should produce `skipped_insufficient`. The timer checks 15 minutes after each completion, requires ten new/changed effective labels, at least two effective classes and six hours since the previous completed gate. It launches a separate offline trainer (1 CPU, 3 GiB, no extra swap) and never promotes automatically. A rejected candidate also consumes the processed label fingerprint; failures retain pending labels and back off. The scheduler requires at least 5 GiB free disk space, but this is not an archive size cap.

From PC1 use `ssh -N -o ExitOnForwardFailure=yes -L 18092:127.0.0.1:8091 <linux-user>@<linux-LAN-IP>` (substitute actual values); open `http://127.0.0.1:18092`. Run a normal smoke test from PC1:

```powershell
docker compose -f docker-compose.scheduler-edge.yml run --rm --no-deps simulator python -m lab.mqtt_run --scene normal --nodes 1000 --clients 1 --cycles 2 --period 10 --speed 1 --seed 42
```

Inspect both APIs, check 2000 accepted messages and no fire alarms for this smoke scenario. Record the actual results rather than assuming success.

To disable future scheduling without deleting evidence: `sudo systemctl disable --now wf-scheduler-operational.timer`. This does not stop a trainer already running; inspect the service and wait for its normal completion. Do not delete volumes or private scheduler state. Back up SQLite using the SQLite backup API, not a raw live file copy. Do not automatically promote the C7 candidate; transfer and rollback remain separate controlled procedures in the original repository.

## Scope and limits

The positive automatic training test used offline C7 (three verified fast_fire labels; 3234 exported JSONL rows); the actual receiver has one verified label and 99 exported rows. No positive end-to-end operational campaign with ten labels and multiple effective classes has been demonstrated. Training eligibility counts labels, not independent episodes or usable exported rows. Selected evidence is biased toward detected events; storage is not capped; all data are synthetic. Read-only dashboard status is the last observed check, not proof of timer liveness. The portable templates were subsequently built and exercised on a disposable single Linux GitHub Actions runner (see [CI acceptance](CI_ACCEPTANCE_20261208.md)): 1,000 MQTT clients, 2,000/2,000 normal readings, Cloud aggregate reception and one real host scheduler skip. This does not reproduce physical two-PC latency or the positive operational multiclass campaign; it does not install or activate a systemd timer on the runner. The accepted physical deployment used equivalent local Compose variants and host-specific units.
