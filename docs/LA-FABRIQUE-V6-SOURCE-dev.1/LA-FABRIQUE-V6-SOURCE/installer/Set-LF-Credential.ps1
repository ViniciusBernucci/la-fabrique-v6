# Windows DPAPI: cifra por usuário, não hash. O consumo pelo runner de login ainda é pendente.
[CmdletBinding()]
param([Parameter(Mandatory)][string]$Project,[string]$Profile='default',[string]$HomeDir=(Join-Path $env:USERPROFILE '.lafabrique'))
$ErrorActionPreference='Stop'
if ($Project -notmatch '^[A-Za-z0-9][A-Za-z0-9_-]{0,100}$' -or $Profile -notmatch '^[A-Za-z0-9][A-Za-z0-9_-]{0,100}$'){throw 'Identificador inválido'}
if(-not (Test-Path -LiteralPath (Join-Path $HomeDir "projects\$Project\project.json"))){throw 'Projeto não configurado'}
$Dir=Join-Path $HomeDir "projects\$Project\credentials"; New-Item -ItemType Directory -Force -Path $Dir|Out-Null
$User=Read-Host 'Usuário de teste' -AsSecureString; $Password=Read-Host 'Senha de teste' -AsSecureString
$Data=[ordered]@{schema_version=1;provider='windows-dpapi-current-user';username_cipher=($User|ConvertFrom-SecureString);password_cipher=($Password|ConvertFrom-SecureString)}
$Target=Join-Path $Dir "$Profile.json"; [IO.File]::WriteAllText($Target,($Data|ConvertTo-Json),(New-Object Text.UTF8Encoding($false)))
Write-Host 'Credencial cifrada localmente para este usuário Windows. Não compartilhe nem versione o arquivo.'
