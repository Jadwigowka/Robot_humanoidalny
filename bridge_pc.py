
import asyncio

from bleak import BleakClient, BleakScanner


PYBRICKS_UUID = "c5f50002-8280-46da-89f4-6d8051e4aeef"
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
        print("Szukam głównego huba...")

        device = await BleakScanner.find_device_by_name(
            self.hub_name,
            timeout=20
        )

        if device is None:
            raise ConnectionError("Nie znaleziono huba.")

        self.client = BleakClient(device)
        await self.client.connect()

        await self.client.start_notify(
            PYBRICKS_UUID,
            self._receive
        )

        print("Połączono z hubem.")

    def _receive(self, sender, data):
        if not data or data[0] != 0x01:
            return

        self.buffer.extend(data[1:])

        while b"\n" in self.buffer:
            line, _, rest = self.buffer.partition(b"\n")
            self.buffer = bytearray(rest)

            try:
                message = line.decode().strip()

                if message == "R":
                    self.ready.set()

                elif message.startswith("A|"):
                    parts = message.split("|")

                    if len(parts) == 3:
                        self.responses.put_nowait(
                            (int(parts[1]), parts[2])
                        )

            except (ValueError, UnicodeDecodeError):
                continue

    async def wait_ready(self, timeout=60):
        await asyncio.wait_for(
            self.ready.wait(),
            timeout
        )

    async def send_command(
        self,
        target,
        command,
        arg1=0,
        arg2=0
    ):
        if not self.client or not self.client.is_connected:
            raise ConnectionError("Hub nie jest połączony.")

        if target not in (1, 2, 3, 4, 6):
            raise ValueError("Nieprawidłowy kanał.")

        # Aktualnie dozwolony jest tylko STOP.
        if command != 0:
            raise ValueError("Nieobsługiwana komenda.")

        await self.wait_ready(timeout=10)
        self.ready.clear()

        self.sequence = self.sequence % 255 + 1

        packet = (
            f"C|{self.sequence}|{target}|{command}|"
            f"{arg1}|{arg2}\n"
        ).encode()

        await self.client.write_gatt_char(
            PYBRICKS_UUID,
            b"\x06" + packet,
            response=True
        )

        sequence, status = await asyncio.wait_for(
            self.responses.get(),
            timeout=5
        )

        if sequence != self.sequence:
            raise RuntimeError("Nieprawidłowe potwierdzenie.")

        if status != "OK":
            raise RuntimeError("Hub odrzucił komendę.")

        return {
            "accepted": True,
            "sequence": sequence
        }

    async def disconnect(self):
        if self.client and self.client.is_connected:
            await self.client.disconnect()
