# Mimika głowy – protokół emocji

Głowa odbiera komendę `2` na kanale docelowym `2`.

Format wiadomości radiowej:

```python
(numer_komendy, 2, 2, identyfikator_emocji, 0)
```

Identyfikatory są stałe i muszą być identyczne w `Huby/head.py`, `main.py`, `bridge_pc.py` oraz `robot_simulator.py`.

| ID | Nazwa przekazywana w API |
|---:|---|
| 0 | `zlosc` |
| 1 | `radosc` |
| 2 | `smutek` |
| 3 | `zdziwienie` |
| 4 | `zauroczenie` |
| 5 | `strach` |
| 6 | `wstret` |
| 7 | `wstyd` |
| 8 | `zazdrosc` |
| 9 | `duma` |
| 10 | `ulga` |
| 11 | `nadzieja` |
| 12 | `rozczarowanie` |
| 13 | `ekscytacja` |
| 14 | `nostalgia` |

W API komputera można używać także nazw z polskimi znakami (`złość`, `radość`, `wstręt`, `zazdrość`) oraz wybranych angielskich aliasów.

Przykład z komputera:

```python
await robot.send_emotion("ekscytacja")
```

Przykład z terminala aplikacji:

```text
/emotion nostalgia
/emotion złość
/emotion excitement
```

Komenda `3` ustawia kierunek spojrzenia LED w zakresie `-100..100`. Nie obraca mechanicznie głowy.

## Ograniczenia

- ACK z komputera potwierdza przyjęcie komendy przez hub główny, a nie fizyczne wyświetlenie wzoru przez głowę.
- Rozpoznawanie emocji z audio jest estymacją tonu głosu, nie wiarygodnym odczytem stanu psychicznego.
- Jeśli klasyfikator głosu nie ma wystarczającej pewności, mimika nie jest zmieniana.
