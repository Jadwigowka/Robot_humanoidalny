"""Program huba: Głowa (kanał 2).

Hub wysyła napięcie swojej baterii do huba głównego i nasłuchuje
komend nadawanych na kanale 0.

Sprzęt tego huba: cztery matryce świetlne 3x3 (porty A–D) tworzące twarz 6x6
oraz silnik uszu (port E).
"""

from pybricks.hubs import PrimeHub
from pybricks.parameters import Color, Port, Direction
from pybricks.pupdevices import ColorLightMatrix, Motor
from pybricks.tools import wait
from pybricks.messaging import BLERadio


# -------------------- KONFIGURACJA --------------------

MOJ_KANAL = 2
KANAL_GLOWNY = 0
CEL_WSZYSTKIE_HUBY = 6

NISKIE_NAPIECIE_MV = 7500
KRYTYCZNE_NAPIECIE_MV = 7000

CZAS_OCZEKIWANIA_NA_RADIO_MS = 1500


# -------------------- INICJALIZACJA --------------------

hub = PrimeHub()
radio = BLERadio(
    broadcast_channel=MOJ_KANAL,
    observe_channels=[KANAL_GLOWNY]
)
uszy = Motor(Port.E, Direction.CLOCKWISE)   # port E: silnik uszu
# Matryce 3x3, razem twarz 6x6 (porty A–D):
matryca_lewa_dół = ColorLightMatrix(Port.A)
matryca_lewa_góra = ColorLightMatrix(Port.B)
matryca_prawa_góra = ColorLightMatrix(Port.C)
matryca_prawa_dół = ColorLightMatrix(Port.D)
# Kolejność dopasowana do wzorów w słowniku emocje:
# [0: lewa góra, 1: prawa góra, 2: lewy dół, 3: prawy dół]
matryce = [
    matryca_lewa_góra,
    matryca_prawa_góra,
    matryca_lewa_dół,
    matryca_prawa_dół,
]
# Zapamiętujemy ostatnią komendę widoczną przy uruchomieniu.
# Dzięki temu hub nie wykona ponownie starej komendy po restarcie.
ostatni_numer_komendy = -1
wait(CZAS_OCZEKIWANIA_NA_RADIO_MS)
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

