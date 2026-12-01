param([string]$Version = "0.1.1")
$ErrorActionPreference = "Stop"
if (-not [Environment]::Is64BitProcess -or $env:OS -ne "Windows_NT") { throw "Build requires Windows x64 Python" }
if ($Version -notmatch '^\d+\.\d+\.\d+$') { throw "Invalid version" }
$project = Split-Path -Parent $PSScriptRoot
Push-Location $project
$original = Get-Content visualclick/__init__.py -Raw
try {
    [IO.File]::WriteAllText((Join-Path $project 'visualclick/__init__.py'), ($original -replace '__version__ = "[^"]+"', "__version__ = `"$Version`""))
    python -m PyInstaller --noconfirm --clean --windowed --name VisualClick --paths "$project" --manifest "$PSScriptRoot/app.manifest" --hidden-import visualclick.updates --distpath dist --workpath build/pyinstaller --specpath build packaging/launcher.py
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }
    Copy-Item README.md,README.en.md,LICENSE,THIRD_PARTY_NOTICES.md -Destination dist/VisualClick
    Copy-Item docs -Destination dist/VisualClick -Recurse -Force
    [IO.File]::WriteAllText((Join-Path $project 'dist/VisualClick/VERSION.txt'), $Version)
    python tools/collect_licenses.py
    if ($LASTEXITCODE -ne 0) { throw "License collection failed" }
    $compiler = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
    if (-not (Test-Path $compiler)) { throw "Install Inno Setup 6 from its trusted publisher before building" }
    & $compiler "/DAppVersion=$Version" packaging/VisualClick.iss
    if ($LASTEXITCODE -ne 0) { throw "Installer compile failed" }
    $installer = "artifacts/VisualClick-OpenSource-$Version-windows-x64-setup.exe"
    $hash = (Get-FileHash $installer -Algorithm SHA256).Hash.ToLower()
    "$hash  $(Split-Path -Leaf $installer)" | Set-Content "$installer.sha256" -Encoding ascii
} finally {
    [IO.File]::WriteAllText((Join-Path $project 'visualclick/__init__.py'), $original)
    Pop-Location
}
