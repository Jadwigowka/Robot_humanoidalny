# Robot humanoidalny LEGO SPIKE Prime

Projekt robota humanoidalnego zbudowanego z elementów LEGO SPIKE Prime. Oprogramowanie obejmuje firmware uruchamiany na hubach, aplikację komputerową, moduły AI oraz narzędzia testowe.

## Struktura repozytorium

```text
.
├── Huby/                  # Programy hubów modułowych Pybricks
├── ai/                    # AI, pamięć, STT, TTS i dostawcy modeli
├── desktop_app/           # Lokalny panel i Marketplace pluginów
├── documentation/         # Dokumentacja projektu
├── examples/              # Przykładowe aplikacje i symulacje
├── templates/             # Szablony programów hubów
├── tests/                 # Automatyczne testy pytest
├── tools/                 # Narzędzia deweloperskie
├── app.py                 # Lokalny panel Robot Studio
├── main.py                # Firmware głównego huba (kanał 0)
├── bridge_pc.py           # Komunikacja BLE z komputerem
├── chat_test.py           # Konsola rozmowy i sterowania
├── start_robot.py         # Kontrola konfiguracji i start aplikacji PC
├── robot_simulator.py     # Symulator komend robota
└── requirements.txt       # Zależności aplikacji
```

## Podział hubów

| Moduł | Kanał | Program |
|---|---:|---|
| Główny hub | 0 | `main.py` |
| Klatka piersiowa | 1 | `Huby/chest.py` |
| Głowa | 2 | `Huby/head.py` |
| Prawe ramię | 3 | `Huby/right_arm.py` |
| Lewe ramię | 4 | `Huby/left_arm.py` |

Kanały 5 i 7 są przewidziane dla modułów nóg, ale nie są jeszcze obsługiwane przez aktualny program główny. Szczegóły przypisania portów znajdują się w `documentation/Sprzet.md`.

## Sprzęt

Założenia projektu obejmują:
- 5 hubów LEGO SPIKE Prime;
- 4 matryce świetlne hubów;
- 6 silników średnich;
- 9 silników dużych.

Przypisanie silników i matryc do portów opisano w dokumentacji sprzętu. Nie wszystkie połączenia zostały jeszcze sprawdzone na fizycznym robocie.

## Instalacja aplikacji komputerowej

Linux:
```bash
./install.sh
source .venv/bin/activate
```

Windows:
```powershell
.\\install.ps1
```

Instalatory przygotowują środowisko Pythona i instalują zależności aplikacji PC. Nie wgrywają firmware na huby.

## Uruchamianie robota

1. Wgraj odpowiednie programy Pybricks na huby.
2. Uruchom huby modułowe: klatkę piersiową, głowę i oba ramiona.
3. Uruchom `main.py` na głównym hubie.
4. Na komputerze uruchom:
   ```bash
   python start_robot.py
   ```

Symulacja rozmowy bez fizycznych hubów:
```bash
python -m examples.chat_simulation
```

## Robot Studio — zintegrowana aplikacja

Uruchom:
```bash
python app.py
```
Otwórz `http://127.0.0.1:8765`. Panel działa lokalnie i łączy funkcje projektu w jednym interfejsie:

- **Rozmowa AI** — tekstowy chat przez skonfigurowany provider (Gemini, Groq, DeepSeek lub OpenRouter), historia i fallback.
- **Głos i języki** — nagrywanie z mikrofonu, STT (Whisper/Vosk offline lub Google online), wybór silnika i języka TTS.
- **Kamera i wizja** — podgląd z kamery w przeglądarce; pojedyncza klatka jest wysyłana do Gemini Vision dopiero po naciśnięciu przycisku analizy.
- **Pamięć robota** — przegląd i zapisywanie faktów w lokalnej bazie SQLite oraz czyszczenie historii rozmów.
- **Sterowanie robotem** — BLE, ruch silników, STOP, 15 wzorów mimiki i kierunek spojrzenia.
- **Marketplace** — lokalny katalog, pobieranie pakietów z publicznego GitHuba, instalacja, uprawnienia oraz uruchamianie zatwierdzonych pluginów w osobnych procesach Pythona.

