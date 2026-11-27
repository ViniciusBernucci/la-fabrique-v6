# Safe deactivation: does not delete any project, cache, worktree, logs or credentials.
[CmdletBinding(SupportsShouldProcess)]
param([string]$HomeDir=(Join-Path $env:USERPROFILE '.lafabrique'))
$ErrorActionPreference='Stop'
$Tasks=Get-ScheduledTask -TaskName 'LaFabrique-Observer-*' -ErrorAction SilentlyContinue
foreach($T in $Tasks){if($PSCmdlet.ShouldProcess($T.TaskName,'Disable scheduled task')){Disable-ScheduledTask -TaskName $T.TaskName|Out-Null}}
$Bin=Join-Path $HomeDir 'bin'; $Old=[Environment]::GetEnvironmentVariable('Path','User'); $New=(($Old -split ';')|Where-Object{$_ -and $_ -ne $Bin}) -join ';'
if($PSCmdlet.ShouldProcess('PATH do usuário','Retirar launcher La Fabrique')){[Environment]::SetEnvironmentVariable('Path',$New,'User')}
Write-Host 'Desativação concluída. Dados, releases, worktrees e repositórios preservados; remova manualmente somente após auditoria.'
