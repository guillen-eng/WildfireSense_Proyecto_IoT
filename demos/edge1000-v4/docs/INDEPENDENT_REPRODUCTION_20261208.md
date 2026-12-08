# Independent reproducibility assessment — 8 December 2026

The independent team audit used a clean public clone of revision `79ae554`, on Linux with Python 3.13.18 and Node 22.23.4. The following results are reported in the independent audit records; they are not a recovery of the original acceptance logs at `1e08f9e`.

| Check | Reported independent result |
|---|---|
| Evidence manifest | 408/408 SHA-256 entries matched |
| Python regression | 132 tests passed (40.9 s in the extended audit) |
| JavaScript dashboard fixture | Passed |
| Original RF training | 118,586 training rows; exported SHA-256 identical to the frozen reference |
| Per-reading evaluation | 525,939 rows; accuracy 0.7945750363; macro-F1 0.7707050953 |
| P4/P5 replay | 1,260 rows; no differences in reading, alert or detection-delay fields; CPU timings are machine-dependent |

Reference model: `rf-a288fc78989a`, SHA-256 `31fc35607f7dd8b147b6cb0bdcbd86e24484c8b8046f015c71fba614757c4a7b`. This is evidence of deterministic reproduction within the synthetic benchmark, not external wildfire validation.

The independent audit did not execute Docker builds or integration because its environment had no Docker daemon. The physical two-PC acceptance remains the earlier recorded acceptance; independent container deployment, raw PCAP reanalysis and a complete rerun of E1/EPA/C4 were not performed. The original logs and private captures are not included in this document. See [reproduction instructions](REPRODUCIR.md) and [final acceptance](FINAL_ACCEPTANCE_20261207.md).

## Interpretation of the scientific results

- P4 compares the RF criterion to a fixed humidity/temperature predicate under common V4 gates, not an optimised rule-based detector. At period 10 s both detect 60/60 fires; RF generates 0/120 negative suspicions, rules 34/120. Mean TTD is 595.67 s vs 581.11 s (RF vs rules). Fast-fire TTD is identical in all 30 pairs; RF is later in 9/30 slow-fire pairs. RF mean TTD by scene: approximately 193.7 s (fast) and 997.7 s (slow).
- C4 tests only the RF. PM-only background: 38/60 clean detections and 45/120 negative episodes with suspicion; joint PM/climate: 37/60 and 46/120. No relative comparison with rules under those backgrounds is established.
- The generator's physical parameters and detector gates are design hypotheses, not a calibration to forest measurements. The train/test seeds are disjoint, but the history does not establish that the gates were fixed before inspection of test results. No blind evaluation or field generalisation is claimed.
- The final receiver uses CLOUD_RETRAIN=0. The isolated training and controlled transfer are demonstrated; a periodic scheduler is not active. No candidate promotion is implied by passing the gate.

## Operational limitations

MQTT is anonymous and unencrypted on a trusted laboratory LAN. HTTP label/truth endpoints are not authenticated; keep HTTP on loopback and use SSH forwarding. The journal and historical database do not implement a general bounded retention policy, so disk growth must be monitored for prolonged operation. The cause of sustained x30 degradation was not isolated to a particular component. The deployment is a laboratory prototype, not a production fire-alarm service.
