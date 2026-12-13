# Uzupełnienie API – mimika głowy

Komenda `2` jest przeznaczona wyłącznie dla kanału głowy `2`.

| Komenda | Target | Argument 1 | Argument 2 | Opis |
|---:|---:|---:|---:|---|
| 0 | 1–4 lub 6 | 0 | 0 | STOP |
| 1 | moduł | numer gestu | 0 | Szkielet gestu; ruch nie jest zaimplementowany |
| 2 | 2 | ID emocji 0–14 | 0 | Wyświetlenie emocji na matrycach |
| 3 | 2 | -100 do 100 | 0 | Przesunięcie spojrzenia LED |

Pełna lista identyfikatorów znajduje się w `EMOCJE.md`.

Pakiet PC → główny hub ma 8 bajtów: `C`, numer sekwencji, target, komenda, dwa argumenty 16-bit little-endian. Główny hub zwraca `A`, numer sekwencji, status. ACK potwierdza walidację i rozgłoszenie przez główny hub; nie potwierdza wykonania przez głowę.