emocje = {
    # Złość: skośne, gniewne brwi i zaciśnięte lub krzyczące usta
    "zlosc": [
        [R, _, _, _, R, _, _, R, R],  # lewe oko + brew opadająca do środka
        [_, _, R, _, R, _, R, R, _],  # prawe oko + brew opadająca do środka
        [_, _, R, _, R, _, R, _, _],  # lewy kącik ust (w dół)
        [R, _, _, _, R, _, _, _, R],  # prawy kącik ust (w dół)
    ],
    # Radość: radosne oczy w łuk i szeroki uśmiech
    "radosc": [
        [_, Y, _, Y, _, Y, _, _, _],  # lewe uśmiechnięte oko
        [_, Y, _, Y, _, Y, _, _, _],  # prawe uśmiechnięte oko
        [Y, _, _, _, Y, Y, _, _, Y],  # lewa strona uśmiechu
        [_, _, Y, Y, Y, _, Y, _, _],  # prawa strona uśmiechu
    ],
    # Smutek: opadające brwi, łzy i smutne usta
    "smutek": [
        [_, _, B, _, B, _, B, B, _],  # lewe smutne oko
        [B, _, _, _, B, _, _, B, B],  # prawe smutne oko
        [C, _, _, _, _, B, _, B, _],  # łza po lewej + lewa strona ust
        [_, _, _, B, _, _, _, B, _],  # prawa strona ust
    ],
    # Zdziwienie: uniesione brwi, szeroko otwarte oczy i usta w "O"
    "zdziwienie": [
        [_, W, _, _, C, _, _, C, _],  # lewe duże oko + brew
        [_, W, _, _, C, _, _, C, _],  # prawe duże oko + brew
        [_, _, W, _, W, _, _, _, W],  # lewa połowa ust "O"
        [W, _, _, _, W, _, W, _, _],  # prawa połowa ust "O"
    ],
    # Zauroczenie: oczy w kształcie serc i słodki uśmiech
    "zauroczenie": [
        [R, _, R, R, R, R, _, R, _],  # lewe oko-serce
        [R, _, R, R, R, R, _, R, _],  # prawe oko-serce
        [M, _, _, _, M, M, _, _, _],  # lewy rumieniec i uśmiech
        [_, _, M, M, M, _, _, _, _],  # prawy rumieniec i uśmiech
    ],
    # Strach: szeroko otwarte oczy i falujące, drżące usta
    "strach": [
        [_, V, V, V, W, V, _, V, V],  # lewe przerażone oko
        [V, V, _, V, W, V, V, V, _],  # prawe przerażone oko
        [_, _, _, _, V, _, V, _, V],  # lewa część drżących ust
        [_, _, _, _, V, _, V, _, V],  # prawa część drżących ust
    ],
    # Wstręt: zmrużone oczy i wykrzywione zielone usta
    "wstret": [
        [G, _, _, _, G, _, G, G, _],  # lewe zmrużone oko
        [_, _, G, _, G, _, _, G, G],  # prawe zmrużone oko
        [_, _, _, _, G, G, G, _, _],  # lewa strona wykrzywionych ust
        [_, G, G, G, _, _, _, _, _],  # prawa strona wykrzywionych ust
    ],
    # Wstyd: spuszczony wzrok, wyraźne rumieńce i mały uśmiech
    "wstyd": [
        [_, _, _, _, _, _, _, W, W],  # lewe oko patrzące w dół
        [_, _, _, _, _, _, W, W, _],  # prawe oko patrzące w dół
        [M, M, _, _, _, R * 0.6, _, _, _],  # lewy rumieniec + usta
        [_, M, M, R * 0.6, _, _, _, _, _],  # prawy rumieniec + usta
    ],
    # Zazdrość: zmrużone oczy patrzące w bok i krzywy grymas
    "zazdrosc": [
        [_, _, _, G, G, G, _, Y, G],  # lewe oko patrzące w prawo
        [_, _, _, G, G, G, _, Y, G],  # prawe oko patrzące w prawo
        [_, _, _, _, G, G, _, _, _],  # lewa strona ust
        [_, _, _, G, G, _, _, _, _],  # prawa strona ust
    ],
    # Duma: pewne siebie oczy i szeroki, dumny uśmiech
    "duma": [
        [_, Y, Y, _, W, _, _, _, _],  # lewe dumne oko z brwią
        [Y, Y, _, _, W, _, _, _, _],  # prawe dumne oko z brwią
        [O, _, _, Y, Y, Y, _, Y, Y],  # lewa połowa szerokiego uśmiechu
        [_, _, O, Y, Y, Y, Y, Y, _],  # prawa połowa szerokiego uśmiechu
    ],
    # Ulga: przymknięte spokojne oczy i lekki uśmiech
    "ulga": [
        [_, _, _, _, _, _, C, C, _],  # lewe przymknięte oko
        [_, _, _, _, _, _, _, C, C],  # prawe przymknięte oko
        [_, _, _, _, G * 0.7, G * 0.7, _, _, _],  # lewy spokojny uśmiech
        [_, _, _, G * 0.7, G * 0.7, _, _, _, _],  # prawy spokojny uśmiech
    ],
    # Nadzieja: lśniące oczy skierowane ku górze i delikatny uśmiech
    "nadzieja": [
        [_, W, Y, _, Y, Y, _, _, _],  # lewe lśniące oko
        [_, W, Y, _, Y, Y, _, _, _],  # prawe lśniące oko
        [_, _, _, _, Y * 0.8, Y * 0.8, _, _, _],  # lewa strona uśmiechu
        [_, _, _, Y * 0.8, Y * 0.8, _, _, _, _],  # prawa strona uśmiechu
    ],
    # Rozczarowanie: opadające powieki i smutna kreska ust
    "rozczarowanie": [
        [_, _, _, B * 0.6, B * 0.6, _, _, _, _],  # lewe przygaszone oko
        [_, _, _, _, B * 0.6, B * 0.6, _, _, _],  # prawe przygaszone oko
        [_, _, _, _, V * 0.5, V * 0.5, V * 0.5, _, _],  # lewa opadająca warga
        [_, _, _, V * 0.5, V * 0.5, _, _, _, V * 0.5],  # prawa opadająca warga
    ],
    # Ekscytacja: wielkie roziskrzone oczy i szeroko otwarte radosne usta
    "ekscytacja": [
        [Y, _, Y, _, W, _, Y, _, Y],  # lewe roziskrzone oko
        [Y, _, Y, _, W, _, Y, _, Y],  # prawe roziskrzone oko
        [O, R, R, _, R, R, _, O, O],  # lewa część otwartych radosnych ust
        [R, R, O, R, R, _, O, O, _],  # prawa część otwartych radosnych ust
    ],
    # Nostalgia: łagodne, lekko przymknięte oczy i ciepły, mały uśmiech
    "nostalgia": [
        [_, _, _, O * 0.6, Y * 0.5, _, _, _, _],  # lewe ciepłe oko
        [_, _, _, _, Y * 0.5, O * 0.6, _, _, _],  # prawe ciepłe oko
        [V * 0.4, _, _, _, O * 0.5, O * 0.5, _, _, _],  # lewy rumieniec i uśmiech
        [_, _, V * 0.4, O * 0.5, O * 0.5, _, _, _, _],  # prawy rumieniec i uśmiech
    ],
}