Pluginy mogą mieć punkt wejścia `main.py` i być wywoływane przez JSON API. Uruchomienie wymaga osobnego, jawnego zatwierdzenia zaufania. Kod działa w osobnym procesie z limitami czasu i zasobów. To nie jest pełny sandbox: proces nadal działa z uprawnieniami użytkownika, dlatego uruchamiaj wyłącznie przejrzany kod. Szczegóły protokołu opisuje `documentation/Marketplace.md`.

### Wymagania poszczególnych funkcji

- Tekstowy chat wymaga co najmniej jednego poprawnie skonfigurowanego klucza API providera.
- Analiza obrazu i analiza emocji z nagrania wymagają `GEMINI_API_KEY`.
- Mikrofon wymaga działającego urządzenia audio i PyAudio. Automatyczne rozpoznawanie języka wymaga pobranego lokalnie modelu faster-whisper; zależności opcjonalne: `python -m pip install -r requirements-offline.txt`.
- TTS wymaga przynajmniej jednego dostępnego silnika i głosu dla wybranego języka. Część silników działa online.
- Sterowanie robotem wymaga Bleak, aktywnego BLE oraz nowego firmware na odpowiednich hubach. Funkcje fizyczne trzeba sprawdzić na robocie.

**Uruchomienie panelu nie wymaga połączenia z robotem.** Rozmowa AI działa w trybie chat-only; połączenie BLE uruchamia się osobno w zakładce Sterowanie ręczne.

## Kamera i analiza obrazu

Aplikacja PC obsługuje kamerę komputera (domyślnie indeks `0`):
- `/look [pytanie]` — wykonuje jedno zdjęcie i wysyła je do Gemini Vision.
- `/camera-live [pytanie]` — pokazuje podgląd na żywo i analizuje klatkę co 3 sekundy; klawisz `Q` kończy tryb.
- `/camera` — pozostaje osobnym trybem śledzenia twarzy i sterowania spojrzeniem LED.

Analiza obrazu wymaga `GEMINI_API_KEY` i pakietu `google-genai`. Podgląd wideo działa lokalnie przez OpenCV, ale każda analizowana klatka jest wysyłana do Gemini, co zużywa transfer i limit API. To nie jest ciągłe rozumienie każdej klatki.

## Automatyczny język rozmowy i TTS

W konsoli `chat_test.py` mikrofon domyślnie działa w trybie automatycznego wykrywania języka:
- `/mic` — rozpoznaje jedną wypowiedź.
- `/voice` — prowadzi rozmowę głosową i może zmieniać język między kolejnymi wypowiedziami.
- `/mic-language auto` — wykrywanie języka przez lokalny Whisper.
- `/mic-language pl-PL` lub `en-US` — wymuszenie języka dla Google Speech Recognition.
- `/tts-language auto` — dobór języka głosu TTS do języka użytkownika.
- `/tts-language pl` — ręczne wymuszenie języka syntezatora.

Automatyczne rozpoznawanie języka mikrofonu wymaga `faster-whisper` i pobranego lokalnie modelu Whisper (domyślnie `small`). Opcjonalne pakiety instalujesz poleceniem `python -m pip install -r requirements-offline.txt`. Model musi być dostępny w lokalnym cache; można zmienić jego nazwę zmienną `ROBOT_WHISPER_MODEL`. Bez lokalnego Whisper wybierz jawny język przez `/mic-language`, aby korzystać z Google STT.

Po każdej wypowiedzi AI wykrywa język tekstu, odpowiada w tym języku i przekazuje go do TTS. Przy niejednoznacznym lub bardzo krótkim tekście zachowuje ostatni rozpoznany język. Dostępny głos zależy od zainstalowanych silników i modeli; automatyczny wybór nie tworzy brakujących głosów.

## Przyciski głównego huba

- Lewy przycisk: wysyła komendę STOP do modułów.
- Prawy przycisk: wysyła komendę gestu nr 1.

**Ograniczenia:** gesty nie są jeszcze zaprogramowane, a działanie komunikacji, świateł, baterii i zatrzymywania silników wymaga dalszych testów na fizycznym robocie. STOP nie zastępuje niezależnego odcięcia zasilania.

## Dokumentacja

Dokumentacja architektury, sprzętu, bezpieczeństwa, komunikacji i funkcji AI znajduje się w katalogu `documentation/`.
