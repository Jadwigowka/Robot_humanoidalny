"""Program huba: Głowa (kanał 2) z priorytetem BLERadio i autonomicznymi zachowaniami.

Porty matryc (zgodnie z układem 6x6):
- Port.B: lewa góra (lewe oko)
- Port.C: prawa góra (prawe oko)
- Port.A: lewy dół (lewa strona ust)
- Port.D: prawy dół (prawa strona ust)

Porty silników:
- Port.E: uszy (obowiązkowy)
- Port.F: obrót głowy (opcjonalny - bezpieczny zakres +-130 stopni)
"""

from pybricks.hubs import PrimeHub
from pybricks.parameters import Color, Port, Direction, Button
from pybricks.pupdevices import ColorLightMatrix, Motor
from pybricks.tools import wait, StopWatch
from pybricks.messaging import BLERadio
from random import choice, randint

# ==========================================
# USTAWIENIA PROTOKOŁU BLE (PRIORYTET)
# ==========================================
MOJ_KANAL = 2
KANAL_GLOWNY = 0
CEL_WSZYSTKIE_HUBY = 6
NISKIE_NAPIECIE_MV = 7500
KRYTYCZNE_NAPIECIE_MV = 7000

KOMENDA_STOP = 0
KOMENDA_GEST = 1
KOMENDA_EMOCJA = 2
KOMENDA_WZROK = 3
KOMENDA_SILNIK_RECZNY = 4

# Czas po odebraniu komendy z radia, przez który autonomiczne zachowania ustępują miejsca rozkazom
CZAS_BLOKADY_PO_KOMENDZIE_MS = 8000

# ==========================================
# USTAWIENIA ZACHOWAŃ AUTONOMICZNYCH
# ==========================================
GLOSNOSC = 50                 # Głośność głośnika (0 - 100)
MIN_PRZERWA_DZWIEKOW = 6000   # Min. przerwa między autonomicznymi dźwiękami (ms)
MAX_PRZERWA_DZWIEKOW = 12000  # Max. przerwa między autonomicznymi dźwiękami (ms)
PROG_WSTRZASU = 6500          # Czułość potrząsania (mniej = czulszy)
AUTODIAGNOSTYKA_NA_STARCIE = True

# ==========================================
# INICJALIZACJA SPRZĘTU I RADIA
# ==========================================
hub = PrimeHub()
hub.speaker.volume(GLOSNOSC)

radio = BLERadio(broadcast_channel=MOJ_KANAL, observe_channels=[KANAL_GLOWNY])

# Kolejność matryc zgodna z drugim skryptem: lewa góra, prawa góra, lewy dół, prawy dół
matryca_lg = ColorLightMatrix(Port.B)
matryca_pg = ColorLightMatrix(Port.C)
matryca_ld = ColorLightMatrix(Port.A)
matryca_pd = ColorLightMatrix(Port.D)
matryce = [matryca_lg, matryca_pg, matryca_ld, matryca_pd]

uszy = Motor(Port.E, Direction.CLOCKWISE)

try:
    glowa = Motor(Port.F)
except OSError:
    glowa = None

# ==========================================
# KOLORY I PALETY
# ==========================================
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

W_EYE = Color(0, 0, 45)          # Miękka biel (oczy w trybie czuwania)
W_BLINK = Color(0, 0, 20)        # Ciemniejszy szary (powieka przy mruganiu)
W_BRIGHT = Color(0, 0, 100)      # Pełna biel
M_DIM = Color(330, 100, 35)      # Łagodna magenta (usta w trybie czuwania)
Y_BRIGHT = Color(60, 100, 100)   # Złocisty żółty (przycisk Radość)
R_BRIGHT = Color(0, 100, 100)    # Ognista czerwień (przycisk Złość)

DIZZY_PARY = [
    (Color(120, 100, 100), Color(120, 100, 30)),
    (Color(280, 100, 100), Color(280, 100, 30)),
    (Color(180, 100, 100), Color(180, 100, 30)),
    (Color(60,  100, 100), Color(60,  100, 30)),
    (Color(320, 100, 100), Color(320, 100, 30)),
]

PIERSCIEN_3X3 = [0, 1, 2, 5, 8, 7, 6, 3]

# ==========================================
# 15 EMOCJI Z PROTOKOŁU BLE (PRIORYTET)
# ==========================================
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

# ==========================================
# KLATKI ANIMACJI AUTONOMICZNYCH
# ==========================================
OCZY_STANDARD_KLATKI = {
    "prosto": {
        "LG": [_, _, _,  _, W_EYE, W_EYE,  _, W_EYE, W_EYE],
        "PG": [_, _, _,  W_EYE, W_EYE, _,  W_EYE, W_EYE, _],
    },
    "lewo": {
        "LG": [_, _, _,  W_EYE, W_EYE, _,  W_EYE, W_EYE, _],
        "PG": [_, _, _,  W_EYE, W_EYE, _,  W_EYE, W_EYE, _],
    },
    "prawo": {
        "LG": [_, _, _,  _, W_EYE, W_EYE,  _, W_EYE, W_EYE],
        "PG": [_, _, _,  _, W_EYE, W_EYE,  _, W_EYE, W_EYE],
    },
}

