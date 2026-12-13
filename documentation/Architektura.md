# Architektura oprogramowania

## Główne założenie

Robot jest podzielony na niezależne moduły. Każdy moduł ma własny hub LEGO SPIKE Prime i wykonuje własny program. Hub główny wysyła komendy oraz zbiera informacje o bateriach.

## Podział programów

### `main.py`

Odpowiada za:

- odczyt lewego i prawego przycisku;
- wysyłanie komend przez Bluetooth;
- odczyt napięcia własnej baterii i baterii modułów;
- sygnalizowanie najniższego napięcia kolorem i dźwiękiem;
- informowanie o braku aktualnych danych z modułu.

### Programy w `Huby/`

Każdy program modułu:

- nadaje napięcie swojej baterii;
- pokazuje stan baterii własnym światłem;
- odbiera komendy z kanału 0;
- sprawdza format i numer komendy;
- kieruje obsługę STOP lub gestu do odpowiedniej funkcji;
- po komendzie STOP zatrzymuje silniki przypisane w swoim programie.

### `templates/limb_templates.py`

Jest przykładowym szablonem programu modułowego. Po zmianie kanału i dostosowaniu funkcji może służyć jako punkt wyjścia dla kolejnego huba.

## Przepływ danych

1. Moduł wysyła napięcie baterii na swoim kanale.
2. Hub główny obserwuje kanały modułów.
3. Użytkownik naciska przycisk na hubie głównym.
4. Hub główny wysyła komendę na kanale 0.
5. Moduły odbierają wiadomość i sprawdzają, czy jest skierowana do nich.
6. Moduł uruchamia odpowiednią funkcję obsługi komendy.

## Czego jeszcze brakuje

- właściwych funkcji sterowania silnikami (poza zatrzymywaniem);
- sprawdzenia na robocie kierunków obrotu i zakresów ruchu silników;
- podpięcia emocji (`wyswietl_emocje`) do komendy oraz listy `matryce` i wzorów w `head.py`;
- zaprogramowanych gestów;
- potwierdzeń odbioru i wykonania komend;
- watchdogu komunikacji;
- obsługi przyszłych modułów nóg (kanały 5 i 7);
- testów na fizycznym robocie.