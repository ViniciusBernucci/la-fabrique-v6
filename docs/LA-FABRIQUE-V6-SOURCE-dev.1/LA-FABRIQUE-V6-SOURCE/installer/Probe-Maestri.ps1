# Somente leitura. Execute dentro do terminal LF Maestro no workspace correto.
[CmdletBinding()]
param([string]$OutDir=(Join-Path $env:USERPROFILE '.lafabrique\diagnostics\maestri'))
$ErrorActionPreference='Stop'
$M=Get-Command maestri -ErrorAction Stop
New-Item -ItemType Directory -Force -Path $OutDir|Out-Null
& $M.Source --help 2>&1 | Out-File -Encoding utf8 (Join-Path $OutDir 'help.txt')
foreach($Sub in @('ask','recruit','note','portal','floor')){try {& $M.Source $Sub --help 2>&1|Out-File -Encoding utf8 (Join-Path $OutDir ($Sub+'-help.txt'))}catch{Write-Warning "Não foi possível consultar $Sub"}}
Write-Host "Saídas para auditoria: $OutDir. Revise antes de compartilhar; não altera flag de verificação."
