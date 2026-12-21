<#  Installs the Claude Bridge CEP panel for Premiere Pro, for the current user only.
    1. Self-signs ..\panel with ZXPSignCmd.exe from $SigningDir (Adobe-CEP/CEP-Resources,
       ZXPSignCMD/4.1.3/x64). Premiere 26.5 (CEP 12.0.1) refuses unsigned panels: it ignores
       PlayerDebugMode and logs "Signature verification failed". The certificate and its password are
       created in $SigningDir on first use and stay there; never share them. The After Effects
       bridge's install.ps1 uses the same default folder, so one kit signs both panels.
    2. Copies the signed panel to %APPDATA%\Adobe\CEP\extensions\com.claude.premierebridge.
    Then restart Premiere (it finds new extensions only at start-up) and open
    Window > Extensions > Claude Bridge. Re-run after editing the panel: any edited file invalidates
    the signature. A changed host.jsx then only needs the panel's "Reload host"; index.html needs the
    panel closed and reopened.
    The bridge folder is not set here: the panel uses Documents\ClaudePremiereBridge until a bridge
    script calls ClaudeBridge.useFolder(path), which it remembers for this user.
#>
param(
    [string]$SigningDir = (Join-Path $HOME ".claude\cep-signing")   # same default as the After Effects bridge
)
$ErrorActionPreference = "Stop"

$src = Join-Path $PSScriptRoot "..\panel"
$dst = Join-Path $env:APPDATA "Adobe\CEP\extensions\com.claude.premierebridge"

function Mirror($from, $to) {
    robocopy $from $to /MIR /NFL /NDL /NJH /NJS /NP | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "robocopy $from -> $to failed with exit code $LASTEXITCODE" }
}

$zxpSign = Join-Path $SigningDir "ZXPSignCmd.exe"
if (-not (Test-Path $zxpSign)) {
    throw @"
No ZXPSignCmd.exe in $SigningDir; Premiere refuses unsigned CEP panels. Get Adobe's tool once:
  New-Item -ItemType Directory -Force "$SigningDir" | Out-Null
  Invoke-WebRequest https://raw.githubusercontent.com/Adobe-CEP/CEP-Resources/master/ZXPSignCMD/4.1.3/x64/ZXPSignCmd.exe -OutFile "$zxpSign"
then run this script again (or pass -SigningDir to use a folder that already has it).
"@
}
$cert = Join-Path $SigningDir "claude-bridge.p12"
$pwFile = Join-Path $SigningDir "claude-bridge.p12.password"
if (-not (Test-Path $cert)) {
    Set-Content -Path $pwFile -Value ([guid]::NewGuid().ToString("N")) -NoNewline -Encoding ASCII
    $out = & $zxpSign -selfSignedCert US NA "Claude Bridge" "Claude Bridge local signing" (Get-Content $pwFile -Raw) $cert -validityDays 3650
    if ($LASTEXITCODE -ne 0) { throw "ZXPSignCmd -selfSignedCert failed: $out" }
    "Created self-signed certificate $cert"
}
$stage = Join-Path $SigningDir "stage"
if (Test-Path $stage) { Remove-Item $stage -Recurse -Force }
New-Item -ItemType Directory -Path $stage | Out-Null
Mirror $src "$stage\panel"
$out = & $zxpSign -sign "$stage\panel" "$stage\panel.zxp" $cert (Get-Content $pwFile -Raw)
if ($LASTEXITCODE -ne 0) { throw "ZXPSignCmd -sign failed: $out" }
# a .zxp is a zip; Expand-Archive only accepts the .zip extension
Copy-Item "$stage\panel.zxp" "$stage\panel.zip"
Expand-Archive -Path "$stage\panel.zip" -DestinationPath "$stage\signed"
Mirror "$stage\signed" $dst
$out = & $zxpSign -verify $dst
"Signed panel installed to $dst ($out)"
exit 0
