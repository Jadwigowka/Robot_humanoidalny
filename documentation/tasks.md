# Lista zadań projektu

## Aktualny etap – komunikacja i szkielet programów

- [x] Program główny z obsługą przycisków.
- [x] Wysyłanie komend przez Bluetooth.
- [x] Wysyłanie napięcia baterii przez moduły.
- [x] Odczyt baterii modułów przez hub główny.
- [x] Podstawowa obsługa komend w czterech modułach.
- [x] Przypisanie silników do portów.
- [x] Zatrzymywanie silników po komendzie STOP (w kodzie; do sprawdzenia na fizycznym robocie).
- [ ] Implementacja gestów.
- [ ] Potwierdzanie odbioru komend.
- [ ] Potwierdzanie zakończenia ruchu.
- [ ] Watchdog komunikacji.
- [ ] Obsługa nóg (kanały 5 i 7).
- [ ] Obsługa matryc świetlnych (jest lista emocji w `head.py`, wzory są jeszcze puste).
- [ ] Podpięcie emocji do komendy i zdefiniowanie listy `matryce` w `head.py`.
- [ ] Sprawdzenie na robocie kierunków obrotu i zakresów ruchu silników.
- [ ] Testy na fizycznym robocie.

## Kolejność zalecanych prac

1. Sprawdzić na robocie mapę portów, kierunki obrotu i zakresy ruchu silników.
2. Sprawdzić zatrzymywanie silników w każdym module.
3. Przetestować komunikację i reakcję na STOP.
4. Dodać watchdog i niezależne zabezpieczenie zasilania.
5. Dodać pojedyncze ruchy o małym zakresie.
6. Dodać synchronizację ruchów między modułami.
7. Rozbudować diagnostykę i interfejs.