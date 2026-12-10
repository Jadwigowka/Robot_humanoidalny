from pybricks.hubs import PrimeHub
from pybricks.pupdevices import Motor, ColorSensor, UltrasonicSensor, ForceSensor
from pybricks.parameters import Button, Color, Direction, Port, Side, Stop
from pybricks.robotics import DriveBase
from pybricks.tools import wait, StopWatch
from pybricks.messaging import BLERadio

# Set up.
radio = BLERadio(broadcast_channel=0, observe_channels=[1,2,3,4,5,6])


hub = PrimeHub()

