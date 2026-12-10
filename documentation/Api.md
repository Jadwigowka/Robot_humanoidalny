# Kanały
0 - główny Hub

1 - klatka piersiowa

2 - głowa

3 - prawe ramie

4 - lewe ramie

5 - miednica

6 - wszystko

7 - prawa noga

8 - lewa noga

# Jak to działa

Huby rozmawiają ze sobą przez Bluetooth (`BLERadio`). Każdy hub **nadaje** na swoim kanale (`broadcast`),
a inne huby mogą go **słuchać** (`observe`). Nie ma parowania.

- Hub główny (kanał 0) nadaje **komendy**.
- Pozostałe huby (kanały 1-4, później 5, 7, 8) nadają swoją **baterię**.
- Każdy hub kończyny słucha tylko kanału 0. Hub główny słucha kanałów kończyn (teraz 1-4).

# Komenda (hub główny, kanał 0)

Komenda to 5 liczb:

```
(numer_komendy, cel, komenda, arg1, arg2)
```

| Liczba | Znaczenie |
|---|---|
| `numer_komendy` | zmienia się przy każdej nowej komendzie (1-255, potem znowu od 1). Po tym huby poznają, że komenda jest **nowa** |
| `cel` | kto ma wykonać komendę: 1, 2, 3, 4 = jeden hub (jego kanał), **6 = wszystkie huby** |
| `komenda` | co zrobić (tabela poniżej) |
| `arg1`, `arg2` | dodatkowe liczby, np. `arg1` = numer gestu. Gdy niepotrzebne, wysyłamy 0 |

## Lista komend

| `komenda` | Nazwa | `arg1` | `arg2` | Działa teraz? |
|---|---|---|---|---|
| 0 | STOP (zatrzymaj silniki) | 0 | 0 | w kodzie jest miejsce na kod hubów, na razie tylko `print` |
| 1 | GEST | numer gestu | 0 | j.w. |
| 2-9 | wolne | | | do ustalenia przez zespół |

Propozycja na później (do zatwierdzenia): 2 = emocja (głowa), 3 = zacznij mówić, 4 = przestań mówić.

## Przyciski na hubie głównym

- **Lewy** przycisk wysyła STOP do wszystkich: `(numer, 6, 0, 0, 0)`
- **Prawy** przycisk wysyła gest 1 do wszystkich: `(numer, 6, 1, 1, 0)`

## Jak dodać własną komendę

1. Wybierzcie wolny numer komendy (2-9) i wpiszcie go do tabeli wyżej.
2. W pliku swojego huba dopiszcie pod `elif command == 1:` kolejny blok, np.:

```python
elif command == 2:
    print("Emocja", arg1)
    # TWÓJ KOD: pokaż twarz numer arg1
```

3. W `main.py` skopiujcie jedną linię `radio.broadcast(...)` i zmieńcie liczby.

# Bateria (huby kończyn -> hub główny)

Każdy hub kończyny nadaje na swoim kanale **jedną liczbę**: napięcie baterii w miliwoltach (np. `7850` = 7,85 V).

Hub główny sprawdza baterię wszystkich hubów i pokazuje **najniższą** na swoim światełku:

| Światło | Znaczenie | Napięcie |
|---|---|---|
| zielone | wszystko dobrze | 7500 mV lub więcej |
| żółte | bateria niska (+ pisk co 30 s) | poniżej 7500 mV |
| czerwone | bateria krytyczna (+ wyższy pisk co 30 s) | poniżej 7000 mV |

Progi (`LOW_MV`, `CRITICAL_MV`) są na razie **zgadnięte**. Trzeba zmierzyć prawdziwe huby (pełny i prawie pusty) i poprawić.

# Dobrze wiedzieć

- Wiadomość może mieć maksymalnie 26 bajtów. Dlatego wysyłamy tylko kilka liczb.
- Jeśli hub nic nie odebrał przez ostatnią sekundę, `observe` zwraca `None`. Hub główny wtedy wypisuje "No message from the hub on channel X".
- Po włączeniu hub kończyny **nie wykonuje** komendy, która została jeszcze "w powietrzu" z poprzedniego razu (zapamiętuje jej numer).
- Odbiór bywa mniej niezawodny, gdy hub jest jednocześnie połączony z komputerem. Testujcie wcześnie.
- Nowy hub (miednica, nogi): skopiujcie `Huby/limb_template.py`, ustawcie `MY_CHANNEL` (5, 7 lub 8) i dopiszcie ten kanał do `observe_channels` w `main.py`.