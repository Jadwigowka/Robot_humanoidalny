# Aktualizacja mimiki – 15 emocji

To jest **pakiet aktualizacyjny**, a nie kompletne repozytorium. Rozpakuj go w katalogu głównym istniejącego projektu i zezwól na nadpisanie plików o tych samych nazwach.

## Pliki

- `Huby/head.py` – zachowuje wszystkie 15 wzorów z oryginalnego `Huby/head.py`, dodaje odbiór komend mimiki i kierunku spojrzenia.
- `main.py` – waliduje komendę emocji i przekazuje ją do kanału głowy.
- `bridge_pc.py` – wysyła wszystkie 15 emocji przez BLE.
- `robot_simulator.py` – symuluje emocje, spojrzenie i STOP.
- `ai/gemini_bridge.py` – obsługuje jawne polecenia mimiki oraz opcjonalną estymację tonu głosu.
- `ai/robot_memory.py`, `ai/face_tracking.py`, `ai/speech_to_text.py`, `ai/text_to_speech.py` – moduły wspierające wersję AI z poprzedniego pakietu.
- `chat_test.py` – konsolowy interfejs testowy.
- `documentation/EMOCJE.md` – lista ID i format protokołu.

## Uruchamianie

1. Zrób kopię obecnego projektu.
2. Rozpakuj zawartość ZIP w katalogu głównym projektu.
3. Wgraj `main.py` na główny hub.
4. Wgraj `Huby/head.py` na hub głowy (kanał 2).
5. Na komputerze zainstaluj zależności z `requirements.txt` projektu.
6. Uruchom test w symulatorze lub podłącz huby i uruchom `chat_test.py`.

Przykłady komend w konsoli:

```text
/emotion zlosc
/emotion nostalgia
/emotion ekscytacja
/camera
/mic
/voice
```

Nazwy wszystkich emocji i ich identyfikatory są w `documentation/EMOCJE.md`.

## Ważne ograniczenia

- Rozpoznawanie tonu głosu jest estymacją, nie pewnym rozpoznawaniem emocji. Przy niskiej pewności mimika nie jest zmieniana.
- Kamera przesuwa wzór spojrzenia LED; nie obraca mechanicznie głowy.
- ACK oznacza przyjęcie komendy przez hub główny, nie potwierdzenie fizycznego wyświetlenia jej przez głowę.
- Przed użyciem na fizycznym robocie sprawdź zachowanie matryc oraz zgodność wersji Pybricks.
