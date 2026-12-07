# WildfireSense — final two-PC deployment (release/wildfiresense-v4-final)

## Scope and reproducibility

This is the laboratory topology validated during P1–P10, not a certified fire detection system. PC1 Windows: simulator, Mosquitto and Edge/RF; PC2 Linux: receiver, SQLite, HTTP UI and isolated training. The LAN uses anonymous MQTT without TLS: trusted isolated LAN only, firewall limited to PC2, no public exposure. HTTP bound to loopback; SSH forwarding for remote viewing. Do not reuse the older one-PC Compose as the final topology.

| Service | CPU quota | Memory | Extra swap |
|---|---:|---:|---|
| Mosquitto | 0.5 | 64 MiB | none |
| Edge | 0.5 | 512 MiB | Docker default, inspect actual value |
| Cloud | 0.5 | 128 MiB | none |
| Trainer/validator | 1 | 3 GiB | none |

Broker/Cloud limits reproduce P3e/P9. Edge memory and CPU reproduce previous Compose; no extra swap policy imposed on Edge since it was not established in the experiment. Simulator and host excluded. Training uses a separate container with no network. Model and detector unchanged. See https://docs.docker.com/reference/compose-file/services/#memswap_limit and docs/P9_ENDURANCE_RESULTS_20261207.md. The new final deployment passed the two-PC closure checks at revision 1e08f9e; see [final acceptance](FINAL_ACCEPTANCE_20261207.md) for scope and limitations.

## New installation (do not use these as migration commands on the existing laboratory)

Both PCs clone the release branch; run commands from demos/edge1000-v4. On Windows set the actual PC1 LAN address and keep the existing project name:
```powershell
$env:EDGE_MQTT_BIND_IP="<PC1 LAN IPv4>"
docker compose -p wf-final-edge -f docker-compose.two-pc-edge.yml config --quiet
docker compose -p wf-final-edge -f docker-compose.two-pc-edge.yml up -d --build mosquitto edge
```

Linux PC2, fresh installation only: create a separate writable host model directory seeded once from the tracked baseline; never overwrite existing trained models. Use the actual PC1 LAN address.
```bash
export EDGE_MQTT_HOST="<PC1 LAN IPv4>"
export CLOUD_MODELS_DIR="$HOME/wildfiresense-cloud-models"
mkdir -p "$CLOUD_MODELS_DIR"
test -e "$CLOUD_MODELS_DIR/forest.json" || cp models/forest.json "$CLOUD_MODELS_DIR/forest.json"
sudo docker volume create wf-iot-cloud-state
sudo --preserve-env=EDGE_MQTT_HOST,CLOUD_MODELS_DIR docker compose -p wf-final-cloud -f docker-compose.two-pc-cloud.yml config --quiet
sudo --preserve-env=EDGE_MQTT_HOST,CLOUD_MODELS_DIR docker compose -p wf-final-cloud -f docker-compose.two-pc-cloud.yml up -d --build cloud
curl -fsS http://127.0.0.1:8090/api/health
```
For migration from existing manual wf-iot-cloud, stop and retain the previous container and back up state/models before creating the Compose service; never run both concurrently. Verify env, volume and model hash. External volume avoids deletion by Compose. Preserve PC1 journal and existing broker unless a controlled recreation is required. Do not run down -v. Keep rollback container stopped.

Windows tunnel: ssh -N -L 18090:127.0.0.1:8090 <user>@<PC2 LAN IPv4>. Dashboard http://127.0.0.1:18090. Select individual incidents or TODOS LOS FOCOS for run bce9d643934d in the available history.

## Isolated Cloud intelligence

The final receiver sets CLOUD_RETRAIN=0. It still stores labels, evidence and incident data, but cannot start resource-heavy training or promote models through HTTP. The UI shows the last model reported by Edge, not a Cloud registry claim. The older automatic trigger is a tested legacy capability, not enabled in the final 128 MiB receiver. A human operator starts isolated training after verified labels accumulate; the original automatic threshold of ten labels is not a new experiment or a scheduler claim.

Create an explicit SQLite backup while the Cloud is healthy (not a raw copy of the live main file). For the laboratory, use the following in Linux with the correct repository and env above. This only copies data; no promotion.
```bash
mkdir -p candidate/runs
sudo docker exec wf-iot-cloud python -c 'from lab.isolated_retrain import snapshot; snapshot("/app/state/cloud.sqlite","/tmp/wf-training-input.sqlite")'
sudo docker cp wf-iot-cloud:/tmp/wf-training-input.sqlite candidate/input.sqlite
sudo docker exec wf-iot-cloud rm /tmp/wf-training-input.sqlite
sudo --preserve-env=EDGE_MQTT_HOST,CLOUD_MODELS_DIR docker compose -p wf-final-cloud -f docker-compose.two-pc-cloud.yml --profile training build trainer
sudo --preserve-env=EDGE_MQTT_HOST,CLOUD_MODELS_DIR docker compose -p wf-final-cloud -f docker-compose.two-pc-cloud.yml run --rm --no-deps trainer
```
The runtime must include lab/isolated_retrain.py. The source and baseline mounts are read-only; the trainer creates a new run directory under candidate/runs and copies the baseline and database. It calls the existing Retrainer (export labels, fit, gate, nine scenarios), writes result.json and candidates in work/. A result of no_data means no eligible labelled evidence; rejected means a gate failed. A candidate is NOT automatically activated. The live Cloud model file and SQLite are not written by the trainer. Run OOD comparison using lab.ood_stress (same seeds and transformations as documented for baseline) before any approval. C7 found a humidity regression; keep rf-a288fc78989a deployed.

For a deliberately approved candidate, model exchange uses the existing lab.model_exchange export/apply/rollback tools with the isolated registry and a copy of the Cloud model after explicit promotion **inside the isolated run only**; see docs/ and lab/model_exchange.py --help. Require full gate plus independent OOD review, compare baseline digest on PC1, transfer bundle by authenticated SCP, retain backup, apply offline and restart Edge only when safe. Do not promote a candidate merely because the synthetic gate passes. No hot reload, no automatic live promotion, no new live transfer performed by this change. Preserve live registry as historical; if future authorized deployment changes baseline, reconcile registry deliberately before training. Isolated run rejects baseline/registry mismatch.

## Verification and evidence

Before migration: read existing container inspect, inspect quota and snapshot DB, check active baseline, cloud_available=true/backlog=0. Run Python unittest and JS dashboard fixture test. After migration: verify CPU/RAM/swap, old history count, MQTT, one brief normal run and combined map. See evidencia/ (original records, manifest and reproduction scripts), docs/P8_ONLINE_RESULTS_P9_PROTOCOL_20261207.md, docs/P9_ENDURANCE_RESULTS_20261207.md, docs/P10_NOMINAL_FIRE_RESULTS_20261207.md. Nominal normal/fire observed ~88% application MQTT PUBLISH reduction, not all link traffic. Sustained x30 fails local PDR; the measured capacity is conditional on the experimental workload. The final acceptance is a functional closure check and does not repeat the experimental campaign.
