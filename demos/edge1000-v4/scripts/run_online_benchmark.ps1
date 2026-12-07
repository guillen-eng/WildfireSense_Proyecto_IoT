# Run one online experiment on PC1. Run from the edge1000-v4 directory.
# A new Edge process isolates timing windows; existing journal volume is retained.
param(
    [ValidateSet(0,1)][int]$Profiling = 0,
    [ValidateSet("normal","fast_fire","single_extended","dual_fire","large_fire")][string]$Scene = "normal",
    [ValidateRange(1,100000)][int]$Cycles = 12,
    [ValidateRange(1,1000)][double]$Speed = 2,
    [ValidateRange(1,3600)][double]$Period = 10,
    [int]$Seed = 42,
    [ValidateSet(0,1)][int]$Evidence = 1,
    [ValidateSet(0,1)][int]$Zones = 1,
    [ValidateSet("none","iid","origin","west","east")][string]$LossMode = "none",
    [ValidateRange(0,1)][double]$LossProbability = 0,
    [ValidateRange(0,1)][double]$LossOutside = 0.05,
    [int]$LossSeed = 1001,
    [ValidateSet("none","rate128","rate32","delay150")][string]$NetworkCase = "none",
    [string]$OutputRoot = "$HOME\wildfiresense-bench"
)
$ErrorActionPreference = "Stop"
if (-not (Test-Path ".\docker-compose.two-pc-edge.yml")) {
    throw "Run from demos/edge1000-v4"
}
if (-not $env:EDGE_MQTT_BIND_IP) { throw "Set EDGE_MQTT_BIND_IP first" }
$prefix = @("compose","-p","wf-final-edge","-f","docker-compose.two-pc-edge.yml")
function Invoke-Compose([string[]]$CommandArgs) {
    $result = & docker @prefix @CommandArgs
    if ($LASTEXITCODE -ne 0) { throw "Docker failed: $CommandArgs" }
    return $result
}
function Read-Status {
    # Ignore retained status from the old process.
    $raw = Invoke-Compose @("exec","-T","mosquitto","mosquitto_sub","-h","127.0.0.1","-t","wildfiresense/edge/status","-R","-C","1","-W","15")
    return ($raw -join [Environment]::NewLine | ConvertFrom-Json)
}
function Save-Cgroup([string]$name) {
    # Diagnostic only: cgroup v2 on current Docker Linux, v1 fallback.
    $raw = & docker @prefix exec -T edge sh -c 'if [ -r /sys/fs/cgroup/cpu.stat ]; then cat /sys/fs/cgroup/cpu.stat; echo CPU_MAX; cat /sys/fs/cgroup/cpu.max; elif [ -r /sys/fs/cgroup/cpu/cpu.stat ]; then cat /sys/fs/cgroup/cpu/cpu.stat; echo CPU_QUOTA; cat /sys/fs/cgroup/cpu/cpu.cfs_quota_us; echo CPU_PERIOD; cat /sys/fs/cgroup/cpu/cpu.cfs_period_us; else echo CPU_CGROUP_UNAVAILABLE; fi'
    $code = $LASTEXITCODE
    $raw | Set-Content -Encoding UTF8 (Join-Path $dir $name)
    if ($code -ne 0) { Write-Warning "Cgroup capture failed: $name" }
}
function Save-Json($obj, [string]$path) {
    $obj | ConvertTo-Json -Depth 30 | Set-Content -Encoding UTF8 $path
}
$constrained = $NetworkCase -ne "none"
$beforeRestart = Read-Status
if ($beforeRestart.backlog -ne 0 -or (-not $constrained -and -not $beforeRestart.cloud_available)) {
    throw "Cloud must be online and backlog zero before recreating Edge"
}
if ($beforeRestart.model -ne "rf-a288fc78989a") { throw "Unexpected model" }
$tag = (Get-Date -Format "yyyyMMdd-HHmmss") + "-" + [guid]::NewGuid().ToString("N").Substring(0,6)
$suffix = if ($constrained) { "-net-$NetworkCase" } else { "" }
$dir = Join-Path $OutputRoot "$tag-$Scene-p$Profiling-e$Evidence-z$Zones$suffix"
New-Item -ItemType Directory -Force $dir | Out-Null
$commit = (& git rev-parse HEAD).Trim()
if ($LASTEXITCODE -ne 0) { throw "Cannot identify git commit" }
$env:EDGE_PROFILE = "$Profiling"
$env:EDGE_EVIDENCE = "$Evidence"
$env:EDGE_ZONES = "$Zones"
$env:EDGE_ZONE_NODES = "1000"
Save-Json ([ordered]@{
    commit=$commit; profile=$Profiling; scene=$Scene; cycles=$Cycles;
    speed=$Speed; period=$Period; seed=$Seed; nodes=1000; clients=1000;
    evidence=$Evidence; zones=$Zones; cloud_expected=$(if($constrained){"variable"}else{"online"});
    network_case=$NetworkCase; network_emulation_external=$constrained;
    loss_mode=$LossMode; loss_probability=$LossProbability; loss_outside=$LossOutside; loss_seed=$LossSeed
}) (Join-Path $dir "config.json")
Write-Host "Results: $dir"
Invoke-Compose @("up","-d","--no-deps","--force-recreate","edge") | Out-Host
Start-Sleep -Seconds 8
$before = Read-Status
Save-Json $before (Join-Path $dir "edge_before.json")
if ((-not $constrained -and -not $before.cloud_available) -or $before.backlog -ne 0 -or $before.readings -ne 0 -or $before.model -ne "rf-a288fc78989a") {
    throw "Fresh Edge not ready, backlog not empty, or another publisher is active"
}
if ([bool]$before.evidence_enabled -ne [bool]$Evidence -or [bool]$before.zones_enabled -ne [bool]$Zones) {
    throw "Runtime feature flags differ from requested configuration"
}
$ci = [Globalization.CultureInfo]::InvariantCulture
$cmd = @("run","--rm","--no-deps","simulator","python","-m","lab.mqtt_run",
    "--clients","1000","--nodes","1000","--cycles","$Cycles","--period",$Period.ToString($ci),
    "--speed",$Speed.ToString($ci),"--scene",$Scene,"--seed","$Seed")
