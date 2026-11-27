# Explicit opt-in. Observer dev.1 é somente consulta, não remove recursos.
[CmdletBinding()]
param([Parameter(Mandatory)][string]$Project,[string]$HomeDir=(Join-Path $env:USERPROFILE '.lafabrique'))
$ErrorActionPreference='Stop'
if ($Project -notmatch '^[A-Za-z0-9][A-Za-z0-9_-]{0,100}$'){throw 'ID inválido'}
$Cfg=Get-Content -LiteralPath (Join-Path $HomeDir "projects\$Project\project.json") -Raw|ConvertFrom-Json
$Version=$Cfg.factory_version
if ($Version -notmatch '^\d+\.\d+\.\d+(?:-[A-Za-z0-9.-]+)?$'){throw 'Versão inválida'}
$Exe=Join-Path $HomeDir "versions\$Version\bin\lf.exe"; if(-not(Test-Path -LiteralPath $Exe)){throw 'Executável ausente'}
# Run with a launcher that resolves the installed package, scoped to current logged-on user.
$Launcher=Join-Path $HomeDir 'bin\lf.ps1'
$Args='-NoProfile -File "'+$Launcher+'" observer --project '+$Project
$Action=New-ScheduledTaskAction -Execute 'powershell.exe' -Argument $Args
$Trigger=New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(2) -RepetitionInterval (New-TimeSpan -Hours 1) -RepetitionDuration (New-TimeSpan -Days 3650)
$Settings=New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 20)
Register-ScheduledTask -TaskName "LaFabrique-Observer-$Project" -Action $Action -Trigger $Trigger -Settings $Settings -Description 'Consulta local de PRs La Fabrique; sem limpeza dev.1' -User ([System.Security.Principal.WindowsIdentity]::GetCurrent().Name)
