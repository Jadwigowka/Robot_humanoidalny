# Uruchamianie i testowanie

## Wymagania

- huby LEGO SPIKE Prime;
- firmware Pybricks zgodny z używanym API;
- moduł `pybricks.messaging` z klasą `BLERadio`;
- program główny i odpowiednie programy modułowe.

## Kolejność uruchamiania

1. Sprawdź, czy każdy hub ma właściwy plik programu.
2. Uruchom programy modułowe.
3. Uruchom `main.py` na hubie głównym.
4. Sprawdź, czy hub główny odbiera dane baterii z kanałów 1–4.
5. Sprawdź kolory świateł przy różnych poziomach baterii, jeśli można to bezpiecznie zasymulować.
6. Przetestuj przyciski i odbiór komend bez uruchamiania silników.

## Przyciski

- Lewy: komenda STOP do wszystkich modułów.
- Prawy: komenda gestu nr 1 do wszystkich modułów.

Na obecnym etapie komenda STOP zatrzymuje silniki przypisane w programach modułów (nie sprawdzono tego jeszcze na fizycznym robocie), a komenda gestu tylko zgłasza odbiór. Gesty nie są jeszcze zaprogramowane.

## Testy przed ruchem

- sprawdź każdy kanał osobno;
- uruchom huby bez połączenia z komputerem, jeśli odbiór jest niestabilny;
- sprawdź zachowanie po wyłączeniu jednego modułu;
- sprawdź, czy brak danych jest sygnalizowany żółtym światłem huba głównego;
- pierwszy test STOP z podłączonymi silnikami wykonaj, gdy robot jest zabezpieczony (np. na stojaku);
- upewnij się, że istnieje niezależny sposób odcięcia zasilania.

## Ograniczenia testów

Kod można sprawdzić składniowo na komputerze, ale działanie Bluetooth, świateł, przycisków i baterii wymaga testu na fizycznych hubach.