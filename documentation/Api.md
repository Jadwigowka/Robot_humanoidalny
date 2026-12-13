# Protokół komunikacji między hubami

## Kanały

| Kanał | Przeznaczenie | Stan |
|---:|---|---|
| 0 | Hub główny – nadaje komendy | Używany |
| 1 | Klatka piersiowa | Używany |
| 2 | Głowa | Używany |
| 3 | Prawe ramię | Używany |
| 4 | Lewe ramię | Używany |
| 5 | Prawa noga | Zarezerwowany |
| 6 | Adres komendy „wszystkie huby” – nie jest osobnym kanałem | Używany jako cel |
| 7 | Lewa noga | Zarezerwowany |
| 8 | Wolny | Nieprzydzielony |

Hub główny nadaje na kanale 0 i obserwuje kanały 1–4. Każdy moduł nadaje na własnym kanale i obserwuje kanał 0.

## Sposób komunikacji

Projekt korzysta z `BLERadio` z biblioteki `pybricks.messaging`. Nie jest wymagane parowanie hubów. Każdy nadajnik publikuje dane na jednym kanale, a odbiorniki odczytują ostatnią aktualną wiadomość przez `radio.observe(numer_kanalu)`.

Metoda `observe()` zwraca odebrane dane albo `None`, gdy nie ma aktualnej wiadomości. Dane z huba mogą być mniej niezawodne, gdy jest on jednocześnie połączony z komputerem lub innym urządzeniem.

## Format komendy

Hub główny wysyła krotkę pięciu liczb:

```python
(numer_komendy, cel, komenda, argument_1, argument_2)
```

| Pole | Znaczenie |
|---|---|
| `numer_komendy` | Numer od 1 do 255; zwiększany przy każdej komendzie |
| `cel` | Kanał docelowego modułu albo `6` dla wszystkich modułów |
| `komenda` | Kod czynności do wykonania |
| `argument_1` | Pierwszy argument, np. numer gestu |
| `argument_2` | Drugi argument; obecnie niewykorzystywany |

Po numerze komendy moduł rozpoznaje, czy wiadomość jest nowa. Po osiągnięciu 255 licznik wraca do 1.

## Lista komend

| Kod | Nazwa | Argument 1 | Argument 2 | Aktualna implementacja |
|---:|---|---|---|---|
| 0 | STOP | 0 | 0 | Moduł zatrzymuje swoje silniki (`hold()` / `stop()`); nie sprawdzone jeszcze na fizycznym robocie |
| 1 | GEST | Numer gestu | 0 | Odbiór jest obsługiwany; ruch gestu nie jest jeszcze zaprogramowany |
| 2–9 | Wolne | — | — | Do ustalenia (funkcja `wyswietl_emocje` w `head.py` istnieje, ale nie jest jeszcze podpięta do komendy) |

## Komendy wysyłane przyciskami

- Lewy przycisk: `(numer, 6, 0, 0, 0)` – STOP dla wszystkich modułów.
- Prawy przycisk: `(numer, 6, 1, 1, 0)` – gest nr 1 dla wszystkich modułów.

## Dane o baterii

Każdy moduł wysyła na swoim kanale pojedynczą liczbę całkowitą – napięcie baterii w miliwoltach, np. `7850` oznacza 7,85 V. Hub główny odczytuje napięcia i wyświetla stan najniższego z nich.

## Ograniczenia protokołu

- Brak potwierdzenia ACK – nadajnik nie wie, czy odbiorca wykonał komendę.
- Brak potwierdzenia zakończenia ruchu.
- Numer komendy nie jest pełnym identyfikatorem wiadomości; po zawinięciu licznika może się powtórzyć.
- Wysyłanie komend do wszystkich hubów nie gwarantuje jednoczesnego rozpoczęcia ruchu.
- Wiadomości BLE mają ograniczony rozmiar. Obecna komenda jest mała i mieści się w limicie.

## Dodawanie nowego modułu

1. Przydziel mu wolny kanał.
2. Utwórz osobny plik programu na ten hub.
3. Ustaw `MOJ_KANAL` na przydzielony numer.
4. Dodaj kanał do `KANALY_MODULOW` w `main.py`, aby hub główny monitorował jego baterię.
5. Zaktualizuj tabelę kanałów i mapę sprzętową.
6. Przetestuj komunikację bez podłączonych mechanizmów wykonujących ruch.