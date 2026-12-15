"""Program huba: Głowa (kanał 2).

Porty A-D: cztery matryce 3x3 tworzące twarz 6x6.
Port E: silnik uszu.
"""

from pybricks.hubs import PrimeHub
from pybricks.parameters import Color, Port, Direction
from pybricks.pupdevices import ColorLightMatrix, Motor
from pybricks.tools import wait, StopWatch
from pybricks.messaging import BLERadio

MOJ_KANAL = 2
KANAL_GLOWNY = 0
CEL_WSZYSTKIE_HUBY = 6
NISKIE_NAPIECIE_MV = 7500
KRYTYCZNE_NAPIECIE_MV = 7000

KOMENDA_STOP = 0
KOMENDA_GEST = 1
KOMENDA_EMOCJA = 2
KOMENDA_WZROK = 3

hub = PrimeHub()
radio = BLERadio(broadcast_channel=MOJ_KANAL, observe_channels=[KANAL_GLOWNY])
uszy = Motor(Port.E, Direction.CLOCKWISE)

# Kolejność wzorów: lewa góra, prawa góra, lewy dół, prawy dół.
matryce = [
    ColorLightMatrix(Port.B),
    ColorLightMatrix(Port.C),
    ColorLightMatrix(Port.A),
    ColorLightMatrix(Port.D),
]

ostatni_numer_komendy = -1
zegar_ruchu = StopWatch()
aktywny_silnik = None
czas_ostatniego_ruchu = 0
silniki_reczne = [uszy]
wait(1500)
wiadomosc = radio.observe(KANAL_GLOWNY)
if isinstance(wiadomosc, tuple) and len(wiadomosc) == 5:
    ostatni_numer_komendy = wiadomosc[0]

R = Color.RED
O = Color.ORANGE
Y = Color.YELLOW
G = Color.GREEN
C = Color.CYAN
B = Color.BLUE
V = Color.VIOLET
M = Color.MAGENTA
W = Color.WHITE
_ = Color.NONE