# -------------------- FUNKCJE --------------------

def pokaz_stan_baterii(napiecie):
    """Pokazuje stan baterii kolorem światła huba."""
    if napiecie < KRYTYCZNE_NAPIECIE_MV:
        hub.light.on(Color.RED)
    elif napiecie < NISKIE_NAPIECIE_MV:
        hub.light.on(Color.YELLOW)
    else:
        hub.light.on(Color.GREEN)

def wyswietl_emocje(emocja):
    """Pokazuje emocję na czterech matrycach."""
    print("Emocja:", emocja)
    if emocja in emocje:
        wzory = emocje[emocja]
        for i in range(4):
            # Zabezpieczenie przed pustą listą podczas testów
            if len(wzory[i]) == 9:
                matryce[i].on(wzory[i])
    else:
        print("Nieznana emocja:", emocja)

def zatrzymaj_silniki():
    """Zatrzymuje silnik tego huba (uszy, port E) i trzyma go w miejscu."""
    uszy.hold()
    print("STOP odebrany – silniki zatrzymane.")


def wykonaj_gest(numer_gestu):
    """Uruchamia gest o podanym numerze."""
    # TODO: Dodaj ruchy właściwe dla tego modułu.
    print("Odebrano gest:", numer_gestu)


def obsluz_komende(wiadomosc):
    """Sprawdza i wykonuje nową komendę skierowaną do tego huba."""
    global ostatni_numer_komendy

    if not isinstance(wiadomosc, tuple) or len(wiadomosc) != 5:
        return

    numer, cel, komenda, argument_1, argument_2 = wiadomosc

    # Numer komendy musi być liczbą z zakresu 1–255.
    if not isinstance(numer, int) or numer < 1 or numer > 255:
        return

    if numer == ostatni_numer_komendy:
        return

    ostatni_numer_komendy = numer

    if cel != MOJ_KANAL and cel != CEL_WSZYSTKIE_HUBY:
        return

    if komenda == 0:
        zatrzymaj_silniki()
    elif komenda == 1:
        wykonaj_gest(argument_1)
    else:
        print("Nieznany numer komendy:", komenda)


# -------------------- PĘTLA GŁÓWNA --------------------

while True:
    # Wysyłamy napięcie baterii w miliwoltach.
    napiecie = hub.battery.voltage()
    radio.broadcast(napiecie)
    pokaz_stan_baterii(napiecie)

    # Odczytujemy ostatnią aktualną wiadomość z huba głównego.
    wiadomosc = radio.observe(KANAL_GLOWNY)
    if wiadomosc is not None:
        obsluz_komende(wiadomosc)

    wait(100)