OCZY_PRZYMRUZONE = {
    "prosto": {
        "LG": [_, _, _,  _, W_BLINK, W_BLINK,  _, _, _],
        "PG": [_, _, _,  W_BLINK, W_BLINK, _,  _, _, _],
    },
    "lewo": {
        "LG": [_, _, _,  W_BLINK, W_BLINK, _,  _, _, _],
        "PG": [_, _, _,  W_BLINK, W_BLINK, _,  _, _, _],
    },
    "prawo": {
        "LG": [_, _, _,  _, W_BLINK, W_BLINK,  _, _, _],
        "PG": [_, _, _,  _, W_BLINK, W_BLINK,  _, _, _],
    },
}

USTA_STANDARD_SPOKOJNE = (
    [_, _, _,  _, M_DIM, M_DIM,  _, _, _],
    [_, _, _,  M_DIM, M_DIM, _,  _, _, _],
)

USTA_MOWA_KLATKI = [
    ([_, _, _,  _, M_DIM, M_DIM,  _, _, _], [_, _, _,  M_DIM, M_DIM, _,  _, _, _]),
    ([_, _, _,  M_DIM, M_DIM, M_DIM,  _, _, _], [_, _, _,  M_DIM, M_DIM, M_DIM,  _, _, _]),
    ([_, _, _,  _, M_DIM, M_DIM,  _, M_DIM, M_DIM], [_, _, _,  M_DIM, M_DIM, _,  M_DIM, M_DIM, _]),
]

OCZY_PRZYCISK_RADOSC = {
    "LG": [_, Y_BRIGHT, Y_BRIGHT,  Y_BRIGHT, _, Y_BRIGHT,  _, _, _],
    "PG": [Y_BRIGHT, Y_BRIGHT, _,  Y_BRIGHT, _, Y_BRIGHT,  _, _, _],
}
USTA_PRZYCISK_RADOSC = [
    ([_, _, _,  Y_BRIGHT, _, _,  _, Y_BRIGHT, Y_BRIGHT], [_, _, _,  _, _, Y_BRIGHT,  Y_BRIGHT, Y_BRIGHT, _]),
    ([_, _, _,  _, Y_BRIGHT, _,  Y_BRIGHT, Y_BRIGHT, _], [_, _, _,  _, Y_BRIGHT, _,  _, Y_BRIGHT, Y_BRIGHT]),
]

OCZY_PRZYCISK_ZLOSC = {
    "LG": [R_BRIGHT, R_BRIGHT, _,  _, R_BRIGHT, R_BRIGHT,  _, _, _],
    "PG": [_, R_BRIGHT, R_BRIGHT,  R_BRIGHT, R_BRIGHT, _,  _, _, _],
}
USTA_PRZYCISK_ZLOSC = [
    ([_, _, _,  R_BRIGHT, R_BRIGHT, R_BRIGHT,  _, _, _], [_, _, _,  R_BRIGHT, R_BRIGHT, R_BRIGHT,  _, _, _]),
    ([_, _, _,  _, _, _,  R_BRIGHT, R_BRIGHT, R_BRIGHT], [_, _, _,  _, _, _,  R_BRIGHT, R_BRIGHT, R_BRIGHT]),
]

JINGLE_BELLS_DLUGI = [
    "E5/8", "E5/8", "E5/4", "E5/8", "E5/8", "E5/4", "E5/8", "G5/8", "C5/8", "D5/8", "E5/2",
    "F5/8", "F5/8", "F5/8", "F5/8", "F5/4", "E5/8", "E5/8", "E5/8", "E5/8", "D5/8", "D5/8", "E5/8", "D5/4", "G5/4",
    "E5/8", "E5/8", "E5/4", "E5/8", "E5/8", "E5/4", "E5/8", "G5/8", "C5/8", "D5/8", "E5/2",
    "F5/8", "F5/8", "F5/8", "F5/8", "F5/4", "E5/8", "E5/8", "G5/8", "G5/8", "F5/8", "D5/8", "C5/2",
]

PIRACI_Z_KARAIBOW = [
    "A4/8", "C5/8",
    "D5/4", "D5/4", "D5/8", "E5/8",
    "F5/4", "F5/4", "F5/8", "G5/8",
    "E5/4", "E5/4", "D5/8", "C5/8",
    "C5/8", "D5/4", "R/8", "A4/8", "C5/8",
    "D5/4", "D5/4", "D5/8", "E5/8",
    "F5/4", "F5/4", "F5/8", "G5/8",
    "E5/4", "E5/4", "D5/8", "C5/8",
    "D5/4", "R/4", "A4/8", "C5/8",
    "D5/4", "D5/4", "D5/8", "F5/8",
    "G5/4", "G5/4", "G5/8", "A5/8",
    "Bb5/4", "Bb5/4", "A5/8", "G5/8",
    "A5/8", "D5/4", "R/8", "D5/8", "E5/8",
    "F5/4", "F5/4", "G5/4",
    "A5/8", "D5/4", "R/8", "D5/8", "F5/8",
    "E5/4", "E5/4", "D5/8", "C#5/8",
    "D5/2",
]

# ==========================================
# ZMIENNE STANU I SYNCHRONIZACJA BLE
# ==========================================
stoper = StopWatch()
zegar_ruchu = StopWatch()

ostatni_numer_komendy = -1
aktywny_silnik = None
czas_ostatniego_ruchu = 0
silniki_reczne = [uszy]

aktualna_emocja = "radosc"
aktualny_kierunek_wzroku = 0
blokada_autonomii_do = 0
przerwano_przez_ble = False

aktywny_tryb_lokalny = "standard"
czas_wyzwolenia_lokalnego = 0
czas_trwania_lokalnego = 5200

