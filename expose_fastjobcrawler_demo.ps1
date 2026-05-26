param(
    [string]$ProjectDir = "C:\PERSO\FASTJOBCRAWLER",
    [string]$LocalHostName = "127.0.0.1",
    [int]$LocalPort = 8420,
    [switch]$NoStartServer
)

$ErrorActionPreference = "Stop"

function Write-Step {
    param([string]$Message)
    Write-Host ""
    Write-Host "=== $Message ===" -ForegroundColor Cyan
}

function Write-Ok {
    param([string]$Message)
    Write-Host "[OK] $Message" -ForegroundColor Green
}

function Write-Warn {
    param([string]$Message)
    Write-Host "[WARN] $Message" -ForegroundColor Yellow
}

function Refresh-Path {
    $machinePath = [Environment]::GetEnvironmentVariable("Path", "Machine")
    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    $env:Path = "$machinePath;$userPath"
}

function Get-CloudflaredPath {
    $cmd = Get-Command cloudflared.exe -ErrorAction SilentlyContinue
    if ($cmd) {
        return $cmd.Source
    }

    $knownPaths = @(
        "C:\Program Files (x86)\cloudflared\cloudflared.exe",
        "C:\Program Files\cloudflared\cloudflared.exe"
    )

    foreach ($path in $knownPaths) {
        if (Test-Path $path) {
            return $path
        }
    }

    return $null
}

function Ensure-Cloudflared {
    Write-Step "Verification de cloudflared"

    $existingPath = Get-CloudflaredPath
    if ($existingPath) {
        Write-Ok "cloudflared trouve : $existingPath"
        return $existingPath
    }

    Write-Warn "cloudflared n'est pas installe. Installation via winget..."

    $winget = Get-Command winget.exe -ErrorAction SilentlyContinue
    if (-not $winget) {
        throw "winget est introuvable. Installe cloudflared manuellement, puis relance ce script."
    }

    winget install `
        --id Cloudflare.cloudflared `
        -e `
        --accept-package-agreements `
        --accept-source-agreements | Out-Host

    Refresh-Path

    $installedPath = Get-CloudflaredPath
    if (-not $installedPath) {
        throw "cloudflared semble installe, mais il est introuvable. Ferme puis rouvre PowerShell ou VS Code, puis relance le script."
    }

    Write-Ok "cloudflared installe : $installedPath"
    return $installedPath
}

function Test-AppUrl {
    param([string]$Url)

    try {
        $response = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 3
        return ($response.StatusCode -ge 200 -and $response.StatusCode -lt 500)
    }
    catch {
        return $false
    }
}

function Start-FastJobCrawlerServer {
    param(
        [string]$ProjectDir,
        [string]$AppUrl
    )

    Write-Step "Verification du serveur FastJobCrawler"

    $healthUrl = "$AppUrl/api/v1/health"
    $demoUrl = "$AppUrl/demo.html"

    if ((Test-AppUrl $healthUrl) -or (Test-AppUrl $demoUrl) -or (Test-AppUrl $AppUrl)) {
        Write-Ok "FastJobCrawler repond deja sur $AppUrl"
        return
    }

    if ($NoStartServer) {
        throw "FastJobCrawler ne repond pas sur $AppUrl et -NoStartServer est active."
    }

    if (-not (Test-Path $ProjectDir)) {
        throw "Dossier projet introuvable : $ProjectDir"
    }

    Write-Warn "FastJobCrawler ne repond pas encore. Lancement de python dev.py serve..."

    $serveCommand = @"
cd "$ProjectDir"
if (Test-Path ".\.venv\Scripts\Activate.ps1") {
    . .\.venv\Scripts\Activate.ps1
}
python dev.py serve
"@

    Start-Process powershell.exe -ArgumentList @(
        "-NoExit",
        "-ExecutionPolicy", "Bypass",
        "-Command", $serveCommand
    )

    Write-Host "Attente du demarrage serveur..."

    for ($i = 1; $i -le 45; $i++) {
        Start-Sleep -Seconds 1

        if ((Test-AppUrl $healthUrl) -or (Test-AppUrl $demoUrl) -or (Test-AppUrl $AppUrl)) {
            Write-Host ""
            Write-Ok "FastJobCrawler repond sur $AppUrl"
            return
        }

        Write-Host "." -NoNewline
    }

    Write-Host ""
    throw "Le serveur ne repond toujours pas sur $AppUrl. Regarde la fenetre PowerShell ouverte par le script."
}

$AppUrl = "http://${LocalHostName}:$LocalPort"

Write-Step "FASTJOBCRAWLER DEMO PUBLIC TUNNEL"
Write-Host "Projet : $ProjectDir"
Write-Host "App locale : $AppUrl"
Write-Host "Objectif : creer une URL publique temporaire HTTPS pour la demo"

$CloudflaredPath = Ensure-Cloudflared

Start-FastJobCrawlerServer -ProjectDir $ProjectDir -AppUrl $AppUrl

Write-Step "Lancement du tunnel public"
Write-Host "Dans les logs ci-dessous, copie l'URL en :" -ForegroundColor White
Write-Host "https://quelque-chose.trycloudflare.com" -ForegroundColor Green
Write-Host ""
Write-Warn "Garde cette fenetre ouverte pendant toute la demo."
Write-Warn "Ctrl+C coupe le tunnel."
Write-Warn "Evite d'uploader un vrai CV sensible sur une URL publique temporaire."
Write-Host ""

& "$CloudflaredPath" tunnel --url "$AppUrl"