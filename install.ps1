
$ErrorActionPreference = "Stop"

$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectDir

Write-Host "======================================"
Write-Host "  Instalator robota humanoidalnego"
Write-Host "  Windows"
Write-Host "======================================"

# Sprawdzenie requirements.txt.
if (-not (Test-Path "requirements.txt")) {
    throw "Brak requirements.txt."
}

# Wykrywanie Pythona.
$PythonCommand = $null
$PythonPrefix = @()

if (Get-Command py -ErrorAction SilentlyContinue) {
    $PythonCommand = "py"
    $PythonPrefix = @("-3")
}
elseif (Get-Command python -ErrorAction SilentlyContinue) {
    $PythonCommand = "python"
}
else {
    throw "Nie znaleziono Pythona. Zainstaluj Python 3."
}

Write-Host "[1/5] Sprawdzanie Pythona..."

& $PythonCommand @PythonPrefix --version

if ($LASTEXITCODE -ne 0) {
    throw "Nie można uruchomić Pythona."
}

# Tworzenie środowiska wirtualnego.
Write-Host "[2/5] Tworzenie środowiska Python..."

if (-not (Test-Path ".venv")) {
    & $PythonCommand @PythonPrefix -m venv .venv

    if ($LASTEXITCODE -ne 0) {
        throw "Nie udało się utworzyć środowiska."
    }
}

$VenvPython = Join-Path $ProjectDir ".venv\Scripts\python.exe"

if (-not (Test-Path $VenvPython)) {
    throw "Nie znaleziono interpretera w .venv."
}

# Aktualizacja pip.
Write-Host "[3/5] Aktualizacja pip..."

& $VenvPython -m pip install --upgrade pip setuptools wheel

if ($LASTEXITCODE -ne 0) {
    throw "Nie udało się zaktualizować pip."
}

# Instalacja zależności.
Write-Host "[4/5] Instalowanie bibliotek..."

& $VenvPython -m pip install -r requirements.txt

if ($LASTEXITCODE -ne 0) {
    throw "Instalacja bibliotek nie powiodła się."
}

# Kontrola instalacji.
Write-Host "[5/5] Sprawdzanie bibliotek..."

$CheckCode = @'
import importlib

modules = {
    "google.genai": "Gemini API",
    "bleak": "Bluetooth BLE",
    "speech_recognition": "Speech Recognition",
    "pyaudio": "Mikrofon",
    "pyttsx3": "Text To Speech",
}

failed = []

for module, description in modules.items():
    try:
        importlib.import_module(module)
        print(f"[OK] {description}")
    except Exception as error:
        print(f"[BŁĄD] {description}: {error}")
        failed.append(module)

if failed:
    raise SystemExit("Brakujące biblioteki: " + ", ".join(failed))

print("Wszystkie biblioteki są dostępne.")
'@

& $VenvPython -c $CheckCode

if ($LASTEXITCODE -ne 0) {
    throw "Kontrola bibliotek nie powiodła się."
}

Write-Host ""
Write-Host "======================================"
Write-Host " Instalacja zakończona."
Write-Host "======================================"
Write-Host ""
Write-Host "Uruchomienie symulatora:"
Write-Host ".\.venv\Scripts\python.exe -m examples.chat_simulation"
Write-Host ""
Write-Host "Uruchomienie robota:"
Write-Host ".\.venv\Scripts\python.exe start_robot.py"