czas_ostatniej_klatki_ust = 0
aktualna_klatka_ust = 0
interwal_animacji_ust = 350

obecny_kierunek_oczu = "prosto"
czas_ostatniego_mrugniecia = 0
interwal_mrugania = 4000
faza_mrugania = 0
start_fazy_mrugania = 0

czas_ostatniego_ruchu_uszu = 0
losowy_interwal_ruchu_uszu = 3000

czas_ostatniego_ruchu_glowy = 0
losowy_interwal_ruchu_glowy = 4000

czas_ostatniej_aktywnosci = 0
losowy_interwal_aktywnosci = randint(MIN_PRZERWA_DZWIEKOW, MAX_PRZERWA_DZWIEKOW)


# ==========================================
# FUNKCJE POMOCNICZE SILNIKÓW I MATRYC
# ==========================================
def rusz_uszy(predkosc, kat, wait=False):
    uszy.run_target(predkosc, kat, wait=wait)


def rusz_glowe(predkosc, kat, wait=False):
    if glowa is not None:
        glowa.run_target(predkosc, kat, wait=wait)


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
    print("Emocja BLE:", emocja)
    return True


def ustaw_kierunek_wzroku(offset):
    global aktualny_kierunek_wzroku
    if not isinstance(offset, int) or not -100 <= offset <= 100:
        return False
    aktualny_kierunek_wzroku = offset
    return wyswietl_emocje(aktualna_emocja)


def zatrzymaj_silniki():
    global aktywny_silnik
    uszy.hold()
    if glowa is not None:
        glowa.hold()
    aktywny_silnik = None
    print("STOP: silniki zatrzymane.")


def wykonaj_gest(numer_gestu):
    print("Odebrano gest:", numer_gestu)
    if numer_gestu == 1:
        rusz_uszy(350, 45, wait=False)
    elif numer_gestu == 2:
        rusz_uszy(350, -45, wait=False)
    else:
        rusz_uszy(250, 0, wait=False)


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


# ==========================================
# OBSŁUGA PRIORYTETOWYCH KOMEND BLE
# ==========================================
def obsluz_komende(wiadomosc):
    global ostatni_numer_komendy, blokada_autonomii_do, aktywny_tryb_lokalny, faza_mrugania

    if not isinstance(wiadomosc, tuple) or len(wiadomosc) != 5:
        return False

    numer, cel, komenda, argument_1, argument_2 = wiadomosc
    if not isinstance(numer, int) or not 1 <= numer <= 255:
        return False
    if numer == ostatni_numer_komendy:
        return False
    ostatni_numer_komendy = numer

    if cel not in (MOJ_KANAL, CEL_WSZYSTKIE_HUBY):
        return False

    # Każda ważna komenda dla tego huba natychmiast przerywa tryb autonomiczny
    aktywny_tryb_lokalny = "standard"
    faza_mrugania = 0
    blokada_autonomii_do = stoper.time() + CZAS_BLOKADY_PO_KOMENDZIE_MS

    if komenda == KOMENDA_STOP and argument_1 == 0 and argument_2 == 0:
        zatrzymaj_silniki()
        blokada_autonomii_do = 0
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
    elif komenda == KOMENDA_SILNIK_RECZNY and 0 <= argument_1 < len(silniki_reczne) and -300 <= argument_2 <= 300:
        ustaw_silnik_reczny(argument_1, argument_2)
    else:
        print("Nieobsługiwana komenda:", wiadomosc)

    return True


def sprawdz_priorytet_ble():
    """Sprawdza kanał główny i aktualizuje telemetrię. Zwraca True, jeśli nadeszła nowa komenda."""
    global przerwano_przez_ble
    napiecie = hub.battery.voltage()
    radio.broadcast(napiecie)
    pokaz_stan_baterii(napiecie)

    wiadomosc = radio.observe(KANAL_GLOWNY)
    if wiadomosc is not None and obsluz_komende(wiadomosc):
        przerwano_przez_ble = True
        return True
    return False


def czekaj_z_priorytetem_ble(czas_ms):
    """Nieblokujące oczekiwanie z ciągłym nasłuchem komend BLE."""
    start = stoper.time()
    while stoper.time() - start < czas_ms:
        if sprawdz_priorytet_ble():
            return True
        wait(15)
    return False


# ==========================================
# SILNIK DŹWIĘKÓW I ANIMACJI AUTONOMICZNYCH
# ==========================================
def glissando(start_hz, koniec_hz, kroki=8, czas_kroku=20):
    krok_hz = (koniec_hz - start_hz) / kroki
    for i in range(kroki):
        if sprawdz_priorytet_ble():
            return
        freq = int(start_hz + krok_hz * i)
        if freq < 105:
            freq = 105
        hub.speaker.beep(freq, czas_kroku)


def tryl(freq1, freq2, powtorzenia=6, czas=18):
    for _ in range(powtorzenia):
        if sprawdz_priorytet_ble():
            return
        hub.speaker.beep(freq1, czas)
        hub.speaker.beep(freq2, czas)


def usta_mowa(nr_klatki):
    klatka = USTA_MOWA_KLATKI[nr_klatki % len(USTA_MOWA_KLATKI)]
    matryca_ld.on(klatka[0])
    matryca_pd.on(klatka[1])


def usta_spokoj():
    matryca_ld.on(USTA_STANDARD_SPOKOJNE[0])
    matryca_pd.on(USTA_STANDARD_SPOKOJNE[1])


