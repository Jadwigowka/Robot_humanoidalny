# Lista zadań projektu

## Aktualny etap – komunikacja i szkielet programów

- [x] Program główny z obsługą przycisków.
- [x] Wysyłanie komend przez Bluetooth.
- [x] Wysyłanie napięcia baterii przez moduły.
- [x] Odczyt baterii modułów przez hub główny.
- [x] Podstawowa obsługa komend w czterech modułach.
- [ ] Przypisanie silników do portów.
- [ ] Rzeczywiste zatrzymywanie silników.
- [ ] Implementacja gestów.
- [ ] Potwierdzanie odbioru komend.
- [ ] Potwierdzanie zakończenia ruchu.
- [ ] Watchdog komunikacji.
- [ ] Obsługa miednicy i nóg.
- [ ] Obsługa matryc świetlnych.
- [ ] Testy na fizycznym robocie.

## Kolejność zalecanych prac

1. Uzupełnić mapę portów i silników.
2. Zaimplementować zatrzymywanie silników w każdym module.
3. Przetestować komunikację i reakcję na STOP.
4. Dodać watchdog i niezależne zabezpieczenie zasilania.
5. Dodać pojedyncze ruchy o małym zakresie.
6. Dodać synchronizację ruchów między modułami.
7. Rozbudować diagnostykę i interfejs.
