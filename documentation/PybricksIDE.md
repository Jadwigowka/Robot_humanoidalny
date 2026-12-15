# Integracja Pybricks Code z Robot Studio

## Cel

Robot Studio wykorzystuje oficjalny projekt [Pybricks Code](https://github.com/pybricks/pybricks-code) jako bazę edytora Python. Źródło jest podłączone jako submoduł Git w `desktop_app/pybricks_ide`, przypięty do konkretnego commita. Dzięki temu możemy śledzić upstream i aktualizować go świadomie, bez kopiowania niekontrolowanego snapshotu.

## Licencja i autorstwo

Pybricks Code jest udostępniany na licencji MIT. Przy dystrybucji kodu należy zachować oryginalny plik LICENSE oraz informacje o prawach autorskich. Nie należy usuwać ani zastępować licencji upstream. Własne modyfikacje Robot Studio trzeba wyraźnie odróżniać od oryginalnego kodu.

- Repozytorium upstream: https://github.com/pybricks/pybricks-code
- Licencja: MIT
- Przypięty commit: `ea9af98d1fd0a842ed76d3a7f83767f363bc1b17`

## Pobieranie

Sklonuj Robot Studio z submodułami:

```bash
git clone --recurse-submodules https://github.com/Jadwigowka/Robot_humanoidalny.git
```

Jeżeli repozytorium jest już sklonowane:

```bash
git submodule update --init --recursive
```

## Uruchomienie w Robot Studio

1. Sklonuj repozytorium z submodułami lub zainicjalizuj submoduł:
   ```bash
   git submodule update --init --recursive
   ```
2. Zainstaluj Node.js 20 lub nowszy.
3. W katalogu głównym projektu uruchom:
   ```bash
   python tools/build_pybricks_ide.py
   ```
4. Uruchom Robot Studio przez `python app.py` i wybierz **Programowanie Python**.
5. Możesz też otworzyć IDE bezpośrednio pod adresem `http://127.0.0.1:8765/ide/`.

Pierwsza kompilacja pobiera zależności Yarn i wymaga internetu. Kolejne uruchomienia korzystają z lokalnego katalogu `build` w submodule. Zmiany w tym katalogu nie są commitowane do repozytorium.

## Plan integracji

1. Zbudować Pybricks Code jako osobny frontend IDE i uruchomić go lokalnie w środowisku Robot Studio.
2. Zachować edytor Monaco, obsługę plików, analizę kodu, autouzupełnianie, terminal i dokumentację, o ile komponenty upstream na to pozwalają.
3. Dodać profil projektu Robot Studio z API dla wielu hubów, silników, czujników, kamery, AI i Motion Tracking.
4. Dodać adapter wykonawczy Robot Studio. IDE nie może bezpośrednio wysyłać komend do silników ani omijać warstwy bezpieczeństwa.
5. Rozszerzyć Blockly o bloki robota, wykorzystując istniejące legalnie dostępne komponenty i zachowując ich licencje.
6. Umożliwić eksport Blockly do MicroPython i otwarcie wygenerowanego kodu w edytorze Python.
7. Dodać testy dla generatora kodu, walidacji programu, adaptera i awaryjnego STOP.

## Adapter wykonawczy Robot Studio

Dodano endpoint `POST /api/ide/execute`. Przyjmuje on wyłącznie listę operacji JSON, a nie kod Python. Cały program jest walidowany przed wykonaniem pierwszego kroku. Obsługiwane operacje:

- `{"type":"wait","seconds":1}` — pauza (maks. 5 s na krok, 10 s łącznie).
- `{"type":"emotion","emotion":"radosc"}` — ustawienie emocji głowy.
- `{"type":"gaze","offset":20}` — kierunek spojrzenia od -100 do 100.
- `{"type":"motor_target","target":3,"motor":0,"angle":20}` — ograniczone pozycjonowanie barku lub łokcia (kanał 3/4, silnik 0/3, zakres ±25°).
- `{"type":"stop"}` — awaryjne zatrzymanie wszystkich modułów.

Przykładowe żądanie:

```json
{
  "physical_approval": true,
  "program": [
    {"type": "emotion", "emotion": "radosc"},
    {"type": "motor_target", "target": 3, "motor": 0, "angle": 15},
    {"type": "stop"}
  ]
}
```

Pole `physical_approval` musi mieć wartość `true`, jeżeli program zawiera ruch silnika. To potwierdzenie musi pochodzić z jawnej akcji użytkownika w interfejsie; samo żądanie API nie powinno go ustawiać automatycznie. Runner nie wykonuje `exec`, importów, pętli ani dowolnego kodu Python. Przy błędzie próbuje wysłać STOP. Ten endpoint jest warstwą wykonawczą Robot Studio, a nie przechwyceniem przycisku Run w upstreamowym Pybricks Code.

## Ważne ograniczenia

- Submoduł wskazuje dokładny commit upstream; nie jest kopią plików do głównego drzewa repozytorium.
- Aktualizacja upstream musi być osobnym, świadomym przeglądem zmian i licencji.
- Komunikacja Pybricks z typowymi hubami LEGO nie zastępuje protokołu wielohubowego tego humanoida.
- Dotychczasowy Robot Studio i jego Blockly pozostają dostępne podczas integracji.
- Programy należy najpierw uruchamiać w trybie symulacji. Fizyczne wykonanie wymaga walidacji, jawnej zgody i niezależnego mechanizmu STOP.

## Stan

Pybricks Code jest osadzony pod `/ide/`; panel Robot Studio udostępnia odświeżanie widoku, tryb pełnoekranowy i otwarcie IDE w osobnej karcie. Edytor blokowy Robot Studio obsługuje zagnieżdżone warunki, pętle, emocje, spojrzenie oraz symulowane pozycje silników, a projekty można importować i eksportować jako XML. Symulacja blokowa nie steruje fizycznym robotem. Nie ma jeszcze mostu, który przenosiłby program z Blockly do edytora Pybricks lub przechwytywał jego przycisk Run. Adapter `/api/ide/execute` przyjmuje wyłącznie walidowane operacje JSON — nie wykonuje kodu Python z Pybricks Code. Natywne połączenia Pybricks nie sterują własnym protokołem pięciu hubów humanoida.


## Ulepszony edytor Blockly

Edytor blokowy zapisuje XML lokalnie w przeglądarce i udostępnia import oraz eksport pliku XML. Obsługuje:
- pojedynczy blok startu;
- pauzę;
- warunek odległości z osobnymi gałęziami „wykonaj” i „w przeciwnym razie”;
- pętlę z ograniczoną liczbą powtórzeń;
- pełną listę emocji obsługiwaną przez firmware;
- kierunek spojrzenia;
- pozycjonowanie barku lub łokcia wyłącznie w symulatorze;
- zatrzymanie programu.

Walidator serwerowy kontroluje liczbę bloków, głębokość zagnieżdżenia, zakresy liczbowe i limity pętli. Symulator wykonuje tylko wybraną gałąź warunku i rozwija pętle do śladu kroków. Żaden blok nie wysyła poleceń do silników.


## Układ programowania i emocji

Panel Robot Studio ma jedną zakładkę **Programowanie** z dwoma przełączanymi edytorami:
- **Blockly** — edytor blokowy z warunkami, pętlami, emocjami, spojrzeniem i pozycjonowaniem ramion w symulacji. Układ jest zapisywany lokalnie jako XML.
- **Python / Pybricks Code** — osadzony upstreamowy edytor Pybricks Code.

Blockly może wygenerować plik `.py` jako kod referencyjny dla obiektu `RobotControl` działającego po stronie komputera. To nie jest Pybricks MicroPython i nie można uruchomić tego pliku bezpośrednio na LEGO Hub. Generator nie uruchamia kodu; fizyczne wykonanie nadal wymaga osobnego adaptera, walidacji i zgody.

## Emocje i mimika

Sterowanie emocjami przeniesiono do osobnej zakładki **Emocje i mimika**. Widok pokazuje wszystkie 15 nazw z `EMOTION_CODES` w `bridge_pc.py`, z polskimi nazwami i krótkimi opisami. Wybór emocji wysyła istniejącą komendę do głównego huba. Status połączenia jest widoczny w tej zakładce. Sterowanie spojrzeniem jest dostępne w tym samym widoku.
