# Instalação por usuário, sem privilégios de administrador. Não altera repositórios.
[CmdletBinding()]
param([string]$HomeDir = (Join-Path $env:USERPROFILE '.lafabrique'), [switch]$AddToPath, [string]$PythonExecutable)
$ErrorActionPreference = 'Stop'
$Root = Split-Path $PSScriptRoot -Parent
$Version = '6.0.0-dev.1'
$Destination = Join-Path $HomeDir "versions\$Version"
$Required = @('bin\lf.exe','scripts\store.py','scripts\local_db.py','scripts\intake.py','scripts\clickup_v5.py','scripts\backup.py','roles','skills','schemas','templates')
foreach ($Relative in $Required) { if (-not (Test-Path -LiteralPath (Join-Path $Root $Relative))) { throw "Pacote incompleto: $Relative" } }
$Python = if ($PythonExecutable) { Get-Command -Name $PythonExecutable -CommandType Application -ErrorAction Stop } else { Get-Command python -CommandType Application -ErrorAction SilentlyContinue }
if (-not $Python) { $Python = Get-Command python3 -ErrorAction SilentlyContinue }
if (-not $Python) { throw 'Instale Python 3.10+ por um canal aprovado antes de continuar.' }
& $Python.Source -S -c 'import sys,sqlite3; assert sys.version_info >= (3,10); print(sqlite3.sqlite_version)'
if ($LASTEXITCODE -ne 0) { throw 'Python/SQLite não funcional' }
if (Test-Path -LiteralPath $Destination) { throw "Versão já instalada: $Destination. Não sobrescrevo arquivos de uma release existente." }
$Stage = Join-Path $HomeDir ('staging-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Force -Path $Stage | Out-Null
try {
    foreach ($Name in @('bin','scripts','roles','skills','schemas','templates','prompts','docs','installer','README.md','RELEASE.md')) {
        $Path = Join-Path $Root $Name
        if (Test-Path -LiteralPath $Path) { Copy-Item -LiteralPath $Path -Destination $Stage -Recurse }
    }
    [IO.File]::WriteAllText((Join-Path $Stage 'python-runtime.txt'), $Python.Source)
    $env:LF_PACKAGE = $Stage
    $env:LF_HOME = $HomeDir
    & (Join-Path $Stage 'bin\lf.exe') version
    if ($LASTEXITCODE -ne 0) { throw 'Executável não iniciou' }
    New-Item -ItemType Directory -Force -Path (Split-Path $Destination -Parent),(Join-Path $HomeDir 'bin'),(Join-Path $HomeDir 'projects') | Out-Null
    Move-Item -LiteralPath $Stage -Destination $Destination
    Copy-Item -LiteralPath (Join-Path $Destination 'installer\lf.ps1') -Destination (Join-Path $HomeDir 'bin\lf.ps1') -Force
    $env:LF_PACKAGE = $Destination
    if ($AddToPath) {
        $UserPath = [Environment]::GetEnvironmentVariable('Path','User')
        $Bin = Join-Path $HomeDir 'bin'
        if (($UserPath -split ';') -notcontains $Bin) { [Environment]::SetEnvironmentVariable('Path', (($UserPath.TrimEnd(';')+';'+$Bin).TrimStart(';')), 'User') }
        if (($env:Path -split ';') -notcontains $Bin) { $env:Path += ';'+$Bin }
    }
    Write-Host "La Fabrique $Version instalada em $Destination. Integrações reais ainda precisam de validação."
    & (Join-Path $Destination 'bin\lf.exe') doctor
} finally {
    if (Test-Path -LiteralPath $Stage) { Write-Warning "Staging preservado para diagnóstico: $Stage" }
}
