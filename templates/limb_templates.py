# Template for the chest, head, right arm and left arm hubs.
#
# What it does:
#   1. Sends the battery of this hub to the central hub (and shows it on this hub's light too:
#      green = fine, yellow = low, red = critical).
#   2. Listens for commands from the central hub and runs the ones meant for this hub.
#      A command is 5 numbers: (command_number, target, command, arg1, arg2) - see main.py.
#
# How to use it:
#   1. Copy this code into your own hub file (Huby/chest.py, Huby/head.py, ...).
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
wait(1500)               # wait a moment so the radio can receive something
message = radio.observe(0)
if message is not None:
    last_command_number = message[0]

# --- this part repeats forever (about 10 times per second) ---
while True:

    # ===== Send our battery to the central hub, show it on our light =====
    battery = hub.battery.voltage()
    radio.broadcast(battery)   # one number: the battery in millivolts

    if battery < CRITICAL_MV:
        hub.light.on(Color.RED)
    elif battery < LOW_MV:
        hub.light.on(Color.YELLOW)
    else:
        hub.light.on(Color.GREEN)

    # ===== Check if the central hub sent a new command =====
    # (observe gives None when nothing was received in the last second)
    message = radio.observe(0)
    if message is not None:
        command_number = message[0]      # the 5 numbers of the command
        target = message[1]
        command = message[2]
        arg1 = message[3]
        arg2 = message[4]

        if command_number != last_command_number:      # is it a NEW command?
            last_command_number = command_number

            if target == MY_CHANNEL or target == 6:    # is it for us (or for all hubs = 6)?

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