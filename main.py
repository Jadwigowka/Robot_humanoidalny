"""Główny hub robota humanoidalnego LEGO SPIKE Prime."""

from usys import stdin, stdout
from uselect import poll
from ustruct import unpack
from pybricks.hubs import PrimeHub
from pybricks.parameters import Button, Color
from pybricks.tools import wait
from pybricks.messaging import BLERadio
from urandom import randint

KANAL_GLOWNY = 0
KANALY_MODULOW = [1, 2, 3, 4]
KANAL_GLOWY = 2
CEL_WSZYSTKIE_HUBY = 6

NISKIE_NAPIECIE_MV = 7500
KRYTYCZNE_NAPIECIE_MV = 7000
CZESTOTLIWOSC_SPRAWDZANIA_BATERII_MS = 1000
ODSTEP_MIEDZY_SYGNALAMI_S = 30

KOMENDA_STOP = 0
KOMENDA_GEST = 1
KOMENDA_EMOCJA = 2
KOMENDA_WZROK = 3
LICZBA_EMOCJI = 15

hub = PrimeHub()
radio = BLERadio(broadcast_channel=KANAL_GLOWNY, observe_channels=KANALY_MODULOW)
numer_komendy = randint(1, 200)
czas_od_sygnalu_s = ODSTEP_MIEDZY_SYGNALAMI_S
czas_od_pc_gotowosci_ms = 0
pc_input = poll()
pc_input.register(stdin)
poprzednie_przyciski = set()


def wyslij_komende(cel, komenda, argument_1=0, argument_2=0):
    global numer_komendy
    numer_komendy = numer_komendy % 255 + 1
    wiadomosc = (numer_komendy, cel, komenda, argument_1, argument_2)
    radio.broadcast(wiadomosc)
    print("Wysłano komendę:", wiadomosc)


def pc_wyslij(dane):
    stdout.buffer.write(dane)


def pc_gotowy():
    pc_wyslij(b"R")


def pc_potwierdz(numer, status):
    pc_wyslij(bytes((ord("A"), numer, status)))


def waliduj_komende_pc(cel, komenda, argument_1, argument_2):
    if cel not in (1, 2, 3, 4, CEL_WSZYSTKIE_HUBY):
        return False

    if komenda == KOMENDA_STOP:
        return argument_1 == 0 and argument_2 == 0

    # Sterowanie ręczne: indeks silnika i prędkość w zakresie -300..300.
    if komenda == 4:
        liczba_silnikow = {1: 3, 2: 1, 3: 4, 4: 4}
        return cel in liczba_silnikow and 0 <= argument_1 < liczba_silnikow[cel] and -300 <= argument_2 <= 300

    # Pozycjonowanie barku i łokcia podczas Motion Tracking.
    if komenda == 5:
        return cel in (3, 4) and argument_1 in (0, 3) and -90 <= argument_2 <= 90

    # Mimika i spojrzenie są dostępne wyłącznie na głowie (kanał 2).
    if cel != KANAL_GLOWY or argument_2 != 0:
        return False

    if komenda == KOMENDA_EMOCJA:
        return 0 <= argument_1 < LICZBA_EMOCJI

    if komenda == KOMENDA_WZROK:
        return -100 <= argument_1 <= 100

    return False


def obsluz_pc():
    if not pc_input.poll(0):
        return

    dane = stdin.buffer.read(8)
    if len(dane) != 8 or dane[0] != ord("C"):
        pc_gotowy()
        return

    numer, cel, komenda = dane[1], dane[2], dane[3]
    argument_1, argument_2 = unpack("<hh", dane[4:8])

    try:
        if not waliduj_komende_pc(cel, komenda, argument_1, argument_2):
            raise ValueError("Nieprawidłowa lub nieobsługiwana komenda.")
        wyslij_komende(cel, komenda, argument_1, argument_2)
        pc_potwierdz(numer, 0)
    except Exception as error:
        print("Błąd bridge PC:", error)
        pc_potwierdz(numer, 1)
    finally:
        pc_gotowy()


def obsluz_przyciski():
    global poprzednie_przyciski
    wcisniete = set(hub.buttons.pressed())

    if Button.LEFT in wcisniete and Button.LEFT not in poprzednie_przyciski:
        wyslij_komende(CEL_WSZYSTKIE_HUBY, KOMENDA_STOP)
    elif Button.RIGHT in wcisniete and Button.RIGHT not in poprzednie_przyciski:
        wyslij_komende(CEL_WSZYSTKIE_HUBY, KOMENDA_GEST, 1)

    poprzednie_przyciski = wcisniete


def sprawdz_baterie():
    najnizsze_napiecie = hub.battery.voltage()
    brakujace_huby = []
    for kanal in KANALY_MODULOW:
        napiecie = radio.observe(kanal)
        if isinstance(napiecie, int):
            najnizsze_napiecie = min(najnizsze_napiecie, napiecie)
        else:
            brakujace_huby.append(kanal)
    return najnizsze_napiecie, brakujace_huby


def pokaz_stan_baterii(napiecie, brakujace_huby):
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
