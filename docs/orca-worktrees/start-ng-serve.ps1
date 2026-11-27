param(
  [Parameter(Mandatory = $true)][string]$WorktreePath,
  [Parameter(Mandatory = $true)][int]$Port,
  [Parameter(Mandatory = $true)][string]$LogPath
)

$logDir = Split-Path $LogPath
New-Item -ItemType Directory -Force -Path $logDir | Out-Null

# Redirecionamento feito pelo próprio cmd.exe (">...2>&1" dentro de UM único argumento), não pelos
# parâmetros -RedirectStandardOutput/-RedirectStandardError do Start-Process: esses dois fazem o
# PowerShell esperar o processo filho terminar antes de retornar — inaceitável para um dev server
# que roda indefinidamente (travaria o hook de setup para sempre).
# "ng serve" direto pula o lifecycle "prestart" do npm (node scripts/set-version.js), que gera
# src/app/version.ts — sem isso o build quebra com "Cannot find module '../../version'". Chamamos
# o gerador explicitamente antes, em vez de depender do "npm start" (mais previsível de debugar).
$inner = "node scripts/set-version.js && npx ng serve --port $Port --proxy-config proxy.conf.json > `"$LogPath`" 2>&1"

$proc = Start-Process -FilePath "cmd.exe" `
  -ArgumentList @("/c", $inner) `
  -WorkingDirectory $WorktreePath `
  -WindowStyle Hidden `
  -PassThru

Write-Output $proc.Id
