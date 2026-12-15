# Robot Studio — pluginy i runtime

## Instalowanie

W Marketplace można instalować pakiety z lokalnego katalogu lub publicznego repozytorium GitHub. Repozytorium zdalne musi zawierać `plugin.json` w katalogu głównym albo w podanej ścieżce. Pliki trafiają do:

```
~/.robot_humanoidalny/plugins/installed/<plugin-id>/
```

Pakiet po instalacji pozostaje wyłączony. Instalacja nie uruchamia kodu.

## Manifest pluginu

Minimalny manifest:

```json
{
  "id": "hello-world",
  "name": "Hello World",
  "version": "1.0.0",
  "description": "Przykładowy plugin",
  "category": "Narzędzia",
  "permissions": [],
  "entrypoint": "main.py"
}
```

Pole `entrypoint` jest opcjonalne i domyślnie wskazuje `main.py`. Punkt wejścia musi być plikiem Python znajdującym się wewnątrz katalogu pluginu. Pakiety mogą zawierać dodatkowe moduły importowane przez punkt wejścia.

## Uruchamianie kodu

1. Zainstaluj plugin.
2. W zakładce „Moje pluginy” włącz go i przyznaj wymagane uprawnienia.
3. Przeczytaj kod źródłowy pluginu.
4. Kliknij „Zaufaj i zezwól na kod” i potwierdź ostrzeżenie.
5. Wpisz nazwę akcji i dane wejściowe JSON, a następnie kliknij „Uruchom plugin”.
6. Wynik JSON pojawi się w panelu pluginu.

Wyłączenie pluginu automatycznie cofa zgodę na uruchamianie kodu. Ponowne włączenie wymaga ponownego zatwierdzenia.

## Protokół Plugin API v1

Runtime uruchamia każdy wywołany plugin w osobnym procesie Pythona. Proces dostaje pojedynczy obiekt JSON na standardowym wejściu:

```json
{
  "api_version": 1,
  "plugin_id": "hello-world",
  "action": "run",
  "payload": {
    "name": "Antek"
  }
}
```

Plugin powinien wypisać dokładnie jeden obiekt JSON na standardowe wyjście. Logi diagnostyczne wysyłaj na stderr.

```python
import json
import sys

request = json.load(sys.stdin)
payload = request.get("payload", {})
name = str(payload.get("name", "Robot"))[:100]

print(json.dumps({
    "ok": True,
    "result": {"message": "Witaj, " + name}
}, ensure_ascii=False))
```

W aplikacji możesz wywołać akcję inną niż `run` i przekazać dowolny obiekt JSON. Plugin sam decyduje, jakie akcje obsługuje.

## Ograniczenia runtime

- Limit czasu pojedynczego wywołania: 10 sekund (konfigurowalny w kodzie, maksymalnie 30).
- Limit CPU na systemach POSIX: 3 sekundy.
- Limit pamięci adresowalnej na systemach POSIX: 512 MB.
- Limit rozmiaru pojedynczego pliku zapisywanego przez proces na POSIX: 5 MB.
- Limit odpowiedzi stdout: 1 MB.
- Osobny proces, osobny katalog tymczasowy i oczyszczone zmienne środowiskowe.
- Runtime nie przekazuje kluczy API ani zmiennych środowiskowych aplikacji.

**To nie jest pełny sandbox.** Proces nadal działa z uprawnieniami konta użytkownika i może próbować czytać pliki, łączyć się z siecią lub uruchamiać inne programy. Oczyszczone środowisko i limity zasobów nie stanowią granicy bezpieczeństwa. Uruchamiaj wyłącznie kod, który przejrzałeś i któremu ufasz. Nie zatwierdzaj nieznanych pluginów.

Obecny protokół jest synchroniczny request/response. Plugin nie dostaje bezpośrednio obiektu robota ani kluczy AI. Bezpieczne host API do kamery, pamięci i robota wymaga osobnego warstwowego interfejsu z walidacją uprawnień.

## Testy

```bash
python -m pytest -q tests/test_plugin_manager.py tests/test_plugin_runtime.py
python -m compileall -q desktop_app
node --check desktop_app/web/app.js
```
