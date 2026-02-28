Param(
    [int]$Port = 8000
)

$ErrorActionPreference = "Stop"

Write-Host "[1/3] Detecting primary IPv4 address..." -ForegroundColor Cyan
$ipCandidates = Get-NetIPAddress -AddressFamily IPv4 |
    Where-Object {
        $_.IPAddress -notlike "169.254*" -and
        $_.IPAddress -ne "127.0.0.1" -and
        $_.PrefixOrigin -ne "WellKnown"
    }

if (-not $ipCandidates) {
    throw "No suitable IPv4 address found. Check network adapter configuration."
}

$primaryIp = $ipCandidates |
    Sort-Object -Property InterfaceMetric, SkipAsSource |
    Select-Object -First 1 -ExpandProperty IPAddress

Write-Host "Primary server IP: $primaryIp" -ForegroundColor Green

Write-Host "[2/3] Ensuring inbound firewall rule for TCP $Port..." -ForegroundColor Cyan
$ruleName = "SmartPest-$Port"
$existingRule = Get-NetFirewallRule -DisplayName $ruleName -ErrorAction SilentlyContinue
if (-not $existingRule) {
    try {
        New-NetFirewallRule -DisplayName $ruleName -Direction Inbound -Protocol TCP -LocalPort $Port -Action Allow -ErrorAction Stop | Out-Null
        Write-Host "Firewall rule created: $ruleName" -ForegroundColor Green
    }
    catch {
        Write-Host "Could not create firewall rule (run PowerShell as Administrator): $ruleName" -ForegroundColor Yellow
    }
} else {
    Write-Host "Firewall rule already exists: $ruleName" -ForegroundColor Yellow
}

Write-Host "[3/3] Deployment values" -ForegroundColor Cyan
Write-Host "Server URL for edge devices: http://$primaryIp`:$Port" -ForegroundColor Green

Write-Host "\nUse this command to run cloud server:" -ForegroundColor Cyan
Write-Host "deployment/windows/start_server.ps1 -Host 0.0.0.0 -Port $Port" -ForegroundColor White
