"""Główny hub robota humanoidalnego.

Lewy przycisk  – wysłanie komendy STOP do wszystkich modułów.
Prawy przycisk – wysłanie komendy wykonania gestu nr 1.

Główny hub monitoruje również baterię pozostałych czterech hubów.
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

# Losowy numer początkowy zmniejsza ryzyko uznania pierwszej komendy
# po restarcie za powtórzenie poprzedniej komendy.
numer_komendy = randint(1, 200)
czas_od_sygnalu_s = ODSTEP_MIEDZY_SYGNALAMI_S
czas_od_sprawdzenia_baterii_ms = CZESTOTLIWOSC_SPRAWDZANIA_BATERII_MS


# -------------------- FUNKCJE --------------------

def wyslij_komende(cel, komenda, argument_1=0, argument_2=0):
    """Wysyła komendę w ustalonym formacie pięciu liczb."""
    global numer_komendy

    numer_komendy += 1
    if numer_komendy > 255:
        numer_komendy = 1

    wiadomosc = (numer_komendy, cel, komenda, argument_1, argument_2)
    radio.broadcast(wiadomosc)
    print("Wysłano komendę:", wiadomosc)

# -------------------- BRIDGE PC --------------------

pc_input = poll()
pc_input.register(stdin)

def pc_gotowy():
    """Informuje komputer, że hub może odebrać komendę."""
    stdout.buffer.write(b"R")


def obsluz_pc():
    """Odbiera komendę z komputera i przekazuje ją do modułów."""

    if not pc_input.poll(0):
        return

    dane = stdin.buffer.read(8)

    if len(dane) != 8 or dane[0] != ord("C"):
        return

    numer = dane[1]
    cel = dane[2]
    komenda = dane[3]

    argument_1, argument_2 = unpack("<hh", dane[4:8])

    if cel not in (1, 2, 3, 4, 6):
        stdout.buffer.write(bytes((ord("A"), numer, 1)))
        pc_gotowy()
        return

    try:
        wyslij_komende(cel, komenda, argument_1, argument_2)
        stdout.buffer.write(bytes((ord("A"), numer, 0)))

    except Exception:
        stdout.buffer.write(bytes((ord("A"), numer, 1)))

    pc_gotowy()

def obsluz_przyciski():
    """Odczytuje przyciski głównego huba i wysyła odpowiednie komendy."""
    wcisniete = hub.buttons.pressed()

    if Button.LEFT in wcisniete:
        wyslij_komende(CEL_WSZYSTKIE_HUBY, 0)
        print("Wysłano STOP do wszystkich hubów.")

        # Czekamy na zwolnienie przycisku, aby nie wysyłać wielu komend.
        while Button.LEFT in hub.buttons.pressed():
            wait(10)

    elif Button.RIGHT in wcisniete:
        wyslij_komende(CEL_WSZYSTKIE_HUBY, 1, 1)
        print("Wysłano gest nr 1 do wszystkich hubów.")

        while Button.RIGHT in hub.buttons.pressed():
            wait(10)


def sprawdz_baterie():
    """Znajduje najniższe napięcie i sprawdza dostępność modułów."""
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
    """Ustawia kolor światła i sygnał dźwiękowy zależnie od stanu baterii."""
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

pc_gotowy()

# -------------------- PĘTLA GŁÓWNA --------------------

while True:
    obsluz_przyciski()
    obsluz_pc()

    czas_od_sprawdzenia_baterii_ms += 100

    if czas_od_sprawdzenia_baterii_ms >= CZESTOTLIWOSC_SPRAWDZANIA_BATERII_MS:
        czas_od_sprawdzenia_baterii_ms = 0
        napiecie, brakujace_huby = sprawdz_baterie()
        pokaz_stan_baterii(napiecie, brakujace_huby)

    wait(100)