if ($Profiling -eq 1) { $cmd += "--profile" }
if ($LossMode -ne "none") {
    $cmd += @("--loss-mode",$LossMode,"--loss-probability",$LossProbability.ToString($ci),"--loss-outside",$LossOutside.ToString($ci),"--loss-seed","$LossSeed")
}
# Keep partial output even if the simulator exits with a nonzero PDR status.
Save-Cgroup "cpu_before.txt"
$raw = & docker @prefix @cmd
$runExit = $LASTEXITCODE
Save-Cgroup "cpu_after_send.txt"
$raw | Set-Content -Encoding UTF8 (Join-Path $dir "simulator.json")
Save-Json ([ordered]@{simulator_exit=$runExit}) (Join-Path $dir "execution.json")
Start-Sleep -Seconds 15
Save-Cgroup "cpu_after_flush.txt"
$final = Read-Status
Save-Json $final (Join-Path $dir "edge_final.json")
if ($runExit -ne 0) { throw "Simulator failed ($runExit); inspect saved output in $dir" }
$result = ($raw -join [Environment]::NewLine | ConvertFrom-Json)
if ($Profiling -eq 1) {
    $rawProfile = Invoke-Compose @("exec","-T","edge","cat","/app/state/profile.json")
    $rawProfile | Set-Content -Encoding UTF8 (Join-Path $dir "edge_profile.json")
    $profile = ($rawProfile -join [Environment]::NewLine | ConvertFrom-Json)
    if (-not $profile.runs.PSObject.Properties[$result.run_id] -or $profile.overflow_calls -ne 0 -or $profile.report_errors -ne 0) {
        throw "Profile missing current run or has recording errors"
    }
}
$elapsed = [double]$result.stats_after.uptime_s - [double]$result.stats_before.uptime_s
$cpu = [double]$result.stats_after.cpu_s - [double]$result.stats_before.cpu_s
$summary = [ordered]@{
    run_id=$result.run_id; sent=$result.sent; received=$result.received; PDR=$result.PDR;
    offered_msg_s=$result.offered_msg_s; send_duration_s=$result.send_duration_s;
    processing_p95_ms=$result.stats_after.processing_p95_ms;
    sender_to_decision_p95_ms=$result.stats_after.sender_to_decision_p95_ms;
    cpu_interval_s=$cpu; interval_wall_s=$elapsed;
    cpu_mean_cores=$(if($elapsed -gt 0){$cpu/$elapsed}else{$null});
    final_peak_rss_kib=$final.peak_rss_kib_linux;
    final_backlog=$final.backlog; final_cloud=$final.cloud_available;
    final_cloud_rtt_ms=$final.cloud_rtt_ms; network_case=$NetworkCase;
    final_windows_edge=$final.windows_edge; final_windows_cloud=$final.windows_cloud;
    final_readings=$final.readings; final_zone_readings=$final.zone_readings;
    in_publish_bytes=$final.in_publish_bytes; up_publish_bytes=$final.up_publish_bytes;
    evidence_batches=$final.evidence_batches; evidence_readings=$final.evidence_readings;
    suspected_fire=$final.suspected_fire; sos_alert=$final.sos_alert;
    loss=$result.loss;
    final_total_delivery_fraction=$(if($result.loss -and $result.loss.generated -gt 0){[double]$final.readings/[double]$result.loss.generated}else{$null})
}
Save-Json $summary (Join-Path $dir "summary.json")
$summary | ConvertTo-Json
if ($result.sent -ne $result.received -or $final.readings -ne $result.sent -or
    (-not $constrained -and ($final.backlog -ne 0 -or -not $final.cloud_available)) -or
    ($Zones -eq 1 -and $final.zone_readings -ne $final.readings)) {
    throw "Acceptance failed; inspect $dir. Do not start another run until resolved."
}
if ($constrained) { Write-Host "Constrained endpoint recorded. Restore the link and capture recovery to backlog zero before another run." }
Write-Host "Experiment captured: $dir"