def ustaw_oczy_standard(kierunek):
    matryca_lg.on(OCZY_STANDARD_KLATKI[kierunek]["LG"])
    matryca_pg.on(OCZY_STANDARD_KLATKI[kierunek]["PG"])


def ustaw_oczy_przymruzone(kierunek):
    matryca_lg.on(OCZY_PRZYMRUZONE[kierunek]["LG"])
    matryca_pg.on(OCZY_PRZYMRUZONE[kierunek]["PG"])


def klatka_wir(k, kolor_glowny, kolor_ogon, odwrotnie=False):
    piksele = [_] * 9
    if not odwrotnie:
        p1 = PIERSCIEN_3X3[k % 8]
        p2 = PIERSCIEN_3X3[(k - 1) % 8]
        p3 = PIERSCIEN_3X3[(k - 2) % 8]
    else:
        p1 = PIERSCIEN_3X3[(-k) % 8]
        p2 = PIERSCIEN_3X3[(-k + 1) % 8]
        p3 = PIERSCIEN_3X3[(-k + 2) % 8]
    piksele[p3] = kolor_ogon
    piksele[p2] = kolor_ogon
    piksele[p1] = kolor_glowny
    return piksele


def usta_szalenstwo(k, kolor):
    if k % 3 == 0:
        ld = [_, _, _,  kolor, _, kolor,  _, kolor, _]
        pd = [_, _, _,  _, kolor, _,  kolor, _, kolor]
    elif k % 3 == 1:
        ld = [_, _, _,  _, kolor, _,  kolor, _, kolor]
        pd = [_, _, _,  kolor, _, kolor,  _, kolor, _]
    else:
        ld = [choice([_, kolor]) for _ in range(9)]
        pd = [choice([_, kolor]) for _ in range(9)]
    matryca_ld.on(ld)
    matryca_pd.on(pd)


