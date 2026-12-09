param(
    [string] $DistributionWSL,
    [ValidateRange(60, 1800)]
    [int] $Delai = 240
)

$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    if ($DistributionWSL) {
        $moteur = 'wsl.exe'
        $prefixe = @('-d', $DistributionWSL, '--', 'docker')
    } else {
        if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
            throw 'Docker est introuvable. Demarrez Docker Desktop ou indiquez -DistributionWSL avec un moteur Docker accessible.'
        }
        $moteur = 'docker'
        $prefixe = @()
    }
    & $moteur @prefixe info --format '{{.OSType}}' | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw 'Le moteur Docker est indisponible. Demarrez-le puis relancez cette commande.'
    }
    $configuration = & $moteur @prefixe compose config --format json
    if ($LASTEXITCODE -ne 0) {
        throw 'La configuration Docker Compose est invalide.'
    }
    $services = ($configuration | Out-String | ConvertFrom-Json).services
    & $moteur @prefixe compose up -d --build --wait --wait-timeout $Delai
    if ($LASTEXITCODE -ne 0) {
        & $moteur @prefixe compose ps -a
        throw 'Demarrage incomplet. Consultez docker compose logs pour identifier le service en echec.'
    }
    $frontend = $services.frontend.ports[0].published
    $backend = $services.backend.ports[0].published
    $mailpit = $services.mailpit.ports[0].published
    Write-Host "Application http://localhost:$frontend/"
    Write-Host "API http://localhost:$backend/docs | Etat http://localhost:$backend/ready"
    Write-Host "Invitations locales http://localhost:$mailpit/"
} finally {
    Pop-Location
}
