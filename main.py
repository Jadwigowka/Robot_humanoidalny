# main.py - CENTRAL hub
#
# It checks the battery of all 5 hubs and shows the LOWEST one:
#   green light  = all batteries are fine
#   yellow light = a battery is low      (+ a beep)
#   red light    = a battery is critical (+ a higher beep)
#
# The other 4 hubs send their battery on their own channel:
#   channel 1 = chest, 2 = head, 3 = right arm, 4 = left arm

from pybricks.hubs import PrimeHub
from pybricks.pupdevices import Motor, ColorSensor, UltrasonicSensor, ForceSensor
from pybricks.parameters import Button, Color, Direction, Port, Side, Stop
from pybricks.robotics import DriveBase
from pybricks.tools import wait, StopWatch
from pybricks.messaging import BLERadio

# main.py - CENTRAL hub
#
# This hub does two things:
#
#   A) SENDS COMMANDS to the other hubs over Bluetooth (use the buttons on the hub):
#        LEFT  button = STOP   (sent to all hubs)
#        RIGHT button = gesture number 1 (sent to all hubs)
#
#   B) CHECKS THE BATTERY of all 5 hubs and shows the LOWEST one:
#        green = fine,  yellow = low (+ beep),  red = critical (+ higher beep)
#
# Channels:  0 = this hub (commands),  1 = chest, 2 = head, 3 = right arm, 4 = left arm
#
# A command is 5 numbers:  (command_number, target, command, arg1, arg2)
#   command_number : changes with every command (the other hubs use it to see "this is new")
#   target         : 1, 2, 3, 4 = one hub (its channel),  255 = all hubs
#   command        : 0 = STOP,  1 = gesture,  (2, 3, 4 ... are free for later)
#   arg1, arg2     : extra numbers, for example arg1 = which gesture
# To send your own command, copy one of the "radio.broadcast" lines below.

from urandom import randint

# --- numbers you can change (battery is in millivolts: 7500 = 7.5 V) ---
LOW_MV = 7500
CRITICAL_MV = 7000

# --- setup ---
hub = PrimeHub()
radio = BLERadio(broadcast_channel=0, observe_channels=[1, 2, 3, 4])

command_number = randint(1, 200)   # random start, so a restart is not mistaken for an old command
seconds_since_beep = 30            # start at 30 so we can beep right away
loop_count = 10                    # start at 10 so the battery is checked right away

# --- this part repeats forever (10 times per second) ---
while True:

    # ===== PART A: buttons -> commands =====
    pressed = hub.buttons.pressed()

    if Button.LEFT in pressed:
        command_number = command_number + 1
        if command_number > 255:
            command_number = 1
        radio.broadcast((command_number, 255, 0, 0, 0))       # target 255 = all, command 0 = STOP
        print("Sent STOP to all hubs")
        while Button.LEFT in hub.buttons.pressed():           # wait until the button is released
            wait(10)

    if Button.RIGHT in pressed:
        command_number = command_number + 1
        if command_number > 255:
            command_number = 1
        radio.broadcast((command_number, 255, 1, 1, 0))       # command 1 = gesture, arg1 = 1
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
        for channel in [1, 2, 3, 4]:
            battery = radio.observe(channel)
            if battery is None:
                print("No message from the hub on channel", channel)
            else:
                if battery < lowest:
                    lowest = battery

        print("Lowest battery:", lowest)

        # Step 3: show the result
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