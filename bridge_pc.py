
import asyncio
import struct

from bleak import BleakClient, BleakScanner


PYBRICKS_COMMAND_EVENT_UUID = (
    "c5f50002-8280-46da-89f4-6d8051e4aeef"
)

HUB_NAME = "Pybricks Hub"


class RobotBridge:

    def __init__(self, hub_name=HUB_NAME):
        self.hub_name = hub_name
        self.client = None

        self.ready = asyncio.Event()
        self.responses = asyncio.Queue()
        self.buffer = bytearray()

        self.sequence = 0

    async def connect(self):
        print("Szukanie głównego huba...")

        device = await BleakScanner.find_device_by_name(
            self.hub_name,
            timeout=20
        )

        if device is None:
            raise ConnectionError("Nie znaleziono huba.")

        self.client = BleakClient(device)
        await self.client.connect()

        await self.client.start_notify(
            PYBRICKS_COMMAND_EVENT_UUID,
            self._receive
        )

        print("Połączono z hubem.")
        print("Uruchom teraz program na hubie przyciskiem.")

    def _receive(self, sender, data):
        if not data or data[0] != 0x01:
            return

        self.buffer.extend(data[1:])

        while self.buffer:

            message_type = self.buffer[0]

            if message_type == ord("R"):
                del self.buffer[0]
                self.ready.set()

            elif message_type == ord("A"):

                if len(self.buffer) < 3:
                    break

                sequence = self.buffer[1]
                status = self.buffer[2]

                del self.buffer[:3]

                self.responses.put_nowait(
                    (sequence, status)
                )

            else:
                del self.buffer[0]

    async def wait_until_ready(self, timeout=60):
        await asyncio.wait_for(
            self.ready.wait(),
            timeout=timeout
        )

        print("Bridge gotowy.")

    async def send_command(
        self,
        target,
        command,
        arg1=0,
        arg2=0
    ):
        if self.client is None or not self.client.is_connected:
            raise ConnectionError("Hub nie jest połączony.")

        if target not in (1, 2, 3, 4, 6):
            raise ValueError("Nieprawidłowy kanał.")

        if not 0 <= command <= 255:
            raise ValueError("Nieprawidłowy kod komendy.")

        if not -32768 <= arg1 <= 32767:
            raise ValueError("Nieprawidłowy argument 1.")

        if not -32768 <= arg2 <= 32767:
            raise ValueError("Nieprawidłowy argument 2.")

        await asyncio.wait_for(
            self.ready.wait(),
            timeout=10
        )

        self.ready.clear()

        self.sequence = (self.sequence % 255) + 1

        packet = (
            b"C"
            + bytes((self.sequence, target, command))
            + struct.pack("<hh", arg1, arg2)
        )

        await self.client.write_gatt_char(
            PYBRICKS_COMMAND_EVENT_UUID,
            b"\x06" + packet,
            response=True
        )

        sequence, status = await asyncio.wait_for(
            self.responses.get(),
            timeout=5
        )

        if sequence != self.sequence:
            raise RuntimeError("Nieprawidłowe potwierdzenie.")

        if status != 0:
            raise RuntimeError("Hub odrzucił komendę.")

        return True

    async def disconnect(self):
        if self.client and self.client.is_connected:
            await self.client.disconnect()
