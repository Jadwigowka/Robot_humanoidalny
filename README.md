# Robot humanoidalny LEGO SPIKE Prime

Projekt robota humanoidalnego zbudowanego z elementów LEGO SPIKE Prime. Oprogramowanie jest podzielone na program główny oraz osobne programy uruchamiane na hubach obsługujących poszczególne części robota.

## Założenia sprzętowe

Według dotychczasowego opisu projektu robot ma wykorzystywać:

- 5 hubów LEGO SPIKE Prime,
- 4 matryce świetlne hubów,
- 6 silników średnich,
- 9 silników dużych.

Dokładne przypisanie silników i matryc do portów hubów nie zostało jeszcze opisane. Należy je uzupełnić w `documentation/Sprzet.md` przed dodaniem właściwego sterowania ruchem.

## Aktualny stan oprogramowania

| Moduł | Kanał | Plik | Stan |
|---|---:|---|---|
| Hub główny | 0 | `main.py` | Komendy i monitorowanie baterii |
| Klatka piersiowa | 1 | `Huby/chest.py` | Komunikacja i obsługa szkieletu komend |
| Głowa | 2 | `Huby/head.py` | Komunikacja i obsługa szkieletu komend |
| Prawe ramię | 3 | `Huby/right_arm.py` | Komunikacja i obsługa szkieletu komend |
| Lewe ramię | 4 | `Huby/left_arm.py` | Komunikacja i obsługa szkieletu komend |

Kanały 5, 7 i 8 są zarezerwowane w dokumentacji dla przyszłych modułów: miednicy oraz nóg. Nie są jeszcze obsługiwane przez aktualny program główny.

## Uruchamianie

1. Zainstaluj kompatybilne oprogramowanie Pybricks na hubach.
2. Wgraj `main.py` na hub główny.
3. Wgraj odpowiedni plik z folderu `Huby/` na każdy hub modułowy.
4. Uruchom huby modułowe, a następnie hub główny.
5. Sprawdź komunikację i wskazania baterii przed podłączeniem mechanizmów wykonujących ruch.

Szczegóły znajdują się w folderze `documentation/`.

## Przyciski huba głównego

- **Lewy przycisk:** wysyła komendę STOP do wszystkich modułów.
- **Prawy przycisk:** wysyła komendę wykonania gestu nr 1.

**Uwaga:** obsługa komend STOP i gestu jest na razie szkieletem. W plikach modułów nie przypisano jeszcze silników do portów, więc odebranie komendy STOP nie zatrzymuje fizycznie silników.

## Ważne ograniczenia

- Progi baterii 7500 mV i 7000 mV są wartościami roboczymi. Należy je sprawdzić na używanych hubach.
- Program wymaga Pybricks z obsługą `pybricks.messaging.BLERadio`.
- Komunikacja Bluetooth typu broadcast/observe nie daje potwierdzenia wykonania komendy.
- Przed testami ruchu należy przygotować niezależny sposób odcięcia zasilania.
