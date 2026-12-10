param([int]$Puerto = 8765)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
foreach ($programa in @('ffmpeg', 'ffprobe')) {
    if (-not (Get-Command $programa -ErrorAction SilentlyContinue)) {
        throw "Falta $programa. Instala FFmpeg, añade ffmpeg y ffprobe al PATH y abre otra terminal."
    }
}
$pythonMvp = Join-Path $PSScriptRoot '.venv-mvp\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $pythonMvp)) {
    if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
        throw 'Instala Python 3.13 con su launcher py antes de arrancar la demo.'
    }
    & py -3.13 -m venv .venv-mvp
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo crear el entorno con Python 3.13.' }
}
& $pythonMvp -m pip install --disable-pip-version-check -r requirements-mvp.txt
if ($LASTEXITCODE -ne 0) { throw 'No se pudieron instalar las dependencias. Revisa la conexión y requirements-mvp.txt.' }
& $pythonMvp scripts/iniciar_mvp.py --puerto $Puerto
if ($LASTEXITCODE -ne 0) { throw 'MixCheck no pudo arrancar. Revisa el mensaje anterior.' }
