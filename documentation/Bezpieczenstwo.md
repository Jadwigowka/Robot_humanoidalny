# Bezpieczeństwo robota

## Aktualny stan

Obecna komenda STOP jest odbierana przez programy modułów, ale funkcja zatrzymania silników nie została jeszcze połączona z konkretnymi silnikami. Do czasu uzupełnienia mapy portów nie wolno traktować jej jako działającego zatrzymania awaryjnego.

## Wymagane zabezpieczenia przed uruchomieniem ruchu

1. **Niezależne odcięcie zasilania** – łatwo dostępne i możliwe do użycia bez komunikacji Bluetooth.
2. **STOP w każdym module** – zatrzymujący wszystkie silniki przypisane do danego huba.
3. **Watchdog** – wykrywający utratę komunikacji i przechodzący do bezpiecznego stanu.
4. **Ograniczenia ruchu** – limity kąta, prędkości i przyspieszenia dostosowane do mechaniki.
5. **Testy bez obciążenia** – pierwsze uruchomienia należy wykonywać przy zabezpieczonym robocie i ograniczonym zakresie ruchu.
6. **Kontrola mechaniczna** – sprawdzenie luzów, przewodów, punktów zakleszczenia i stabilności konstrukcji.

## Ważne ograniczenie

Bluetooth broadcast/observe nie zapewnia potwierdzenia, że komenda dotarła do każdego modułu ani że została wykonana. Nie może być jedyną warstwą bezpieczeństwa.

## Progi baterii

W kodzie przyjęto roboczo:

- poniżej 7500 mV – ostrzeżenie;
- poniżej 7000 mV – stan krytyczny.

Wartości trzeba zweryfikować pomiarami na używanych hubach i bateriach. Nie należy traktować ich jako uniwersalnych progów bezpieczeństwa.
