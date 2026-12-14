# Rozszerzenia AI robota

## Dodane funkcje

- Lokalna pamięć SQLite: `~/.robot_humanoidalny/robot_memory.sqlite3` (Windows: katalog profilu użytkownika).
- Jawne zapisywanie informacji: `zapamiętaj: ...` w rozmowie lub `/remember ...` w konsoli.
- Ostatnie wiadomości są przechowywane lokalnie i dołączane jako kontekst kolejnych odpowiedzi.
- Śledzenie twarzy przez kamerę komputera (OpenCV Haar Cascade).
- Położenie twarzy steruje przesunięciem oczu na matrycach LED głowy.
- Emocja z tonu nagrania audio jest szacowana przez Gemini; do klasyfikatora trafia nagranie WAV, nie obraz.
- Mimika głowy obsługuje: neutral, happy, sad, angry, surprised.

## Polecenia

| Polecenie | Działanie |
|---|---|
| `/camera` | Otwiera kamerę; Q w oknie kończy śledzenie |
| `/voice` | Ciągła rozmowa z mikrofonem i analizą tonu głosu |
| `/mic` | Jedna wypowiedź z mikrofonu |
| `/emotion happy` | Ręczny test mimiki |
| `/remember treść` | Zapisuje fakt w lokalnej pamięci |
| `/memory` | Pokazuje zapisane fakty i ostatnie rozmowy |
| `/reset` | Resetuje sesję Gemini, ale nie kasuje pamięci SQLite |

## Nowe komendy protokołu

- `0`: STOP (bez zmian).
- `2`: emocja twarzy; target 2, arg1 0–4.
- `3`: kierunek spojrzenia LED; target 2, arg1 od -100 do 100.

Pozostałe huby ignorują komendy 2 i 3. Główny hub sprawdza cel i argumenty przed rozgłoszeniem.

## Ograniczenia sprzętowe

Aktualna dokumentacja repo opisuje silnik portu E głowy jako napęd uszu. Nie ma potwierdzonego silnika do obracania całej głowy. Kamera nie obraca więc mechanicznie głowy; przesuwa oczy na matrycach LED w kierunku wykrytej twarzy.

## Ograniczenia rozpoznawania emocji

Klasyfikacja głosu jest przybliżona. Jeśli pewność modelu jest niższa niż 0,65, twarz nie zmienia emocji na podstawie tej próbki. Model może się mylić; wynik nie jest diagnozą ani pewnym odczytem stanu rozmówcy.

Do analizy emocji nagranie WAV jest wysyłane do Gemini. Rozpoznawanie tekstu nadal korzysta z Google Speech Recognition. Lokalna baza SQLite pozostaje na komputerze, ale jej fragmenty są przekazywane do Gemini jako kontekst rozmowy.


## Wielojęzyczna synteza i rozpoznawanie mowy

Synteza mowy obsługuje trzy silniki: `edge-tts` (głosy neuralne online), `gTTS` (online) oraz `pyttsx3` (lokalny, zależny od głosów systemowych). Tryb `auto` próbuje kolejno Edge TTS, gTTS i pyttsx3. Język odpowiedzi jest wykrywany automatycznie; można go wymusić przez `/tts-language en`.

Komendy: `/tts-provider auto|edge-tts|gtts|espeak-ng|pyttsx3`, `/tts-language auto|pl|en|de|fr|es|it|pt|ru|uk|ja|zh-cn|eo`, `/tts-status`. Rozpoznawanie mowy przyjmuje parametr `SpeechToText(language="en-US")`; domyślnie pozostaje `pl-PL`. Automatyczne rozpoznawanie języka wejściowego nie jest włączone.


### Esperanto

Esperanto (`eo`) jest syntezowane przez systemowy eSpeak NG. W Ubuntu/Debian zainstaluj go poleceniem `sudo apt install espeak-ng`, a następnie wybierz `/tts-language eo`. Edge TTS nie ma skonfigurowanego głosu Esperanto. Aktualne wydania gTTS nie udostępniają tego języka, więc po sprawdzeniu dostępności języka silnik przechodzi dalej do eSpeak NG. Głos eSpeak NG jest bardziej syntetyczny niż neuralne głosy Edge TTS.


## Offline i języki sztuczne

TTS działa w kolejności offline-first: Piper (po skonfigurowaniu modelu), eSpeak NG, pyttsx3, a następnie usługi online Edge TTS i gTTS. eSpeak NG ma głosy dla wielu języków naturalnych i sztucznych, m.in. Esperanto (eo), Interlingua (ia), Ido (io), Lojban (jbo), Klingon (piqd), Lang Belta (qdb), Quenya (qya), Sindarin (sjn) i Pyash (py). Dokładna lista zależy od zainstalowanej wersji; sprawdź ją poleceniem `espeak-ng --voices`. Interslavic (isv) nie ma natywnego głosu w tym zestawie — używany jest polski jako przybliżenie. Huttese i Toki Pona są eksperymentalne i tekstowe.

Zainstaluj lokalne głosy eSpeak NG: `sudo apt install espeak-ng`. Opcjonalne pakiety offline: `pip install -r requirements-offline.txt`. Piper wymaga osobnego pobrania pliku modelu ONNX i wpisania ścieżki w `ai_config.json` pod `tts.piper_models`.

STT ma opcjonalne backendy faster-whisper i Vosk. `/mic-provider auto` preferuje lokalny model Whisper z cache, potem Vosk z modelem wskazanym przez `VOSK_MODEL_PATH`; jeśli ich nie ma, przechodzi do Google. `/mic-provider whisper` i `/mic-provider vosk` wymuszają offline. Modele trzeba pobrać wcześniej; samo rozpoznawanie nie pobiera ich w tle.
