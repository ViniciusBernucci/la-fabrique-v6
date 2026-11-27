# Launcher versionado. Não executa configurações como código.
$ErrorActionPreference = 'Stop'
$HomeDir = Split-Path $PSScriptRoot -Parent
$Project = 'intranet'
for ($i=0; $i -lt $args.Count; $i++) { if ($args[$i] -eq '--project' -and $i+1 -lt $args.Count) { $Project = $args[$i+1] } }
if ($Project -notmatch '^[A-Za-z0-9][A-Za-z0-9_-]{0,100}$') { throw 'ID inválido' }
$ConfigPath = Join-Path $HomeDir "projects\$Project\project.json"
$Version = '6.0.0-dev.1'
if (Test-Path -LiteralPath $ConfigPath) { $Version = (Get-Content -LiteralPath $ConfigPath -Raw | ConvertFrom-Json).factory_version }
if ($Version -notmatch '^\d+\.\d+\.\d+(?:-[A-Za-z0-9.-]+)?$') { throw 'Versão inválida' }
$env:LF_HOME = $HomeDir
$env:LF_PACKAGE = Join-Path $HomeDir "versions\$Version"
$RuntimeFile = Join-Path $env:LF_PACKAGE 'python-runtime.txt'
if (Test-Path -LiteralPath $RuntimeFile) { $env:LF_PYTHON = [IO.File]::ReadAllText($RuntimeFile) }
$Exe = Join-Path $env:LF_PACKAGE 'bin\lf.exe'
if (-not (Test-Path -LiteralPath $Exe)) { throw 'Release do projeto não está instalada.' }
& $Exe @args
exit $LASTEXITCODE
