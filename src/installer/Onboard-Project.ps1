[CmdletBinding()]
param([string]$Project='intranet',[string]$HomeDir=(Join-Path $env:USERPROFILE '.lafabrique'))
$ErrorActionPreference='Stop'
if ($Project -notmatch '^[A-Za-z0-9][A-Za-z0-9_-]{0,100}$') { throw 'ID inválido' }
$Version='6.0.0-dev.1'; $env:LF_HOME=$HomeDir; $env:LF_PACKAGE=Join-Path $HomeDir "versions\$Version"
$RuntimeFile = Join-Path $env:LF_PACKAGE 'python-runtime.txt'
if (Test-Path -LiteralPath $RuntimeFile) { $env:LF_PYTHON = [IO.File]::ReadAllText($RuntimeFile) }
$Lf=Join-Path $env:LF_PACKAGE 'bin\lf.exe'; $Config=Join-Path $HomeDir "projects\$Project\project.json"
if (-not (Test-Path -LiteralPath $Config)) { & $Lf project init --project $Project; if($LASTEXITCODE -ne 0){throw 'Init falhou'} }
$C=Get-Content -LiteralPath $Config -Raw | ConvertFrom-Json
$Provider=Read-Host 'Origem (clickup/jira)'
if($Provider -eq 'clickup') { $C.intake=[pscustomobject]@{provider='clickup';workspace_id=(Read-Host 'Workspace ID');assignee_id=(Read-Host 'Assignee ID numérico');status='EM PROGRESSO'} }
elseif($Provider -eq 'jira') { $C.intake=[pscustomobject]@{provider='jira';site=(Read-Host 'URL do site Jira Cloud');jql=(Read-Host 'JQL de demandas elegíveis')} }
else { throw 'Origem inválida' }
$Repos=[ordered]@{}
while($true){
  $Alias=Read-Host 'Alias do repo (frontend/backend/app; vazio encerra)'; if(-not $Alias){break}
  if($Alias -notmatch '^[A-Za-z0-9][A-Za-z0-9_-]{0,100}$'){throw 'Alias inválido'}
  $Path=Read-Host 'Caminho absoluto do checkout Git'; $Path=(Resolve-Path -LiteralPath $Path).Path
  $Top=(& git -C $Path rev-parse --show-toplevel); if($LASTEXITCODE -ne 0){throw 'Não é checkout Git'}
  $Base=Read-Host 'Branch base (main ou outra confirmada)'; $Remote=Read-Host 'Nome do remoto (ex.: origin; vazio para testes locais)'; $GitHub=Read-Host 'GitHub owner/repo (vazio se não configurado)'
  $Repos[$Alias]=[ordered]@{path=$Top;base_branch=$Base;remote=$Remote;github=$GitHub}
}
$C.repositories=$Repos; $C.live_enabled=$false; $C.maestri.verified=$false; $C.environment_verified=$false; $C.allow_remote_publication=$false; $C.allow_remote_delete=$false
# Salva UTF-8 sem BOM, compatível com Go.
[IO.File]::WriteAllText($Config,($C|ConvertTo-Json -Depth 30),(New-Object Text.UTF8Encoding($false)))
Write-Host "Configuração inicial: $Config. Configure suítes unit/fixture após revisar a segurança. Não há acesso a banco nesta etapa."
& $Lf doctor --project $Project
