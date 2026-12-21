<#  Builds the download zip for the Claude Bridge for After Effects.
    1. Runs install.ps1, which signs ..\panel with the kit in $SigningDir. It also installs the
       signed panel on this machine, so what you ship is what you run.
    2. Stages "Claude Bridge for After Effects\": README.md (this skill's README, links adjusted),
       the panel screenshot, com.claude.aebridge\ (signed) and aftereffects-bridge\ (the skill,
       without caches and logs).
    3. Zips it with forward-slash entry names (Compress-Archive in Windows PowerShell 5.1 writes
       backslashes, which break on a Mac) to $OutDir\Claude-Bridge-for-After-Effects-<version>.zip,
       <version> from panel\CSXS\manifest.xml.
    The zip holds the signed panel and the certificate's public part only; the signing kit
    ($SigningDir: certificate, password, ZXPSignCmd) never goes into it.
#>
param(
    [string]$SigningDir = (Join-Path $HOME ".claude\cep-signing"),
    [string]$OutDir = (Get-Location).Path
)
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.IO.Compression, System.IO.Compression.FileSystem

$skill = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$repo = (Resolve-Path (Join-Path $skill "..\..")).Path
$version = ([xml](Get-Content (Join-Path $skill "panel\CSXS\manifest.xml") -Raw)).ExtensionManifest.ExtensionBundleVersion
$tmp = Join-Path ([IO.Path]::GetTempPath()) ("claude-bridge-release-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $tmp | Out-Null
$tmp = (Get-Item $tmp).FullName
$top = Join-Path $tmp "Claude Bridge for After Effects"
New-Item -ItemType Directory -Path $top | Out-Null

try {
    & (Join-Path $PSScriptRoot "install.ps1") -SigningDir $SigningDir -ShareTo (Join-Path $top "com.claude.aebridge")
    if ($LASTEXITCODE) { throw "install.ps1 failed with exit code $LASTEXITCODE" }

    robocopy $skill (Join-Path $top "aftereffects-bridge") /E /XD __pycache__ .git /XF *.pyc .DS_Store NotchLC-log.txt README.md /NFL /NDL /NJH /NJS /NP | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "robocopy of the skill failed with exit code $LASTEXITCODE" }

    # The README sits at the top of the zip, so its links into the skill folder gain a prefix.
    $readme = [IO.File]::ReadAllText((Join-Path $skill "README.md"))
    $readme = $readme.Replace("../../docs/images/ae-bridge-panel.png", "ae-bridge-panel.png")
    $readme = $readme.Replace("](SKILL.md)", "](aftereffects-bridge/SKILL.md)").Replace("](panel)", "](aftereffects-bridge/panel)")
    $readme = $readme.Replace("](scripts/", "](aftereffects-bridge/scripts/")
    [IO.File]::WriteAllText((Join-Path $top "README.md"), $readme, (New-Object Text.UTF8Encoding $false))
    Copy-Item (Join-Path $repo "docs\images\ae-bridge-panel.png") $top

    New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
    $zipPath = Join-Path (Resolve-Path $OutDir).Path "Claude-Bridge-for-After-Effects-$version.zip"
    if (Test-Path $zipPath) { Remove-Item $zipPath }
    $zip = [IO.Compression.ZipFile]::Open($zipPath, "Create")
    try {
        Get-ChildItem $tmp -Recurse -File | Sort-Object FullName | ForEach-Object {
            $entry = $_.FullName.Substring($tmp.Length + 1).Replace("\", "/")
            [void][IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $_.FullName, $entry, "Optimal")
        }
    } finally { $zip.Dispose() }
    "Release zip: $zipPath ($([math]::Round((Get-Item $zipPath).Length / 1KB, 1)) KB)"
} finally {
    Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
}
exit 0