# Zachowano wszystkie 15 wzorów z oryginalnego Huby/head.py.
emocje = {
    "zlosc": [
        [R, _, _, _, R, _, _, R, R],
        [_, _, R, _, R, _, R, R, _],
        [_, _, R, _, R, _, R, _, _],
        [R, _, _, _, R, _, _, _, R],
    ],
    "radosc": [
        [_, Y, _, Y, _, Y, _, _, _],
        [_, Y, _, Y, _, Y, _, _, _],
        [Y, _, _, _, Y, Y, _, _, Y],
        [_, _, Y, Y, Y, _, Y, _, _],
    ],
    "smutek": [
        [_, _, B, _, B, _, B, B, _],
        [B, _, _, _, B, _, _, B, B],
        [C, _, _, _, _, B, _, B, _],
        [_, _, _, B, _, _, _, B, _],
    ],
    "zdziwienie": [
        [_, W, _, _, C, _, _, C, _],
        [_, W, _, _, C, _, _, C, _],
        [_, _, W, _, W, _, _, _, W],
        [W, _, _, _, W, _, W, _, _],
    ],
    "zauroczenie": [
        [R, _, R, R, R, R, _, R, _],
        [R, _, R, R, R, R, _, R, _],
        [M, _, _, _, M, M, _, _, _],
        [_, _, M, M, M, _, _, _, _],
    ],
    "strach": [
        [_, V, V, V, W, V, _, V, V],
        [V, V, _, V, W, V, V, V, _],
        [_, _, _, _, V, _, V, _, V],
        [_, _, _, _, V, _, V, _, V],
    ],
    "wstret": [
        [G, _, _, _, G, _, G, G, _],
        [_, _, G, _, G, _, _, G, G],
        [_, _, _, _, G, G, G, _, _],
        [_, G, G, G, _, _, _, _, _],
    ],
    "wstyd": [
        [_, _, _, _, _, _, _, W, W],
        [_, _, _, _, _, _, W, W, _],
        [M, M, _, _, _, R * 0.6, _, _, _],
        [_, M, M, R * 0.6, _, _, _, _, _],
    ],
    "zazdrosc": [
        [_, _, _, G, G, G, _, Y, G],
        [_, _, _, G, G, G, _, Y, G],
        [_, _, _, _, G, G, _, _, _],
        [_, _, _, G, G, _, _, _, _],
    ],
    "duma": [
        [_, Y, Y, _, W, _, _, _, _],
        [Y, Y, _, _, W, _, _, _, _],
        [O, _, _, Y, Y, Y, _, Y, Y],
        [_, _, O, Y, Y, Y, Y, Y, _],
    ],
    "ulga": [
        [_, _, _, _, _, _, C, C, _],
        [_, _, _, _, _, _, _, C, C],
        [_, _, _, _, G * 0.7, G * 0.7, _, _, _],
        [_, _, _, G * 0.7, G * 0.7, _, _, _, _],
    ],
    "nadzieja": [
        [_, W, Y, _, Y, Y, _, _, _],
        [_, W, Y, _, Y, Y, _, _, _],
        [_, _, _, _, Y * 0.8, Y * 0.8, _, _, _],
        [_, _, _, Y * 0.8, Y * 0.8, _, _, _, _],
    ],
    "rozczarowanie": [
        [_, _, _, B * 0.6, B * 0.6, _, _, _, _],
        [_, _, _, _, B * 0.6, B * 0.6, _, _, _],
        [_, _, _, _, V * 0.5, V * 0.5, V * 0.5, _, _],
        [_, _, _, V * 0.5, V * 0.5, _, _, _, V * 0.5],
    ],
    "ekscytacja": [
        [Y, _, Y, _, W, _, Y, _, Y],
        [Y, _, Y, _, W, _, Y, _, Y],
        [O, R, R, _, R, R, _, O, O],
        [R, R, O, R, R, _, O, O, _],
    ],
    "nostalgia": [
        [_, _, _, O * 0.6, Y * 0.5, _, _, _, _],
        [_, _, _, _, Y * 0.5, O * 0.6, _, _, _],
        [V * 0.4, _, _, _, O * 0.5, O * 0.5, _, _, _],
        [_, _, V * 0.4, O * 0.5, O * 0.5, _, _, _, _],
    ],
}

# Stabilne ID protokołu. Nie zmieniaj kolejności bez zmiany main.py i bridge_pc.py.
KODY_EMOCJI = {
    0: "zlosc",
    1: "radosc",
    2: "smutek",
    3: "zdziwienie",
    4: "zauroczenie",
    5: "strach",
    6: "wstret",
    7: "wstyd",
    8: "zazdrosc",
    9: "duma",
    10: "ulga",
    11: "nadzieja",
    12: "rozczarowanie",
    13: "ekscytacja",
    14: "nostalgia",
}

NAZWY_EMOCJI = {nazwa: kod for kod, nazwa in KODY_EMOCJI.items()}
aktualna_emocja = "radosc"
aktualny_kierunek_wzroku = 0


def pokaz_stan_baterii(napiecie):
    if napiecie < KRYTYCZNE_NAPIECIE_MV:
        hub.light.on(Color.RED)
    elif napiecie < NISKIE_NAPIECIE_MV:
        hub.light.on(Color.YELLOW)
    else:
        hub.light.on(Color.GREEN)


def _przesun_wiersz(wiersz, przesuniecie):
    if przesuniecie < 0:
        return wiersz[1:] + [Color.NONE]
    if przesuniecie > 0:
        return [Color.NONE] + wiersz[:-1]
    return list(wiersz)


def _zastosuj_kierunek_wzroku(wzory):
    przesuniecie = 0
    if aktualny_kierunek_wzroku <= -35:
        przesuniecie = -1
    elif aktualny_kierunek_wzroku >= 35:
        przesuniecie = 1

    wynik = [list(czesc) for czesc in wzory]
    if przesuniecie:
        for indeks in (0, 1):
            for poczatek in (0, 3, 6):
                wiersz = wynik[indeks][poczatek:poczatek + 3]
                wynik[indeks][poczatek:poczatek + 3] = _przesun_wiersz(wiersz, przesuniecie)
    return wynik


