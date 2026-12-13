"""Uruchamianie robota w normalnym trybie z fizycznymi hubami.

Program PC nie może zdalnie wgrać ani uruchomić firmware Pybricks na hubach.
Najpierw uruchom programy na hubach w kolejności pokazanej poniżej.
"""

import asyncio
import importlib.util
import os
import sys
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent
ENV_FILE = PROJECT_DIR / ".env"

PROVIDERS = (
    ("Gemini", "GEMINI_API_KEY"),
    ("Groq", "GROQ_API_KEY"),
    ("DeepSeek", "DEEPSEEK_API_KEY"),
    ("OpenRouter", "OPENROUTER_API_KEY"),
)

REQUIRED_MODULES = {
    "bleak": "komunikacja Bluetooth BLE",
    "speech_recognition": "rozpoznawanie mowy",
    "pyaudio": "obsługa mikrofonu",
    "pyttsx3": "synteza mowy",
    "cv2": "kamera i śledzenie twarzy",
}


def load_env_file():
    """Wczytuje proste wpisy KEY=VALUE z .env bez dodatkowej biblioteki."""
    if not ENV_FILE.is_file():
        return

    for raw_line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()

        if not key or key in os.environ:
            continue

        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        elif " #" in value:
            value = value.split(" #", 1)[0].rstrip()

        os.environ[key] = value


def check_dependencies():
    missing = []

    for module, description in REQUIRED_MODULES.items():
        try:
            available = importlib.util.find_spec(module) is not None
        except (ImportError, ModuleNotFoundError, ValueError):
            available = False

        if available:
            print(f"[OK] {description}")
        else:
            print(f"[BRAK] {description} ({module})")
            missing.append(module)

    if missing:
        print("\nBrakuje bibliotek. Uruchom:")
        print(f'"{sys.executable}" -m pip install -r requirements.txt')
        raise SystemExit(1)


def check_ai_provider():
    """Sprawdza, czy jest skonfigurowany przynajmniej jeden provider AI."""
    try:
        from ai.provider_manager import ProviderManager

        manager = ProviderManager()
        available = [
            item for item in manager.available_providers()
            if item["available"]
        ]
        manager.close()
    except Exception as error:
        raise SystemExit(f"[AI] Nie można odczytać konfiguracji providerów: {error}")

    if not available:
        print("\n[AI] Nie znaleziono żadnego dostępnego providera.")
        print("Ustaw przynajmniej jeden klucz API w .env lub w środowisku:")
        for name, variable in PROVIDERS:
            print(f"  {variable}=...")
        raise SystemExit(1)

    print("\nDostępni dostawcy AI:")
    for item in available:
        print(f"  - {item['name']}: {item['model']}")


def confirm_hub_startup():
    print("\n==============================================")
    print(" KOLEJNOŚĆ URUCHAMIANIA FIZYCZNEGO ROBOTA")
    print("==============================================")
    print("Najpierw wgraj odpowiedni plik i uruchom:")
    print("  1. Hub klatki piersiowej  - Huby/chest.py")
    print("  2. Hub głowy              - Huby/head.py")
    print("  3. Prawe ramię            - Huby/right_arm.py")
    print("  4. Lewe ramię             - Huby/left_arm.py")
    print("  5. Hub główny             - main.py")
    print()
    print("Huby modułowe muszą działać przed uruchomieniem")
    print("programu na komputerze. Ten launcher nie wgrywa")
    print("firmware i nie uruchamia programów na hubach.")
    print()

    answer = input("Czy wszystkie wymienione huby są uruchomione? [t/N]: ")
    if answer.strip().lower() not in ("t", "tak", "y", "yes"):
        raise SystemExit(
            "Przerwano. Uruchom huby zgodnie z kolejnością i spróbuj ponownie."
        )


def main():
    os.chdir(PROJECT_DIR)
    print("==============================================")
    print(" ROBOT HUMANOIDALNY - START NORMALNY")
    print("==============================================")
    print(f"Python: {sys.version.split()[0]}")
    print(f"Katalog: {PROJECT_DIR}")

    load_env_file()
    check_dependencies()
    check_ai_provider()
    confirm_hub_startup()

    print("\n[START] Łączę się z fizycznym hubem głównym...")
    print("[START] Tryb symulacji jest wyłączony.\n")

    try:
        import chat_test
        asyncio.run(chat_test.main())
    except KeyboardInterrupt:
        print("\n[STOP] Przerwano uruchamianie.")
    except Exception as error:
        print(f"\n[BLAD] Nie udało się uruchomić robota: {error}")
        raise


if __name__ == "__main__":
    main()
