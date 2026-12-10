from pybricks.hubs import PrimeHub
from pybricks.pupdevices import Motor, ColorSensor, UltrasonicSensor, ForceSensor
from pybricks.parameters import Button, Color, Direction, Port, Side, Stop
from pybricks.robotics import DriveBase
from pybricks.tools import wait, StopWatch
from pybricks.messaging import BLERadio
# Set up.
radio = BLERadio(broadcast_channel=2, observe_channels=[0,1,3,4,5,6])

hub = PrimeHub()

# Template for the chest, head, right arm and left arm hubs.
#
# What it does:
#   - sends the battery of this hub to the central hub (once per second)
#   - shows the battery on this hub's light: green = ok, yellow = low, red = critical
#
# How to use it:
#   1. Copy this file into your own hub file (chest.py, head.py, ...).
#   2. Change MY_CHANNEL below.
#   3. Write your own motor code where it says "YOUR CODE".

from pybricks.hubs import PrimeHub
from pybricks.parameters import Color
from pybricks.tools import wait
from pybricks.messaging import BLERadio

# Template for the chest, head, right arm and left arm hubs.
#
# What it does:
#   1. Sends the battery of this hub to the central hub (shows it on this hub's light too).
#   2. Listens for commands from the central hub and runs the ones meant for this hub.
#
# How to use it:
#   1. Copy this file into your own hub file (chest.py, head.py, ...).
#   2. Change MY_CHANNEL below.
#   3. Write your own motor code where it says "YOUR CODE".

from pybricks.hubs import PrimeHub
from pybricks.parameters import Color
from pybricks.tools import wait
from pybricks.messaging import BLERadio

# --- change this number for your hub ---
#   chest = 1,  head = 2,  right arm = 3,  left arm = 4
MY_CHANNEL = 1

# --- numbers you can change (millivolts: 7500 = 7.5 V) ---
LOW_MV = 7500
CRITICAL_MV = 7000

# --- setup ---
hub = PrimeHub()
# We send on MY_CHANNEL and listen to channel 0 (that is where the central hub sends commands)
radio = BLERadio(broadcast_channel=MY_CHANNEL, observe_channels=[0])

# When we start, the last command may still be "in the air". Remember it, so we do NOT run it.
last_command_number = -1
wait(1500)
message = radio.observe(0)
if message is not None:
    last_command_number = message[0]

# --- this part repeats forever (10 times per second) ---
while True:

    # ===== Send our battery to the central hub, show it on our light =====
    battery = hub.battery.voltage()
    radio.broadcast(battery)

    if battery < CRITICAL_MV:
        hub.light.on(Color.RED)
    elif battery < LOW_MV:
        hub.light.on(Color.YELLOW)
    else:
        hub.light.on(Color.GREEN)

    # ===== Check if the central hub sent a new command =====
    message = radio.observe(0)
    if message is not None:
        command_number = message[0]
        target = message[1]
        command = message[2]
        arg1 = message[3]
        arg2 = message[4]

        if command_number != last_command_number:      # is it a NEW command?
            last_command_number = command_number

            if target == MY_CHANNEL or target == 255:  # is it for us (or for everybody)?

                if command == 0:
                    print("STOP")
                    # YOUR CODE: stop the motors here

                elif command == 1:
                    print("Gesture", arg1)
                    # YOUR CODE: do gesture number arg1 here

                # more commands can go here, for example:
                # elif command == 2:
                #     ...

    # ---- YOUR OTHER CODE (motors, face, ...) goes here ----

    wait(100)