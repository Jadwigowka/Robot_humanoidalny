
#!/usr/bin/env bash
set -Eeuo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

echo "======================================"
echo "  Instalator robota humanoidalnego"
echo "  Linux"
echo "======================================"

# Sprawdzenie pliku zależności.
if [[ ! -f requirements.txt ]]; then
    echo "BŁĄD: Brak requirements.txt."
    exit 1
fi

# Wykrywanie Pythona.
PYTHON=""

for candidate in python3.12 python3.11 python3; do
    if command -v "$candidate" >/dev/null 2>&1; then
        PYTHON="$candidate"
        break
    fi
done

if [[ -z "$PYTHON" ]]; then
    echo "BŁĄD: Nie znaleziono Pythona 3."
    echo "Zainstaluj Python 3.11 lub nowszy."
    exit 1
fi

echo "[1/5] Python:"
"$PYTHON" --version

# Zależności systemowe.
echo "[2/5] Instalowanie zależności systemowych..."

if command -v apt-get >/dev/null 2>&1; then

    if [[ "$EUID" -eq 0 ]]; then
        SUDO=""
    elif command -v sudo >/dev/null 2>&1; then
        SUDO="sudo"
    else
        echo "BŁĄD: Potrzebne jest sudo."
        exit 1
    fi

    $SUDO apt-get update
    $SUDO apt-get install -y \
        python3-venv \
        python3-dev \
        portaudio19-dev \
        libportaudio2 \
        espeak-ng \
        libespeak1

elif command -v dnf >/dev/null 2>&1; then

    sudo dnf install -y \
        python3-devel \
        portaudio-devel \
        espeak-ng

elif command -v pacman >/dev/null 2>&1; then

    sudo pacman -Sy --needed \
        python \
        python-pip \
        portaudio \
        espeak-ng

elif command -v brew >/dev/null 2>&1; then

    brew install portaudio espeak-ng

else

    echo "UWAGA: Nie rozpoznano menedżera pakietów."
    echo "Zainstaluj PortAudio i eSpeak ręcznie."

fi

# Środowisko wirtualne.
echo "[3/5] Tworzenie środowiska Python..."

if [[ ! -d ".venv" ]]; then
    "$PYTHON" -m venv .venv
fi

VENV_PYTHON="$PROJECT_DIR/.venv/bin/python"

if [[ ! -x "$VENV_PYTHON" ]]; then
    echo "BŁĄD: Nie udało się utworzyć środowiska."
    exit 1
fi

# Aktualizacja narzędzi.
echo "[4/5] Aktualizacja pip..."

"$VENV_PYTHON" -m pip install --upgrade pip setuptools wheel

# Biblioteki projektu.
echo "[5/5] Instalowanie bibliotek..."

"$VENV_PYTHON" -m pip install -r requirements.txt

# Kontrola instalacji.
echo ""
echo "Sprawdzanie bibliotek..."

"$VENV_PYTHON" - <<'PY'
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
    raise SystemExit(
        "Nie udało się zainstalować wszystkich bibliotek: "
        + ", ".join(failed)
    )

print("\nWszystkie biblioteki zostały poprawnie załadowane.")
PY

echo ""
echo "======================================"
echo " Instalacja zakończona."
echo "======================================"
echo ""
echo "Aktywacja środowiska:"
echo "source .venv/bin/activate"
echo ""
echo "Uruchomienie symulatora:"
echo "python -m examples.chat_simulation"
echo ""
echo "Uruchomienie robota:"
echo "python start_robot.py"
