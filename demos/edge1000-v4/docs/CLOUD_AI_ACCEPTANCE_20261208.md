# WildfireSense — Cloud AI acceptance record

Date: 2026-12-08 (CET). Scope: separate two-PC REPRO installation (same physical laboratory). Evidence from operator terminal outputs and dashboard screenshot, not independent remote access by the author of this record. Base source commit: `9f0e29edb1845af1817c2892d0c80002c12c8020`; local archive/dashboard/scheduler changes were subsequently consolidated in a071eb31e71f4e7d906903483aa6740571eac356.

## Acceptance results

| Check | Observed result |
|---|---|
| Reinstall from clean clones | Windows Edge and Linux Cloud, independent broker port 18883, Cloud HTTP 8091 (original 1883/8090) |
| Repository evidence integrity | 408/408 SHA-256 checks at base commit |
| Normal smoke test | 2,000/2,000 readings, 1,000 virtual nodes |
| Nominal fire replay | 47,981/47,981 published readings accepted, 1,000 independent MQTT publishing clients, 9 suspected-fire alerts, 1 SOS, 413 evidence rows persisted |
| Archive migration | 413/413 evidence rows; all nine existing tables unchanged by sorted-row hashes, SQLite quick_check OK |
| Reviewed operational export | One incident labelled fast_fire using known simulated scenario; 99 exported rows |
| Final repository regression | 137/137 tests, 57.026 s on Linux |
| Host scheduler/status package | 28/28 tests rerun on assistant-side environment; 11/11 manifest files verified |
| Periodic experimental C7 | One successful training followed by four skipped_no_new cycles; about 38 s for first cycle |
| C7 reviewed export | 3,234 lines; three effective labels, all fast_fire |
| Candidate binary reproduction | rf-fea9148293b0, SHA-256 15bcd205ee80e35a3a3f43a75aae1ee84c132b928260b8b941a24ea74ff17838 |
| Concurrent reception | 19 observations with trainer active and MQTT connected; Edge +3,661 readings; Cloud +7 global and +7 zonal windows over 36.3 s (approximately 100.8 readings/s); scheduler exit 0 |
| Permanent timer | Enabled via systemd; first operational check 20:02:40 UTC, skipped_insufficient, exit 0 |
| Final receiver | wildfiresense-cloud-ai:status-repro; health MQTT connected, started at 20:03:18 UTC |
| Dashboard | Operational scheduler status available; 1/10 new labels, 1/2 effective classes, no operational candidate |

## Frozen baseline and training validation

Baseline `rf-a288fc78989a`, SHA-256 `31fc35607f7dd8b147b6cb0bdcbd86e24484c8b8046f015c71fba614757c4a7b`. No promotion performed. C7 source SHA-256 `53add41d16ff0b6ed5cdfb2fe5bc2ab0e5dd6a8f805268b85d94850a90c4f22b`. Updated trainer local image ID `sha256:59ee4330c3903753d18fb48d0d86ea732932b8d98d824f7904a895b357035821`.

C7 gate, common seeds 301–306 (36 episodes, 104,915 observations):

| Metric | Baseline | Candidate |
|---|---:|---:|
| Accuracy | 81.3573% | 81.8710% |
| Macro-F1 | 76.0281% | 77.5369% |
| Fire episodes detected | 12/12 | 12/12 |
| False-positive episodes | 0/24 | 0/24 |
| Mean detection delay | 629.99 s | 638.32 s |

Candidate passed 9/9 additional scenarios. Detection delay increased by 8.33 s, within the gate tolerance, so improved classification does not establish superior detection. The legacy `labels_used: 0` field is not the number of exported observations; use the actual JSONL line count (3,234). Candidate remains experimental and requires further OOD review and explicit transfer.

## Operational configuration and limits

The host scheduler checks every 15 minutes after the preceding service finishes, with at least 10 new/modified effective labels, at least two effective classes and a six-hour cooldown. Trainer: one CPU, 3 GiB RAM, no additional swap, no network; read-only input snapshot and baseline. The dashboard reads a bounded public JSON status, not the Docker socket. Local paths, container identity and image ID are installation-specific. The original Cloud remains separate. Operator also confirmed that the permanent timer was enabled and active, with the next check scheduled for 21:17:40 CET. Only the first permanent operational invocation is evidenced here; periodic invocation with training was demonstrated with offline C7, not a positive operational multi-class campaign. Data are synthetic, selected evidence is subject to detection/selection bias, archive disk growth is not capped, and no field validation has been performed. Concurrent sampling does not establish identical latency or exclude brief inter-sample disconnections. A ResourceWarning in lab/train.py did not fail regression. The final deployed UI shows the last observed scheduler status, not proof of current timer activity. Legacy controls are disabled in external mode; dropdown choice may differ from stored label.


Raw terminal records, screenshots, SQLite snapshots and candidate artifacts are retained separately in the acceptance evidence bundle and on the two test hosts. This summary is not a substitute for these artifacts or for the P1–P10 evidence. The portable release templates must be checked before declaring a fresh final-revision installation reproducible.

## Editorial clarification for academic closure

The acceptance results above are operator-reported observations, not a new experiment on the academic branch. The historical C7 candidate rf-4928704aa2cc and its OOD study are distinct from rf-fea9148293b0. The portable package separately passed 31 host tests in the analysis environment; the subsequent GitHub CI and fresh exact-template results are recorded independently in [CI acceptance](CI_ACCEPTANCE_20261208.md). No change to the original P1–P10 manifest is required for this later acceptance. See [architecture](ARCHITECTURE.md), [defence](DEFENSA_Y_RESULTADOS.md) and [reproduction](REPRODUCIR.md).
