[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$OutputDir,
    [string]$Browser = "C:\Program Files\Google\Chrome\Application\chrome.exe"
)
$ErrorActionPreference = 'Stop'
$Docs = Join-Path (Split-Path $PSScriptRoot -Parent) 'docs'
$Destination = [IO.Path]::GetFullPath($OutputDir)
[IO.Directory]::CreateDirectory($Destination) | Out-Null
$Stage = Join-Path $Destination ('render-' + [guid]::NewGuid().ToString('N'))
[IO.Directory]::CreateDirectory($Stage) | Out-Null
$Files = @(Get-ChildItem -LiteralPath $Docs -File | Where-Object Name -Match '^\d\d-.*\.md$' | Sort-Object Name)
if ($Files.Count -ne 6) { throw 'Esperados cinco manuais e um apêndice.' }
Copy-Item -LiteralPath (Join-Path $Docs 'diagrams') -Destination $Stage -Recurse
$Css = '@page { size:A4; margin:18mm; } body{font:11pt/1.5 Segoe UI,sans-serif;color:#182636} h1,h2,h3{color:#163959;break-after:avoid} h1{font-size:22pt} img{max-width:100%;max-height:170mm} pre,code{white-space:pre-wrap;overflow-wrap:anywhere} table{width:100%;border-collapse:collapse;font-size:9pt} td,th{border:1px solid #9faab3;padding:4px} tr{break-inside:avoid} blockquote{border-left:3px solid #59758a;margin:1em 0;padding-left:12px} a{color:#245680}'
foreach ($File in $Files) {
    $Raw = [IO.File]::ReadAllText($File.FullName) -replace '\{width=\d+%\}', ''
    $Html = (ConvertFrom-Markdown -InputObject $Raw).Html
    $Page = Join-Path $Stage ($File.BaseName + '.html')
    [IO.File]::WriteAllText($Page, "<!doctype html><html lang='pt-BR'><meta charset='utf-8'><title>$($File.BaseName)</title><style>$Css</style><body>$Html</body></html>")
    $Target = Join-Path $Stage ($File.BaseName + '.pdf')
    $Start = [Diagnostics.ProcessStartInfo]::new($Browser)
    $Start.UseShellExecute = $false
    $Start.CreateNoWindow = $true
    foreach ($Arg in @('--headless','--disable-gpu','--disable-extensions','--disable-background-networking','--no-pdf-header-footer',("--user-data-dir=" + (Join-Path $Stage 'profile')),("--print-to-pdf="+$Target),([uri]$Page).AbsoluteUri)) { $Start.ArgumentList.Add($Arg) }
    $Proc = [Diagnostics.Process]::Start($Start)
    if (-not $Proc.WaitForExit(90000)) { $Proc.Kill($true); throw 'Renderização expirou' }
    if ($Proc.ExitCode -ne 0 -or -not [IO.File]::Exists($Target)) {throw "Falha ao renderizar $($File.Name)"}
    Copy-Item -LiteralPath $Target -Destination (Join-Path $Destination ($File.BaseName+'.pdf')) -Force
}
