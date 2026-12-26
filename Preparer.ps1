param([switch]$AvecRegard)
$ErrorActionPreference = 'Stop'
function Install-GhostDeskModel([string]$Name, [string]$Hash) {
    $destination = Join-Path $PWD.Path "$Name.task"
    if (Test-Path -LiteralPath $destination) {
        if ((Get-FileHash -LiteralPath $destination -Algorithm SHA256).Hash -ne $Hash) {
            throw "Version inattendue pour $destination. Conservez une copie puis retirez ce fichier avant de recommencer."
        }
        Write-Host "$Name OK"
        return
    }
    $tmp = [System.IO.Path]::GetTempFileName()
    try {
        $url = "https://storage.googleapis.com/mediapipe-models/$Name/$Name/float16/1/$Name.task"
        Invoke-WebRequest -Uri $url -OutFile $tmp -UseBasicParsing
        if ((Get-FileHash -LiteralPath $tmp -Algorithm SHA256).Hash -ne $Hash) {
            throw "Verification du modele impossible : $Name"
        }
        [System.IO.File]::Copy($tmp, $destination, $false)
    } finally {
        Remove-Item -LiteralPath $tmp -ErrorAction SilentlyContinue
    }
}
Push-Location (Join-Path $PSScriptRoot 'demos\gesture-mouse')
try {
    uv sync --locked --python 3.11
    if ($LASTEXITCODE -ne 0) { throw "Echec uv sync" }
    Install-GhostDeskModel 'hand_landmarker' 'FBC2A30080C3C557093B5DDFC334698132EB341044CCEE322CCF8BCF3607CDE1'
    if ($AvecRegard) {
        Install-GhostDeskModel 'face_landmarker' '64184E229B263107BC2B804C6625DB1341FF2BB731874B0BCC2FE6544E0BC9FF'
    }
    uv run --locked --python 3.11 python tap_pilot.py --smoke-test
    if ($LASTEXITCODE -ne 0) { throw "Echec du test MediaPipe" }
    uv run --locked --python 3.11 python -m unittest discover -q
    if ($LASTEXITCODE -ne 0) { throw "Echec des tests" }
    Write-Host "Pret. Ouvrez Presentation.cmd."
} finally {
    Pop-Location
}