# ==========================================
# REAKCJA NA POTRZĄŚNIĘCIE (Z PRZERWANIEM BLE)
# ==========================================
def akcja_zawroty_glowy():
    print("Aaa! Kręci mi się w głowie!")
    cele_glowy = [-105, 100, -80, 70]
    cele_uszu = [85, -45, 75, -35]
    fala_dzwieku = [320, 580, 780, 460]

    for k in range(16):
        if sprawdz_priorytet_ble():
            return
        kolor_gl, kolor_og = DIZZY_PARY[k % len(DIZZY_PARY)]
        matryca_lg.on(klatka_wir(k, kolor_gl, kolor_og, odwrotnie=False))
        matryca_pg.on(klatka_wir(k, kolor_gl, kolor_og, odwrotnie=True))
        usta_szalenstwo(k, kolor_gl)

        if k % 4 == 0:
            idx = (k // 4) % len(cele_glowy)
            rusz_glowe(400, cele_glowy[idx], wait=False)
            rusz_uszy(350, cele_uszu[idx], wait=False)

        hub.speaker.beep(fala_dzwieku[k % 4] + (k % 3) * 45, 55)

    rusz_glowe(160, -35, wait=False)
    rusz_uszy(120, -45, wait=False)
    fiolet_gl, fiolet_og = DIZZY_PARY[1]

    for k in range(8):
        if sprawdz_priorytet_ble():
            return
        matryca_lg.on(klatka_wir(k, fiolet_gl, fiolet_og, odwrotnie=False))
        matryca_pg.on(klatka_wir(k, fiolet_gl, fiolet_og, odwrotnie=True))
        usta_szalenstwo(k % 2, fiolet_og)

        if k == 4:
            rusz_glowe(150, 25, wait=False)

        freq = 440 - k * 38
        czas = 75 + k * 22
        hub.speaker.beep(freq, czas)

    ustaw_oczy_przymruzone("prosto")
    usta_spokoj()

    for _ in range(2):
        if sprawdz_priorytet_ble():
            return
        rusz_glowe(750, -25, wait=False)
        rusz_uszy(600, 35, wait=False)
        hub.speaker.beep(220, 45)
        if czekaj_z_priorytetem_ble(55):
            return
        rusz_glowe(750, 25, wait=False)
        rusz_uszy(600, 0, wait=False)
        hub.speaker.beep(290, 45)
        if czekaj_z_priorytetem_ble(55):
            return

    rusz_glowe(220, 0, wait=False)
    rusz_uszy(200, 0, wait=False)
    if czekaj_z_priorytetem_ble(250):
        return

    ustaw_oczy_standard("prosto")
    usta_spokoj()


# ==========================================
# ŚPIEWANIE I ZACHOWANIA W BEZCZYNNOŚCI
# ==========================================
def spiewaj_melodie(nuty, tempo=155, tancz=False):
    for i, nuta in enumerate(nuty):
        if sprawdz_priorytet_ble():
            return
        usta_mowa(i)

        if tancz:
            if i % 4 == 0:
                kat_glowy = choice([-80, 80])
                kat_uszu = choice([-40, 40])
                rusz_glowe(280, kat_glowy, wait=False)
                rusz_uszy(220, kat_uszu, wait=False)
                kier = "prawo" if kat_glowy < 0 else "lewo"
                ustaw_oczy_standard(kier)
            elif i % 4 == 2:
                rusz_glowe(280, 0, wait=False)
                rusz_uszy(220, 0, wait=False)
                ustaw_oczy_standard("prosto")

        hub.speaker.play_notes([nuta], tempo)

    usta_spokoj()
    if tancz:
        rusz_glowe(220, 0, wait=False)
        rusz_uszy(200, 0, wait=False)
        ustaw_oczy_standard("prosto")


def akcja_ziewanie(kierunek_oczu):
    print("Robot ziewa...")
    ustaw_oczy_przymruzone(kierunek_oczu)
    matryca_ld.on([_, _, _,  _, M_DIM, M_DIM,  _, M_DIM, M_DIM])
    matryca_pd.on([_, _, _,  M_DIM, M_DIM, _,  M_DIM, M_DIM, _])

    rusz_glowe(120, -45, wait=False)
    rusz_uszy(80, -50, wait=False)

    glissando(260, 500, 8, 25)
    glissando(500, 125, 22, 35)
    tryl(115, 135, 5, 24)

    if przerwano_przez_ble:
        return

    rusz_glowe(140, 0, wait=False)
    rusz_uszy(120, 0, wait=False)
    ustaw_oczy_standard("prosto")
    usta_spokoj()
    czekaj_z_priorytetem_ble(400)


def akcja_gadanie():
    print("Robot gada po swojemu...")
    wzorzec = choice([1, 2, 3, 4])

    if wzorzec == 1:
        usta_mowa(1)
        glissando(220, 520, 8, 18)
        usta_mowa(2)
        tryl(460, 530, 5, 16)
        usta_mowa(0)
        if czekaj_z_priorytetem_ble(60):
            return
        usta_mowa(1)
        glissando(380, 190, 8, 18)
        usta_mowa(2)
        tryl(180, 250, 6, 18)
        usta_mowa(1)
        glissando(240, 440, 7, 20)

    elif wzorzec == 2:
        usta_mowa(1)
        tryl(175, 310, 6, 16)
        usta_mowa(0)
        if czekaj_z_priorytetem_ble(65):
            return
        usta_mowa(2)
        glissando(190, 430, 9, 18)
        usta_mowa(1)
        glissando(430, 165, 9, 18)
        usta_mowa(0)
        if czekaj_z_priorytetem_ble(55):
            return
        usta_mowa(2)
        hub.speaker.beep(290, 45)
        hub.speaker.beep(215, 45)
        usta_mowa(1)
        tryl(155, 210, 7, 18)

    elif wzorzec == 3:
        usta_mowa(1)
        glissando(180, 380, 10, 20)
        usta_mowa(2)
        glissando(380, 250, 7, 18)
        usta_mowa(0)
        if czekaj_z_priorytetem_ble(75):
            return
        usta_mowa(1)
        tryl(240, 310, 5, 18)
        usta_mowa(2)
        glissando(260, 590, 11, 22)
        tryl(540, 600, 3, 16)

    elif wzorzec == 4:
        usta_mowa(2)
        glissando(450, 175, 10, 18)
        usta_mowa(1)
        tryl(155, 225, 7, 18)
        usta_mowa(0)
        if czekaj_z_priorytetem_ble(65):
            return
        usta_mowa(2)
        glissando(195, 410, 8, 18)
        usta_mowa(1)
        hub.speaker.beep(330, 45)
        if czekaj_z_priorytetem_ble(35):
            return
        usta_mowa(2)
        glissando(330, 145, 11, 22)

    if not przerwano_przez_ble:
        usta_spokoj()


def akcja_mruczenie():
    print("Robot mruczy...")
    usta_mowa(1)
    tryl(115, 148, 8, 22)
    usta_mowa(0)
    if czekaj_z_priorytetem_ble(50):
        return
    usta_mowa(2)
    glissando(130, 205, 8, 22)
    usta_mowa(1)
    tryl(140, 175, 7, 22)
    usta_mowa(2)
    glissando(165, 110, 8, 24)
    if not przerwano_przez_ble:
        usta_spokoj()


# ==========================================
# CHOREOGRAFIE DLA PRZYCISKÓW LOKALNYCH
# ==========================================
def choreografia_radosc():
    wariant = choice([1, 2, 3])
    if wariant == 1:
        for _ in range(2):
            glissando(380, 650, 6, 16)
            tryl(520, 680, 4, 15)
            if czekaj_z_priorytetem_ble(40):
                return
        rusz_uszy(130, 80, wait=False)
        rusz_glowe(240, -125, wait=False)
        if czekaj_z_priorytetem_ble(800):
            return
        rusz_uszy(130, -40, wait=False)
        rusz_glowe(240, 125, wait=False)
        if czekaj_z_priorytetem_ble(1050):
            return
        for _ in range(2):
            rusz_glowe(280, 0, wait=False)
            rusz_uszy(200, 30, wait=False)
            if czekaj_z_priorytetem_ble(260):
                return
            rusz_uszy(200, -30, wait=False)
            if czekaj_z_priorytetem_ble(260):
                return
    elif wariant == 2:
        glissando(300, 780, 10, 16)
        tryl(660, 820, 6, 15)
        glissando(540, 920, 8, 16)
        for _ in range(3):
            rusz_glowe(450, -65, wait=False)
            rusz_uszy(450, -45, wait=False)
            if czekaj_z_priorytetem_ble(250):
                return
            rusz_glowe(450, 65, wait=False)
            rusz_uszy(450, 45, wait=False)
            if czekaj_z_priorytetem_ble(250):
                return
    else:
        glissando(280, 720, 9, 16)
        if czekaj_z_priorytetem_ble(40):
            return
        tryl(580, 720, 5, 16)
        glissando(450, 840, 8, 18)
        rusz_glowe(220, -95, wait=False)
        for _ in range(3):
            rusz_uszy(350, 65, wait=False)
            if czekaj_z_priorytetem_ble(220):
                return
            rusz_uszy(350, -25, wait=False)
            if czekaj_z_priorytetem_ble(220):
                return


def choreografia_zlosc():
    wariant = choice([1, 2, 3])
    if wariant == 1:
        tryl(105, 155, 9, 20)
        glissando(380, 110, 10, 20)
        tryl(110, 145, 6, 18)
        for _ in range(3):
            rusz_glowe(900, -105, wait=False)
            rusz_uszy(850, 85, wait=False)
            if czekaj_z_priorytetem_ble(240):
                return
            rusz_glowe(900, 105, wait=False)
            rusz_uszy(850, 0, wait=False)
            if czekaj_z_priorytetem_ble(240):
                return
        for _ in range(5):
            rusz_glowe(900, -18, wait=False)
            rusz_uszy(900, 22, wait=False)
            if czekaj_z_priorytetem_ble(85):
                return
            rusz_glowe(900, 18, wait=False)
            rusz_uszy(900, 0, wait=False)
            if czekaj_z_priorytetem_ble(85):
                return
    elif wariant == 2:
        glissando(440, 120, 15, 24)
        tryl(110, 138, 7, 22)
        rusz_glowe(750, -130, wait=False)
        rusz_uszy(750, 85, wait=False)
        if czekaj_z_priorytetem_ble(950):
            return
        rusz_glowe(180, 0, wait=False)
        rusz_uszy(150, 30, wait=False)
        czekaj_z_priorytetem_ble(900)
    else:
        for _ in range(2):
            glissando(540, 200, 7, 16)
            if czekaj_z_priorytetem_ble(35):
                return
        tryl(120, 175, 7, 18)
        rusz_uszy(900, 90, wait=False)
        rusz_glowe(900, 110, wait=False)
        if czekaj_z_priorytetem_ble(300):
            return
        rusz_glowe(900, -110, wait=False)
        czekaj_z_priorytetem_ble(350)


# ==========================================
# AUTODIAGNOSTYKA NA STARCIE (Z PRZERWANIEM BLE)
# ==========================================
def diagnostyka_i_ladowanie():
    print("Start systemu głowy (kanał 2)...")
    for m in matryce:
        m.off()
    if czekaj_z_priorytetem_ble(300):
        return

    # Test uszu + dolne matryce (usta)
    matryca_ld.on([_, _, _,  _, _, _,  M_DIM, M_DIM, M_DIM])
    matryca_pd.on([_, _, _,  _, _, _,  M_DIM, M_DIM, M_DIM])
    tryl(160, 210, 4, 18)
    rusz_uszy(220, 45, wait=False)
    if czekaj_z_priorytetem_ble(300):
        return

    matryca_ld.on([_, _, _,  M_DIM, M_DIM, M_DIM,  M_DIM, M_DIM, M_DIM])
    matryca_pd.on([_, _, _,  M_DIM, M_DIM, M_DIM,  M_DIM, M_DIM, M_DIM])
    glissando(220, 360, 6, 18)
    rusz_uszy(220, -45, wait=False)
    if czekaj_z_priorytetem_ble(450):
        return

    matryca_ld.on([M_DIM] * 9)
    matryca_pd.on([M_DIM] * 9)
    tryl(320, 400, 4, 18)
    rusz_uszy(220, 0, wait=False)
    if czekaj_z_priorytetem_ble(300):
        return

    # Test głowy (jeśli podpięta) + górne matryce (oczy)
    matryca_lg.on([_, _, _,  _, _, _,  W_EYE, W_EYE, W_EYE])
    matryca_pg.on([_, _, _,  _, _, _,  W_EYE, W_EYE, W_EYE])
    glissando(380, 540, 7, 18)
    if glowa is not None:
        rusz_glowe(240, 95, wait=False)
        if czekaj_z_priorytetem_ble(450):
            return

    matryca_lg.on([_, _, _,  W_EYE, W_EYE, W_EYE,  W_EYE, W_EYE, W_EYE])
    matryca_pg.on([_, _, _,  W_EYE, W_EYE, W_EYE,  W_EYE, W_EYE, W_EYE])
    glissando(540, 720, 7, 18)
    if glowa is not None:
        rusz_glowe(240, -95, wait=False)
        if czekaj_z_priorytetem_ble(750):
            return

    matryca_lg.on([W_EYE] * 9)
    matryca_pg.on([W_EYE] * 9)
    glissando(240, 860, 14, 18)
    tryl(720, 880, 5, 16)
    if glowa is not None:
        rusz_glowe(240, 0, wait=False)
    if czekaj_z_priorytetem_ble(400):
        return

    matryca_lg.on([W_BRIGHT] * 9)
    matryca_pg.on([W_BRIGHT] * 9)
    if czekaj_z_priorytetem_ble(180):
        return

    ustaw_oczy_standard("prosto")
    usta_spokoj()


# ==========================================
# INICJALIZACJA STANU POCZĄTKOWEGO
# ==========================================
wait(1500)
wiadomosc_startowa = radio.observe(KANAL_GLOWNY)
if isinstance(wiadomosc_startowa, tuple) and len(wiadomosc_startowa) == 5:
    ostatni_numer_komendy = wiadomosc_startowa[0]

if AUTODIAGNOSTYKA_NA_STARCIE:
    diagnostyka_i_ladowanie()
else:
    wyswietl_emocje(aktualna_emocja)

poprz_ax, poprz_ay, poprz_az = hub.imu.acceleration()
licznik_wstrzasow = 0
czas_ostatniego_wstrzasu = 0

# ==========================================
# GŁÓWNA PĘTLA STEROWANIA (PRIORYTET: BLE)
# ==========================================
while True:
    przerwano_przez_ble = False
    obecny_czas = stoper.time()

    # 1. NAJWYŻSZY PRIORYTET: Komunikacja BLE, telemetria i bezczynność silnika ręcznego
    sprawdz_bezczynnosc_silnika()
    sprawdz_priorytet_ble()

    # Jeśli trwa obsługa rozkazu z głównego huba, pomijamy zachowania autonomiczne
    if obecny_czas < blokada_autonomii_do:
        wait(20)
        continue

    wcisniete_przyciski = hub.buttons.pressed()

    # 2. WYKRYWANIE POTRZĄŚNIĘCIA HUBEM (ZAWROTY GŁOWY)
    ax, ay, az = hub.imu.acceleration()
    wstrzas = abs(ax - poprz_ax) + abs(ay - poprz_ay) + abs(az - poprz_az)
    poprz_ax, poprz_ay, poprz_az = ax, ay, az

    if aktywny_tryb_lokalny == "standard" and wstrzas > PROG_WSTRZASU:
        if obecny_czas - czas_ostatniego_wstrzasu < 500:
            licznik_wstrzasow += 1
        else:
            licznik_wstrzasow = 1
        czas_ostatniego_wstrzasu = obecny_czas

        if licznik_wstrzasow >= 2:
            licznik_wstrzasow = 0
            faza_mrugania = 0
            akcja_zawroty_glowy()
            obecny_kierunek_oczu = "prosto"

            poprz_ax, poprz_ay, poprz_az = hub.imu.acceleration()
            teraz = stoper.time()
            czas_ostatniego_ruchu_uszu = teraz
            czas_ostatniego_ruchu_glowy = teraz
            czas_ostatniej_aktywnosci = teraz
            czas_ostatniego_mrugniecia = teraz
            continue

    # 3. PRZYCISKI LOKALNE NA HUBIE (ZŁOŚĆ / RADOŚĆ)
    if Button.LEFT in wcisniete_przyciski:
        if aktywny_tryb_lokalny != "zlosc":
            aktywny_tryb_lokalny = "zlosc"
            faza_mrugania = 0
            czas_wyzwolenia_lokalnego = obecny_czas

            matryca_lg.on(OCZY_PRZYCISK_ZLOSC["LG"])
            matryca_pg.on(OCZY_PRZYCISK_ZLOSC["PG"])
            matryca_ld.on(USTA_PRZYCISK_ZLOSC[0][0])
            matryca_pd.on(USTA_PRZYCISK_ZLOSC[0][1])

            choreografia_zlosc()
            if not przerwano_przez_ble:
                rusz_glowe(300, 0, wait=False)
                rusz_uszy(300, 0, wait=False)
            poprz_ax, poprz_ay, poprz_az = hub.imu.acceleration()
            licznik_wstrzasow = 0

    elif Button.RIGHT in wcisniete_przyciski:
        if aktywny_tryb_lokalny != "radosc":
            aktywny_tryb_lokalny = "radosc"
            faza_mrugania = 0
            czas_wyzwolenia_lokalnego = obecny_czas

            matryca_lg.on(OCZY_PRZYCISK_RADOSC["LG"])
            matryca_pg.on(OCZY_PRZYCISK_RADOSC["PG"])
            matryca_ld.on(USTA_PRZYCISK_RADOSC[0][0])
            matryca_pd.on(USTA_PRZYCISK_RADOSC[0][1])

            choreografia_radosc()
            if not przerwano_przez_ble:
                rusz_uszy(180, 0, wait=False)
                rusz_glowe(220, 0, wait=False)
            poprz_ax, poprz_ay, poprz_az = hub.imu.acceleration()
            licznik_wstrzasow = 0

    # 4. POWRÓT Z EMOCJI PRZYCISKU DO TRYBU STANDARDOWEGO
    if aktywny_tryb_lokalny != "standard" and (obecny_czas - czas_wyzwolenia_lokalnego > czas_trwania_lokalnego):
        aktywny_tryb_lokalny = "standard"
        obecny_kierunek_oczu = "prosto"
        faza_mrugania = 0

        ustaw_oczy_standard("prosto")
        usta_spokoj()

        rusz_uszy(200, 0, wait=False)
        rusz_glowe(220, 0, wait=False)

        poprz_ax, poprz_ay, poprz_az = hub.imu.acceleration()
        licznik_wstrzasow = 0
        teraz = stoper.time()
        czas_ostatniego_ruchu_uszu = teraz
        losowy_interwal_ruchu_uszu = randint(2500, 5000)
        czas_ostatniego_ruchu_glowy = teraz
        losowy_interwal_ruchu_glowy = randint(3500, 6500)
        czas_ostatniej_aktywnosci = teraz
        losowy_interwal_aktywnosci = randint(MIN_PRZERWA_DZWIEKOW, MAX_PRZERWA_DZWIEKOW)

    # 5. LOSOWE RUCHY USZU W BEZCZYNNOŚCI
    if aktywny_tryb_lokalny == "standard":
        if obecny_czas - czas_ostatniego_ruchu_uszu > losowy_interwal_ruchu_uszu:
            czas_ostatniego_ruchu_uszu = obecny_czas
            losowy_interwal_ruchu_uszu = randint(2500, 5000)

            losowy_ruch = choice([1, 2, 3])
            if losowy_ruch == 1:
                rusz_uszy(130, choice([45, 75, 90]), wait=False)
                if not czekaj_z_priorytetem_ble(400):
                    rusz_uszy(130, 0, wait=False)
            elif losowy_ruch == 2:
                rusz_uszy(400, 30, wait=False)
                if not czekaj_z_priorytetem_ble(150):
                    rusz_uszy(400, 0, wait=False)
            elif losowy_ruch == 3:
                rusz_uszy(80, -30, wait=False)
                if not czekaj_z_priorytetem_ble(350):
                    rusz_uszy(80, 0, wait=False)

    # 6. ROZGLĄDANIE SIĘ GŁOWĄ + ZGRANE OCZY
    if aktywny_tryb_lokalny == "standard" and not przerwano_przez_ble:
        if obecny_czas - czas_ostatniego_ruchu_glowy > losowy_interwal_ruchu_glowy:
            czas_ostatniego_ruchu_glowy = obecny_czas
            losowy_interwal_ruchu_glowy = randint(3500, 6500)

            kat_patrzenia = choice([-110, -55, 0, 0, 55, 110])
            rusz_glowe(170, kat_patrzenia, wait=False)

            if kat_patrzenia < 0:
                obecny_kierunek_oczu = "prawo"
            elif kat_patrzenia > 0:
                obecny_kierunek_oczu = "lewo"
            else:
                obecny_kierunek_oczu = "prosto"

            if faza_mrugania == 0:
                ustaw_oczy_standard(obecny_kierunek_oczu)

    # 7. GADANIE, MRUCZENIE, ZIEWANIE I MELODIE
    if aktywny_tryb_lokalny == "standard" and not przerwano_przez_ble:
        if obecny_czas - czas_ostatniej_aktywnosci > losowy_interwal_aktywnosci:
            szansa = randint(1, 100)
            if szansa <= 22:
                if choice([1, 2]) == 1:
                    spiewaj_melodie(JINGLE_BELLS_DLUGI, 155, tancz=(glowa is not None))
                else:
                    spiewaj_melodie(PIRACI_Z_KARAIBOW, 195, tancz=(glowa is not None))
                obecny_kierunek_oczu = "prosto"
            elif szansa <= 40:
                akcja_ziewanie(obecny_kierunek_oczu)
                obecny_kierunek_oczu = "prosto"
            elif szansa <= 75:
                akcja_gadanie()
            else:
                akcja_mruczenie()

            poprz_ax, poprz_ay, poprz_az = hub.imu.acceleration()
            licznik_wstrzasow = 0
            czas_ostatniej_aktywnosci = stoper.time()
            losowy_interwal_aktywnosci = randint(MIN_PRZERWA_DZWIEKOW, MAX_PRZERWA_DZWIEKOW)

    # 8. ANIMACJA UST DLA EMOCJI LOKALNYCH
    if aktywny_tryb_lokalny != "standard" and not przerwano_przez_ble:
        if obecny_czas - czas_ostatniej_klatki_ust > interwal_animacji_ust:
            czas_ostatniej_klatki_ust = obecny_czas

            if aktywny_tryb_lokalny == "radosc":
                aktualna_klatka_ust = (aktualna_klatka_ust + 1) % len(USTA_PRZYCISK_RADOSC)
                klatka = USTA_PRZYCISK_RADOSC[aktualna_klatka_ust]
                matryca_ld.on(klatka[0])
                matryca_pd.on(klatka[1])

            elif aktywny_tryb_lokalny == "zlosc":
                aktualna_klatka_ust = (aktualna_klatka_ust + 1) % len(USTA_PRZYCISK_ZLOSC)
                klatka = USTA_PRZYCISK_ZLOSC[aktualna_klatka_ust]
                matryca_ld.on(klatka[0])
                matryca_pd.on(klatka[1])

    # 9. MRUGANIE OCZAMI W TRYBIE STANDARDOWYM
    if aktywny_tryb_lokalny == "standard" and not przerwano_przez_ble:
        if faza_mrugania == 0 and (obecny_czas - czas_ostatniego_mrugniecia > interwal_mrugania):
            faza_mrugania = 1
            start_fazy_mrugania = obecny_czas
            ustaw_oczy_przymruzone(obecny_kierunek_oczu)

        elif faza_mrugania == 1 and (obecny_czas - start_fazy_mrugania > 55):
            faza_mrugania = 2
            start_fazy_mrugania = obecny_czas
            matryca_lg.off()
            matryca_pg.off()

        elif faza_mrugania == 2 and (obecny_czas - start_fazy_mrugania > 110):
            faza_mrugania = 3
            start_fazy_mrugania = obecny_czas
            ustaw_oczy_przymruzone(obecny_kierunek_oczu)

        elif faza_mrugania == 3 and (obecny_czas - start_fazy_mrugania > 55):
            faza_mrugania = 0
            czas_ostatniego_mrugniecia = obecny_czas
            interwal_mrugania = randint(3000, 5500)
            ustaw_oczy_standard(obecny_kierunek_oczu)

    wait(20)
