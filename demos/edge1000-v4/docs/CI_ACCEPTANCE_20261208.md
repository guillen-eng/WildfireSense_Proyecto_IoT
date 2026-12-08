# Academic release — independent CI acceptance (8 December 2026)

Tested revision: `95650b182a390193c4b9a5e1f684f7a79eb0fc92`. Workflow run [48165693883](https://github.com/guillen-eng/WildfireSense_Proyecto_IoT/actions/runs/48165693883), conclusion success; checks and fresh-template-smoke both succeeded. This record transcribes the public GitHub run and job logs. It is not a new experiment on the two physical laboratory computers.

| Check | Observed result |
|---|---|
| Baseline SHA-256 | Original model matched before and after the integration check (both copies) |
| Evidence manifest | 408 entries checked, hashes OK |
| Derived tables | benchmarks.csv, loss_mqtt.csv and profiles.csv rebuilt byte-identically |
| Incident scoring | 4 recorded incidents scored by existing script |
| Repository regression | 137 tests passed, 28.019 s |
| Host scheduler regression | 31 tests passed, 0.045 s |
| Dashboard | JavaScript tests OK |
| Exact Compose configuration | Edge demo and Cloud training profiles passed |
| Static documentation/source check | 254 relative Markdown links and 96 Python sources checked |
| Fresh Docker builds | Published scheduler Edge runtime, Cloud runtime and trainer images |
| Live normal smoke | 1,000 distinct nodes and independent publishing clients, 2,000 sent/accepted, no SOS or Cloud alerts; global and zonal windows received |
| Scheduler invocation | Units rendered without installing; real host status wrapper captured fresh database, skipped_no_new, no candidate, read-only status endpoint |
| Cleanup | Only disposable runner services stopped |

Source logs: [checks](https://github.com/guillen-eng/WildfireSense_Proyecto_IoT/actions/runs/48165693883/job/147829876619) and [fresh-template-smoke](https://github.com/guillen-eng/WildfireSense_Proyecto_IoT/actions/runs/48165693883/job/147829877262). CI receipt artifact: [fresh-template-smoke-receipts](https://github.com/guillen-eng/WildfireSense_Proyecto_IoT/actions/runs/48165693883/artifacts/16216929464), archive SHA-256 reported by GitHub `88a872aff96099661e47a2c548ebcd8210a3d87706d67f880b8060e851a473d4`. Artifact retention expires 8 March 2027; this summary preserves the observed results beyond retention. The first documentary verification also passed in [run 48165214189](https://github.com/guillen-eng/WildfireSense_Proyecto_IoT/actions/runs/48165214189).

The runner represents an independent fresh **one-host** installation. Its MQTT path crosses the runner's Docker/host networking, not a physical two-PC LAN. It does not measure representative Windows–Linux timing, fire-detection sensitivity, radio/energy, long-term retention, or an operational positive multiclass training campaign. The scheduler did not install a permanent timer or promote a model. The successful 8 December physical acceptance and previous offline C7 results remain separately documented. The tested tree is preserved in the candidate branch; later documentation-only receipt changes do not create new measurements.
