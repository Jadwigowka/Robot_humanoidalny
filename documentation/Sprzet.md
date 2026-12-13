# Dokumentacja sprzętu

## Elementy wymienione w opisie projektu

| Element | Liczba deklarowana w README |
|---|---:|
| Hub LEGO SPIKE Prime | 5 |
| Matryca świetlna hubu | 4 |
| Silnik średni | 6 |
| Silnik duży | 9 |

Powyższe liczby przepisano z opisu projektu. Nie oznaczają one, że wszystkie elementy zostały już przypisane w kodzie.

## Aktualne przypisanie hubów

| Moduł | Kanał Bluetooth | Plik programu |
|---|---:|---|
| Główny | 0 | `main.py` |
| Klatka piersiowa | 1 | `Huby/chest.py` |
| Głowa | 2 | `Huby/head.py` |
| Prawe ramię | 3 | `Huby/right_arm.py` |
| Lewe ramię | 4 | `Huby/left_arm.py` |
| Prawa noga | 5 | Do przygotowania |
| Lewa noga | 7 | Do przygotowania |

## Mapa portów (według kodu)

Poniższa tabela jest spisana z programów w `Huby/`. Nie została jeszcze sprawdzona na fizycznym robocie.

| Hub | Port A | Port B | Port C | Port D | Port E | Port F |
|---|---|---|---|---|---|---|
| Główny | – | – | – | – | – | – |
| Klatka piersiowa | silnik: obrót tułowia | silnik: noga lewa | silnik: noga prawa | – | – | – |
| Głowa | matryca: lewa dół | matryca: lewa góra | matryca: prawa góra | matryca: prawa dół | silnik: uszy | – |
| Prawe ramię | silnik: bark (pitch) | silnik: bark (roll) | silnik: bark (yaw) | silnik: łokieć (pitch) | – | – |
| Lewe ramię | silnik: bark (pitch) | silnik: bark (roll) | silnik: bark (yaw) | silnik: łokieć (pitch) | – | – |

Hub główny nie używa żadnych portów (tylko przyciski, światło i głośnik). Wszystkie silniki mają w kodzie ustawiony kierunek `Direction.CLOCKWISE`.

## Dane do uzupełnienia

- dokładny model każdego silnika (średni lub duży);
- kierunek montażu i znak dodatniego kąta (czy `CLOCKWISE` jest dobrym kierunkiem dla każdego silnika);
- mechaniczne ograniczenia zakresu ruchu;
- sposób awaryjnego odcięcia zasilania;
- hub dla miednicy, jeśli będzie potrzebny (kanał 8 jest wolny).