def wyswietl_emocje(emocja):
    global aktualna_emocja
    if emocja not in emocje:
        print("Nieznana emocja:", emocja)
        return False

    wzory = emocje[emocja]
    if len(wzory) != 4 or any(len(czesc) != 9 for czesc in wzory):
        print("Nieprawidłowy wzór emocji:", emocja)
        return False

    aktualna_emocja = emocja
    wzory = _zastosuj_kierunek_wzroku(wzory)
    for indeks in range(4):
        matryce[indeks].on(wzory[indeks])
    print("Emocja:", emocja)
    return True


def ustaw_kierunek_wzroku(offset):
    global aktualny_kierunek_wzroku
    if not isinstance(offset, int) or not -100 <= offset <= 100:
        return False
    aktualny_kierunek_wzroku = offset
    return wyswietl_emocje(aktualna_emocja)


def zatrzymaj_silniki():
    uszy.hold()
    print("STOP: silnik uszu zatrzymany.")


def wykonaj_gest(numer_gestu):
    print("Odebrano gest:", numer_gestu, "(ruch niezaimplementowany).")


def ustaw_silnik_reczny(indeks, predkosc):
    global aktywny_silnik, czas_ostatniego_ruchu
    silnik = silniki_reczne[indeks]
    if predkosc == 0:
        silnik.hold()
        aktywny_silnik = None
        return
    if aktywny_silnik is not None and aktywny_silnik != silnik:
        aktywny_silnik.hold()
    silnik.run(predkosc)
    aktywny_silnik = silnik
    czas_ostatniego_ruchu = zegar_ruchu.time()


def sprawdz_bezczynnosc_silnika():
    global aktywny_silnik
    if aktywny_silnik is not None and zegar_ruchu.time() - czas_ostatniego_ruchu > 600:
        aktywny_silnik.hold()
        aktywny_silnik = None

def obsluz_komende(wiadomosc):
    global ostatni_numer_komendy
    if not isinstance(wiadomosc, tuple) or len(wiadomosc) != 5:
        return

    numer, cel, komenda, argument_1, argument_2 = wiadomosc
    if not isinstance(numer, int) or not 1 <= numer <= 255:
        return
    if numer == ostatni_numer_komendy:
        return
    ostatni_numer_komendy = numer

    if cel not in (MOJ_KANAL, CEL_WSZYSTKIE_HUBY):
        return

    if komenda == KOMENDA_STOP and argument_1 == 0 and argument_2 == 0:
        zatrzymaj_silniki()
    elif komenda == KOMENDA_GEST and argument_2 == 0:
        wykonaj_gest(argument_1)
    elif komenda == KOMENDA_EMOCJA and argument_2 == 0:
        emocja = KODY_EMOCJI.get(argument_1)
        if emocja is not None:
            wyswietl_emocje(emocja)
        else:
            print("Nieznany identyfikator emocji:", argument_1)
    elif komenda == KOMENDA_WZROK and argument_2 == 0:
        ustaw_kierunek_wzroku(argument_1)
    elif komenda == 4 and 0 <= argument_1 < len(silniki_reczne) and -300 <= argument_2 <= 300:
        ustaw_silnik_reczny(argument_1, argument_2)
    else:
        print("Nieobsługiwana komenda:", wiadomosc)


wyswietl_emocje(aktualna_emocja)

while True:
    sprawdz_bezczynnosc_silnika()
    napiecie = hub.battery.voltage()
    radio.broadcast(napiecie)
    pokaz_stan_baterii(napiecie)

    wiadomosc = radio.observe(KANAL_GLOWNY)
    if wiadomosc is not None:
        obsluz_komende(wiadomosc)

    wait(100)
