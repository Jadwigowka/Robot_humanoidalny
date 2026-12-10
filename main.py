from pybricks.hubs import PrimeHub
from pybricks.pupdevices import Motor, ColorSensor, UltrasonicSensor, ForceSensor
from pybricks.parameters import Button, Color, Direction, Port, Side, Stop
from pybricks.robotics import DriveBase
from pybricks.tools import wait, StopWatch
from pybricks.messaging import BLERadio

# Set up.
radio = BLERadio(broadcast_channel=0, observe_channels=[1,2,3,4,5,6])
battery_state = {}

hub = PrimeHub()

def check_battery():
    if hub.battery.voltage() < 7500: #Sprawdzanie czy główny hub ma odpowiedni poziom bateri
        battery_state["main_hub"] = "bad"
    if battery_state_left_arm < 7500:
        battery_state["left_arm"] = "bad"
def display_error(type,hub):
    error = []
    if hub == "main_hub":
        error.append(0)

    if type == "low_battery":
        error.append(100)


    for i in range(len(error)):
        if i % 2 == 0:
            wait(1)
    PrimeHub.speaker.beep(error(i), 100)