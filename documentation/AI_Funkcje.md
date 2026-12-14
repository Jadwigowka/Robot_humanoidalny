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

Komendy: `/tts-provider auto|piper|espeak-ng|pyttsx3|edge-tts|gtts`, `/tts-language <kod lub nazwa>`, `/tts-languages` (wykryte lokalne głosy), `/tts-status`. Nie trzeba dopisywać kodu języka do listy komend — można podać kod eSpeak NG lub nazwę z aliasów. Rozpoznawanie mowy przyjmuje parametr `SpeechToText(language="en-US")`; domyślnie pozostaje `pl-PL`. Automatyczne rozpoznawanie języka wejściowego nie jest włączone.


### Esperanto

Esperanto (`eo`) jest syntezowane przez systemowy eSpeak NG. W Ubuntu/Debian zainstaluj go poleceniem `sudo apt install espeak-ng`, a następnie wybierz `/tts-language eo`. Edge TTS nie ma skonfigurowanego głosu Esperanto. Aktualne wydania gTTS nie udostępniają tego języka, więc po sprawdzeniu dostępności języka silnik przechodzi dalej do eSpeak NG. Głos eSpeak NG jest bardziej syntetyczny niż neuralne głosy Edge TTS.


## Offline i języki sztuczne

TTS działa w kolejności offline-first: Piper (po skonfigurowaniu modelu), eSpeak NG, pyttsx3, a następnie usługi online Edge TTS i gTTS. Rozwojowa wersja eSpeak NG deklaruje 136 języków i akcentów. Są wśród nich m.in. afrikaans, albański, arabski, ormiański, azerski, baskijski, białoruski, bengalski, bośniacki, bułgarski, kataloński, chiński (mandaryński/kantoński), chorwacki, czeski, duński, niderlandzki, angielski (odmiany), estoński, perski, fiński, francuski, gaelicki, gruziński, niemiecki, grecki, hebrajski, hindi, węgierski, islandzki, indonezyjski, włoski, japoński, koreański, kurdyjski, kazachski, kirgiski, łacina, litewski, łotewski, maoryski, macedoński, malajski, mongolski, nepalski, norweski, polski, portugalski, pendżabski, rumuński, rosyjski, ukraiński, serbski, słowacki, słoweński, hiszpański, suahili, szwedzki, tamilski, tajski, turecki, urdu, uzbecki, wietnamski i walijski. Z języków sztucznych: Esperanto (eo), Interlingua (ia), Ido (io), Lojban (jbo), Lingua Franca Nova (lfn), Klingon (piqd), Lang Belta (qdb), Quenya (qya), Sindarin (sjn), Pyash (py) i Xextan (xex). To lista projektu eSpeak NG, nie gwarancja, że każda dystrybucja ma wszystkie głosy; sprawdź lokalną wersję poleceniem `espeak-ng --voices` lub `/tts-languages`. Interslavic (isv) nie ma natywnego głosu w tym zestawie — używany jest polski jako przybliżenie. Huttese ze Star Wars i Toki Pona są eksperymentalne i tekstowe — repo nie udaje, że ma dla nich natywny głos. Xextan jest testowym głosem eSpeak NG, nie językiem naturalnym.

Zainstaluj lokalne głosy eSpeak NG: `sudo apt install espeak-ng`. Opcjonalne pakiety offline: `pip install -r requirements-offline.txt`. Piper wymaga osobnego pobrania pliku modelu ONNX i wpisania ścieżki w `ai_config.json` pod `tts.piper_models`.

STT ma opcjonalne backendy faster-whisper i Vosk. `/mic-provider auto` preferuje lokalny model Whisper z cache, potem Vosk; jeśli ich nie ma, próbuje Google. `/mic-provider whisper` i `/mic-provider vosk` wymuszają offline. Modele trzeba pobrać wcześniej; samo rozpoznawanie nie pobiera ich w tle. Vosk publikuje modele m.in. dla polskiego, czeskiego, rosyjskiego, ukraińskiego, serbskiego, esperanto, angielskiego, niemieckiego, francuskiego, hiszpańskiego, włoskiego, niderlandzkiego, tureckiego, wietnamskiego, chińskiego, japońskiego, hindi i wielu innych języków; lista modeli zależy od aktualnego katalogu projektu. Dla wielu języków Vosk ustaw zmienną środowiskową `VOSK_MODELS` jako JSON mapujący kod języka na katalog modelu, np. `VOSK_MODELS='{"pl":"/modele/vosk-pl","eo":"/modele/vosk-eo","en":"/modele/vosk-en"}'`. Starsza zmienna `VOSK_MODEL_PATH` pozostaje domyślnym modelem awaryjnym. W trybie `/mic-language auto` automatyczne wykrywanie wymaga lokalnego Whisper; Google wymaga jawnego kodu języka.
