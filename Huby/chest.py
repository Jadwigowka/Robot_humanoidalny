"""Program huba: Klatka (kanał 1).

Hub wysyła napięcie swojej baterii do huba głównego i nasłuchuje
komend nadawanych na kanale 0.

Silniki tego huba: port A – obrót tułowia, port B – noga lewa, port C – noga prawa.
"""

from pybricks.hubs import PrimeHub
from pybricks.parameters import Color, Port, Direction
from pybricks.pupdevices import Motor
from pybricks.robotics import DriveBase
from pybricks.tools import wait, StopWatch
from pybricks.messaging import BLERadio


# -------------------- KONFIGURACJA --------------------

MOJ_KANAL = 1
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
# Silniki: port A – obrót tułowia, port B – noga lewa, port C – noga prawa.
Noga_lewa = Motor(Port.B, Direction.CLOCKWISE)
Noga_prawa = Motor(Port.C, Direction.CLOCKWISE)
Obracanie_tułowia = Motor(Port.A, Direction.CLOCKWISE)
# Zapamiętujemy ostatnią komendę widoczną przy uruchomieniu.
# Dzięki temu hub nie wykona ponownie starej komendy po restarcie.
ostatni_numer_komendy = -1
zegar_ruchu = StopWatch()
aktywny_silnik = None
czas_ostatniego_ruchu = 0
silniki_reczne = [Obracanie_tułowia, Noga_lewa, Noga_prawa]
wait(CZAS_OCZEKIWANIA_NA_RADIO_MS)
wiadomosc = radio.observe(KANAL_GLOWNY)

if isinstance(wiadomosc, tuple) and len(wiadomosc) == 5:
    ostatni_numer_komendy = wiadomosc[0]


# -------------------- FUNKCJE --------------------

def pokaz_stan_baterii(napiecie):
    """Pokazuje stan baterii kolorem światła huba."""
    if napiecie < KRYTYCZNE_NAPIECIE_MV:
        hub.light.on(Color.RED)
    elif napiecie < NISKIE_NAPIECIE_MV:
        hub.light.on(Color.YELLOW)
    else:
        hub.light.on(Color.GREEN)


def zatrzymaj_silniki():
    """Zatrzymuje silniki tego huba.

    Nogi (porty B i C) są trzymane w miejscu (hold), a obrót tułowia (port A)
    jest tylko zatrzymany (stop) i może się swobodnie obracać.
    """
    Noga_lewa.hold()
    Noga_prawa.hold()
    Obracanie_tułowia.stop()
    print("STOP odebrany – silniki zatrzymane.")

def wykonaj_gest(numer_gestu):
    """Uruchamia gest o podanym numerze."""
    # TODO: Dodaj ruchy właściwe dla tego modułu.
    print("Odebrano gest:", numer_gestu)

def obrot_tulowia(predkosc, stopnie):
    """Obraca tułów o podaną liczbę stopni z podaną prędkością (port A)."""
    Obracanie_tułowia.run_angle(predkosc, stopnie)
    print("Obrócono tułów:", stopnie, "stopni.")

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
    elif komenda == 4 and 0 <= argument_1 < len(silniki_reczne) and -300 <= argument_2 <= 300:
        ustaw_silnik_reczny(argument_1, argument_2)
    else:
        print("Nieznany numer komendy:", komenda)


# -------------------- PĘTLA GŁÓWNA --------------------

while True:
    sprawdz_bezczynnosc_silnika()
    # Wysyłamy napięcie baterii w miliwoltach.
    napiecie = hub.battery.voltage()
    radio.broadcast(napiecie)
    pokaz_stan_baterii(napiecie)

    # Odczytujemy ostatnią aktualną wiadomość z huba głównego.
    wiadomosc = radio.observe(KANAL_GLOWNY)
    if wiadomosc is not None:
        obsluz_komende(wiadomosc)

    wait(100)