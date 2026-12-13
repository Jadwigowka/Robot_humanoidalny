# Robot humanoidalny LEGO SPIKE Prime
[![Vibe score](https://isvibecoded.com/api/badge?repo=Jadwigowka/Robot_humanoidalny)](https://isvibecoded.com/Jadwigowka/Robot_humanoidalny)

Projekt robota humanoidalnego zbudowanego z elementów LEGO SPIKE Prime. Oprogramowanie jest podzielone na program główny oraz osobne programy uruchamiane na hubach obsługujących poszczególne części robota.

## Założenia sprzętowe

Według dotychczasowego opisu projektu robot ma wykorzystywać:

- 5 hubów LEGO SPIKE Prime,
- 4 matryce świetlne hubów,
- 6 silników średnich,
- 9 silników dużych.

Przypisanie silników i matryc do portów hubów jest w programach w `Huby/` i opisane w `documentation/Sprzet.md`. Nie zostało jeszcze sprawdzone na fizycznym robocie.

## Aktualny stan oprogramowania

| Moduł | Kanał | Plik | Stan |
|---|---:|---|---|
| Hub główny | 0 | `main.py` | Komendy i monitorowanie baterii |
| Klatka piersiowa | 1 | `Huby/chest.py` | Komunikacja, STOP (silniki: obrót tułowia i nogi), funkcja obrotu tułowia jeszcze niepodpięta do komend |
| Głowa | 2 | `Huby/head.py` | Komunikacja, STOP (silnik uszu), szkielet emocji na matrycach (wzory jeszcze puste) |
| Prawe ramię | 3 | `Huby/right_arm.py` | Komunikacja, STOP (4 silniki ramienia) |
| Lewe ramię | 4 | `Huby/left_arm.py` | Komunikacja, STOP (4 silniki ramienia) |

Kanały 5 i 7 są zarezerwowane dla nóg (prawa noga 5, lewa noga 7), zgodnie z `documentation/Sprzet.md`. Nie są jeszcze obsługiwane przez aktualny program główny.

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

**Uwaga:** po komendzie STOP każdy moduł zatrzymuje silniki przypisane w swoim programie (`hold()` trzyma silnik w miejscu, `stop()` go zwalnia). Nie zostało to jeszcze sprawdzone na fizycznym robocie, silniki pozostają zasilane, a komenda gestu tylko zgłasza odbiór (gesty nie są zaprogramowane). STOP nie zastępuje niezależnego odcięcia zasilania.
