# Robot Studio i Marketplace pluginów

## Uruchomienie

Aplikacja wykorzystuje wyłącznie bibliotekę standardową Pythona:

```bash
python app.py
```

Następnie otwórz `http://127.0.0.1:8765`. Domyślnie panel jest dostępny wyłącznie na komputerze, na którym działa serwer. Port można zmienić przez `ROBOT_APP_PORT`.

## Co działa w tej wersji

- lokalny panel z pulpitem, katalogiem rozszerzeń i listą zainstalowanych pluginów;
- wyszukiwanie i filtrowanie katalogu;
- instalowanie, włączanie, wyłączanie i usuwanie lokalnych pakietów;
- manifest pluginu z kategorią, wersją, opisem i wymaganymi uprawnieniami;
- jawne przyznawanie uprawnień podczas włączania pluginu;
- zapis stanu pluginów w `~/.robot_humanoidalny/plugins/plugin_state.json`;
- testy walidacji, instalacji, uprawnień i usuwania.

## Format pluginu

Każdy pakiet zawiera plik `plugin.json`:

```json
{
  "id": "example-plugin",
  "name": "Example Plugin",
  "version": "1.0.0",
  "description": "Opis funkcji pluginu.",
  "category": "Narzędzia",
  "permissions": ["robot.read"]
}
```

Dozwolone uprawnienia: `camera.read`, `microphone.read`, `memory.read`, `memory.write`, `robot.read`, `robot.control`, `network.access`.

## Granice bezpieczeństwa tej wersji

Marketplace jest lokalnym katalogiem demonstracyjnym. Instalacja kopiuje pakiet do lokalnego katalogu, ale **nie uruchamia kodu pluginu**. Włączanie zapisuje zgodę użytkownika na zadeklarowane uprawnienia; nie daje jeszcze pluginowi rzeczywistego dostępu do urządzeń. To celowe: uruchamianie dowolnego kodu pobranego z internetu bez podpisów, izolacji i kontroli byłoby niebezpieczne, szczególnie przy sterowaniu fizycznym robotem.

Następny etap powinien dodać wersjonowany protokół pluginów, host uruchomieniowy z izolacją, podpisy pakietów, zdalny rejestr oraz integrację zatwierdzonych umiejętności z istniejącym AI i bridge'em robota. Operacje ruchu muszą pozostać za walidacją i niezależnym STOP.

## Testy

```bash
python -m pytest -q tests/test_plugin_manager.py
python -m compileall -q desktop_app app.py
```
