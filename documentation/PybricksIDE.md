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

## Ważne ograniczenia

- Submoduł wskazuje dokładny commit upstream; nie jest kopią plików do głównego drzewa repozytorium.
- Aktualizacja upstream musi być osobnym, świadomym przeglądem zmian i licencji.
- Komunikacja Pybricks z typowymi hubami LEGO nie zastępuje protokołu wielohubowego tego humanoida.
- Dotychczasowy Robot Studio i jego Blockly pozostają dostępne podczas integracji.
- Programy należy najpierw uruchamiać w trybie symulacji. Fizyczne wykonanie wymaga walidacji, jawnej zgody i niezależnego mechanizmu STOP.

## Stan

Etap 2: dodano kompilację Pybricks Code, serwowanie pod ścieżką `/ide/` oraz osadzony widok w panelu Robot Studio. Kompilacja jest sprawdzana w GitHub Actions. Nadal nie ma adaptera do własnego protokołu wielohubowego humanoida; natywne połączenia Pybricks nie sterują tym robotem.
