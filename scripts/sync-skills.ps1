<#
.SYNOPSIS
Audita o enlaza las skills del repo en los perfiles de Claude Code y Codex.
Envuelve scripts/link-user-skills.py.
.EXAMPLE
./scripts/sync-skills.ps1 -Audit -All
.EXAMPLE
./scripts/sync-skills.ps1 -All -Provider Codex -Junction -WhatIf
#>
[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [switch]$Audit,
    [switch]$All,
    [ValidateSet('Claude', 'Codex', 'All')]
    [string]$Provider = 'All',
    [string[]]$Plugin,
    [switch]$Remove,
    [switch]$Junction,
    [string]$ProfilePath,
    [string]$HomePath
)

$python = $null
foreach ($name in 'python', 'python3', 'py') {
    $command = Get-Command $name -CommandType Application -ErrorAction SilentlyContinue |
        Select-Object -First 1
    if (-not $command) { continue }
    # Descarta el alias de la tienda de Windows, que existe pero no ejecuta nada.
    & $command.Source -c 'import sys; sys.exit(sys.version_info < (3, 9))' *> $null
    if ($LASTEXITCODE -eq 0) { $python = $command.Source; break }
}
if (-not $python) {
    Write-Error 'No se encontro Python 3.9 o superior en PATH.'
    exit 2
}

$arguments = @('-B', (Join-Path $PSScriptRoot 'link-user-skills.py'), '--provider', $Provider.ToLower())
if ($All) { $arguments += '--all' }
foreach ($item in $Plugin) { $arguments += @('--plugin', $item) }
if ($Audit) { $arguments += '--audit' }
if ($Remove) { $arguments += '--remove' }
if ($Junction) { $arguments += '--junction' }
if ($ProfilePath) { $arguments += @('--profile', $ProfilePath) }
if ($HomePath) { $arguments += @('--home', $HomePath) }
# La auditoria nunca escribe, asi que -WhatIf no le agrega nada.
if ($WhatIfPreference -and -not $Audit) { $arguments += '--dry-run' }

& $python @arguments
exit $LASTEXITCODE
