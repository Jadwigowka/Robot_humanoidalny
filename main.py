
"""Główny hub robota humanoidalnego.

Lewy przycisk  – STOP dla wszystkich modułów.
Prawy przycisk – gest nr 1.
Hub monitoruje baterie pozostałych modułów i obsługuje bridge PC.
"""

from usys import stdin, stdout
from uselect import poll
from ustruct import unpack
from pybricks.hubs import PrimeHub
from pybricks.parameters import Button, Color
from pybricks.tools import wait
from pybricks.messaging import BLERadio
from urandom import randint


# -------------------- KONFIGURACJA --------------------
czas_od_pc_gotowosci_ms = 0
KANAL_GLOWNY = 0
KANALY_MODULOW = [1, 2, 3, 4]
CEL_WSZYSTKIE_HUBY = 6

NISKIE_NAPIECIE_MV = 7500
KRYTYCZNE_NAPIECIE_MV = 7000

CZESTOTLIWOSC_SPRAWDZANIA_BATERII_MS = 1000
ODSTEP_MIEDZY_SYGNALAMI_S = 30


# -------------------- INICJALIZACJA --------------------

hub = PrimeHub()

radio = BLERadio(
    broadcast_channel=KANAL_GLOWNY,
    observe_channels=KANALY_MODULOW
)

numer_komendy = randint(1, 200)
czas_od_sygnalu_s = ODSTEP_MIEDZY_SYGNALAMI_S
czas_od_sprawdzenia_baterii_ms = CZESTOTLIWOSC_SPRAWDZANIA_BATERII_MS

pc_input = poll()
pc_input.register(stdin)


# -------------------- KOMUNIKACJA MIĘDZY HUBAMI --------------------

def wyslij_komende(cel, komenda, argument_1=0, argument_2=0):
    """Wysyła komendę do wskazanego modułu lub wszystkich modułów."""
    global numer_komendy

    numer_komendy += 1

    if numer_komendy > 255:
        numer_komendy = 1

    wiadomosc = (
        numer_komendy,
        cel,
        komenda,
        argument_1,
        argument_2
    )

    radio.broadcast(wiadomosc)
    print("Wysłano komendę:", wiadomosc)


# -------------------- BRIDGE PC --------------------

def pc_wyslij(dane):
    """Wysyła surowe bajty do komputera."""
    stdout.buffer.write(dane)


def pc_gotowy():
    """Informuje komputer, że hub może odebrać kolejny pakiet."""
    pc_wyslij(b"R")


def pc_potwierdz(numer, status):
    """Wysyła potwierdzenie: A, numer komendy, status."""
    pc_wyslij(bytes((ord("A"), numer, status)))


def obsluz_pc():
    """Odbiera jeden binarny pakiet z komputera."""

    if not pc_input.poll(0):
        return

    dane = stdin.buffer.read(8)

    if len(dane) != 8:
        # Nie udało się odebrać kompletnego pakietu.
        pc_gotowy()
        return

    if dane[0] != ord("C"):
        pc_gotowy()
        return

    numer = dane[1]
    cel = dane[2]
    komenda = dane[3]

    argument_1, argument_2 = unpack("<hh", dane[4:8])

    try:
        if cel not in (1, 2, 3, 4, CEL_WSZYSTKIE_HUBY):
            raise ValueError("Nieprawidłowy cel.")

        # Aktualnie przez PC obsługujemy wyłącznie STOP.
        if komenda != 0:
            raise ValueError("Nieobsługiwana komenda.")

        if argument_1 != 0 or argument_2 != 0:
            raise ValueError("STOP nie przyjmuje argumentów.")

        wyslij_komende(cel, komenda, argument_1, argument_2)
        pc_potwierdz(numer, 0)

    except Exception as error:
        print("Błąd bridge PC:", error)
        pc_potwierdz(numer, 1)

    finally:
        pc_gotowy()


# -------------------- PRZYCISKI --------------------

poprzednie_przyciski = set()


def obsluz_przyciski():
    """Reaguje na nowe naciśnięcia bez blokowania pętli głównej."""
    global poprzednie_przyciski

    wcisniete = set(hub.buttons.pressed())

    if Button.LEFT in wcisniete and Button.LEFT not in poprzednie_przyciski:
        wyslij_komende(CEL_WSZYSTKIE_HUBY, 0)

    elif Button.RIGHT in wcisniete and Button.RIGHT not in poprzednie_przyciski:
        wyslij_komende(CEL_WSZYSTKIE_HUBY, 1, 1)

    poprzednie_przyciski = wcisniete

# -------------------- MONITOROWANIE BATERII --------------------

def sprawdz_baterie():
    """Sprawdza napięcie baterii i dostępność modułów."""

    najnizsze_napiecie = hub.battery.voltage()
    brakujace_huby = []

    for kanal in KANALY_MODULOW:
        napiecie = radio.observe(kanal)

        if napiecie is None:
            brakujace_huby.append(kanal)
            print("Brak aktualnych danych z kanału:", kanal)

        elif isinstance(napiecie, int):
            if napiecie < najnizsze_napiecie:
                najnizsze_napiecie = napiecie

        else:
            print("Nieprawidłowe dane baterii z kanału:", kanal)
            brakujace_huby.append(kanal)

    print("Najniższe napięcie:", najnizsze_napiecie, "mV")

    return najnizsze_napiecie, brakujace_huby


def pokaz_stan_baterii(napiecie, brakujace_huby):
    """Ustawia kolor światła zależnie od stanu baterii."""
    global czas_od_sygnalu_s

    czas_od_sygnalu_s += 1

    if napiecie < KRYTYCZNE_NAPIECIE_MV:
        hub.light.on(Color.RED)

        if czas_od_sygnalu_s >= ODSTEP_MIEDZY_SYGNALAMI_S:
            hub.speaker.beep(1200, 300)
            czas_od_sygnalu_s = 0

    elif napiecie < NISKIE_NAPIECIE_MV or brakujace_huby:
        hub.light.on(Color.YELLOW)

        if czas_od_sygnalu_s >= ODSTEP_MIEDZY_SYGNALAMI_S:
            hub.speaker.beep(800, 300)
            czas_od_sygnalu_s = 0

    else:
        hub.light.on(Color.GREEN)


# -------------------- PĘTLA GŁÓWNA --------------------

pc_gotowy()

while True:
    obsluz_przyciski()
    obsluz_pc()
    czas_od_pc_gotowosci_ms += 100

    if czas_od_pc_gotowosci_ms >= 500:
        czas_od_pc_gotowosci_ms = 0
        pc_gotowy()

        napiecie, brakujace_huby = sprawdz_baterie()
        pokaz_stan_baterii(napiecie, brakujace_huby)

    wait(100)
