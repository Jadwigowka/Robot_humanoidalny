# main.py - CENTRAL hub
#
# This hub does two things:
#
#   A) SENDS COMMANDS to the other hubs over Bluetooth (use the buttons on the hub):
#        LEFT  button = STOP   (sent to all hubs)
#        RIGHT button = gesture number 1 (sent to all hubs)
#
#   B) CHECKS THE BATTERY of all 5 hubs and shows the LOWEST one on this hub's light:
#        green = fine,  yellow = low,  red = critical
#        (low and critical also beep, again every 30 seconds while it stays bad)
#
# Channels:  0 = this hub (commands),  1 = chest, 2 = head, 3 = right arm, 4 = left arm
#
# A command is 5 numbers:  (command_number, target, command, arg1, arg2)
#   command_number : changes with every command (the other hubs use it to see "this is a new command")
#   target         : 1, 2, 3, 4 = one hub (its channel),  6 = all hubs ("wszystko" in Api.md)
#   command        : 0 = STOP,  1 = gesture,  (2, 3, 4 ... are free for later)
#   arg1, arg2     : extra numbers, for example arg1 = which gesture
# To send your own command, copy one of the "radio.broadcast" lines in PART A below.
#
# The other hubs send their battery as ONE number (in millivolts) on their own channel.

from pybricks.hubs import PrimeHub
from pybricks.parameters import Color, Button
from pybricks.tools import wait
from pybricks.messaging import BLERadio
from urandom import randint

# --- numbers you can change (battery is in millivolts: 7500 = 7.5 V) ---
LOW_MV = 7500
CRITICAL_MV = 7000

# --- setup ---
hub = PrimeHub()
radio = BLERadio(broadcast_channel=0, observe_channels=[1, 2, 3, 4])

command_number = randint(1, 200)   # random start, so after a restart the hubs do not think it is an old command
seconds_since_beep = 30            # start at 30 so we can beep right away
loop_count = 10                    # start at 10 so the battery is checked right away

# --- this part repeats forever (about 10 times per second) ---
while True:

    # ===== PART A: buttons -> commands =====
    pressed = hub.buttons.pressed()

    if Button.LEFT in pressed:
        command_number = command_number + 1
        if command_number > 255:                              # counter starts again at 1
            command_number = 1
        radio.broadcast((command_number, 6, 0, 0, 0))         # target 6 = all hubs, command 0 = STOP
        print("Sent STOP to all hubs")
        while Button.LEFT in hub.buttons.pressed():           # wait until the button is released
            wait(10)

    if Button.RIGHT in pressed:
        command_number = command_number + 1
        if command_number > 255:                              # counter starts again at 1
            command_number = 1
        radio.broadcast((command_number, 6, 1, 1, 0))         # target 6 = all hubs, command 1 = gesture, arg1 = 1
        print("Sent gesture 1 to all hubs")
        while Button.RIGHT in hub.buttons.pressed():          # wait until the button is released
            wait(10)

    # ===== PART B: battery check (once per second = every 10th time) =====
    loop_count = loop_count + 1
    if loop_count >= 10:
        loop_count = 0

        # Step 1: battery of this hub
        lowest = hub.battery.voltage()

        # Step 2: battery of the 4 other hubs
        # (observe gives None when nothing was received from that hub in the last second)
        for channel in [1, 2, 3, 4]:
            battery = radio.observe(channel)
            if battery is None:
                print("No message from the hub on channel", channel)
            else:
                if battery < lowest:
                    lowest = battery

        print("Lowest battery:", lowest)   # in millivolts

        # Step 3: show the result (the 30 below means: beep at most once every 30 seconds)
        seconds_since_beep = seconds_since_beep + 1

        if lowest < CRITICAL_MV:
            hub.light.on(Color.RED)
            if seconds_since_beep >= 30:
                hub.speaker.beep(1200, 300)
                seconds_since_beep = 0
        elif lowest < LOW_MV:
            hub.light.on(Color.YELLOW)
            if seconds_since_beep >= 30:
                hub.speaker.beep(800, 300)
                seconds_since_beep = 0
        else:
            hub.light.on(Color.GREEN)

    wait(100)