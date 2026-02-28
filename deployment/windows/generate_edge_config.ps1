Param(
    [string]$DeviceId = "edge-pi-vm-001",
    [string]$Location = "Farm Block A",
    [int]$Port = 8000,
    [string]$OutputPath = "edge_device_linux\config.generated.yaml"
)

$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot | Split-Path -Parent
Set-Location $projectRoot

$ipCandidates = Get-NetIPAddress -AddressFamily IPv4 |
    Where-Object {
        $_.IPAddress -notlike "169.254*" -and
        $_.IPAddress -ne "127.0.0.1" -and
        $_.PrefixOrigin -ne "WellKnown"
    }

if (-not $ipCandidates) {
    throw "No suitable IPv4 address found."
}

$primaryIp = $ipCandidates |
    Sort-Object -Property InterfaceMetric, SkipAsSource |
    Select-Object -First 1 -ExpandProperty IPAddress

$yaml = @"
device_id: "$DeviceId"
location: "$Location"
server_url: "http://$primaryIp`:$Port"
capture_interval_sec: 5
retry_interval_sec: 8
model_path: "edge_device_linux/model/model.tflite"
labels_path: "edge_device_linux/infer/pest_labels.txt"
local_storage_path: "edge_device_linux/storage/fallback.db"
local_log_path: "edge_device_linux/storage/local_detections.jsonl"
heartbeat_interval_sec: 15
model_input_width: 224
model_input_height: 224
reset_interval_sec: 300
request_timeout_sec: 5
"@

$outFile = Join-Path $projectRoot $OutputPath
$outDir = Split-Path -Parent $outFile
if (-not (Test-Path $outDir)) {
    New-Item -ItemType Directory -Path $outDir -Force | Out-Null
}

Set-Content -Path $outFile -Value $yaml -Encoding UTF8
Write-Host "Generated edge config: $outFile" -ForegroundColor Green
Write-Host "server_url -> http://$primaryIp`:$Port" -ForegroundColor Green
