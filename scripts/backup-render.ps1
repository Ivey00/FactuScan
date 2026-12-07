param([string]$OutputDirectory = (Join-Path $PSScriptRoot '..\backups'))

$ErrorActionPreference = 'Stop'
if (-not $env:RENDER_DATABASE_URL) {
    throw 'Set RENDER_DATABASE_URL to the external database URL from Render. Do not save it in Git.'
}
$backupDirectory = [System.IO.Path]::GetFullPath($OutputDirectory)
New-Item -ItemType Directory -Force -Path $backupDirectory | Out-Null
$backupName = 'factuscan-' + (Get-Date).ToUniversalTime().ToString('yyyyMMdd-HHmmss') + '.dump'
$dumpCommand = 'pg_dump "$RENDER_DATABASE_URL" --no-owner --no-acl --format=custom --file=/backups/' + $backupName
& docker run --rm --env RENDER_DATABASE_URL --env PGSSLMODE=require --volume "${backupDirectory}:/backups" postgres:16 sh -c $dumpCommand
if ($LASTEXITCODE -ne 0) { throw 'Backup failed. Check the Render database external-connection allow list and credentials.' }
Write-Host ('Backup saved: ' + (Join-Path $backupDirectory $backupName))
Write-Host 'This contains account data and private invoice originals. Store it securely outside Git.'
