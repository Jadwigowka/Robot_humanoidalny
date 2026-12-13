
"""Bridge BLE między komputerem a głównym hubem Pybricks."""

import asyncio
import struct

from bleak import BleakClient, BleakScanner


PYBRICKS_UUID = "c5f50002-8280-46da-89f4-6d8051e4aeef"
HUB_NAME = "Pybricks Hub"

TARGETS = (1, 2, 3, 4, 6)


class RobotBridge:

    def __init__(self, hub_name=HUB_NAME):
        self.hub_name = hub_name
        self.client = None

        self.ready = asyncio.Event()
        self.responses = asyncio.Queue()
        self.buffer = bytearray()

        self.sequence = 0
        self.command_lock = asyncio.Lock()

    async def connect(self):
        """Wyszukuje i łączy się z głównym hubem."""

        print("Szukam głównego huba...")

        device = await BleakScanner.find_device_by_name(
            self.hub_name,
            timeout=20
        )

        if device is None:
            raise ConnectionError("Nie znaleziono huba Pybricks.")

        self.client = BleakClient(device)

        await self.client.connect()

        if not self.client.is_connected:
            raise ConnectionError("Nie udało się połączyć z hubem.")

        await self.client.start_notify(
            PYBRICKS_UUID,
            self._receive
        )

        print("Połączono z hubem.")

    def _receive(self, sender, data):
        """Odbiera i interpretuje zdarzenia stdout Pybricks."""

        if not data or data[0] != 0x01:
            return

        self.buffer.extend(data[1:])

        while self.buffer:

            # R = hub gotowy do przyjęcia komendy.
            if self.buffer[0] == ord("R"):
                del self.buffer[0]
                self.ready.set()
                continue

            # A + numer + status = potwierdzenie.
            if self.buffer[0] == ord("A"):

                if len(self.buffer) < 3:
                    break

                _, sequence, status = self.buffer[:3]
                del self.buffer[:3]

                self.responses.put_nowait(
                    (sequence, status)
                )

                continue

            # Nieznany bajt – usuwamy go, aby nie blokował parsera.
            del self.buffer[0]

    async def wait_ready(self, timeout=30):
        """Czeka na sygnał gotowości huba."""

        await asyncio.wait_for(
            self.ready.wait(),
            timeout=timeout
        )

    async def send_command(
        self,
        target,
        command,
        arg1=0,
        arg2=0
    ):
        """Wysyła komendę i czeka na potwierdzenie huba."""

        async with self.command_lock:

            if not self.client or not self.client.is_connected:
                raise ConnectionError("Hub nie jest połączony.")

            if target not in TARGETS:
                raise ValueError("Nieprawidłowy kanał docelowy.")

            # Aktualnie obsługiwany jest tylko STOP.
            if command != 0:
                raise ValueError("Nieobsługiwana komenda.")

            if arg1 != 0 or arg2 != 0:
                raise ValueError("STOP nie przyjmuje argumentów.")

            await self.wait_ready(timeout=30)
            self.ready.clear()

            self.sequence = self.sequence % 255 + 1

            # Format:
            # C, numer, cel, komenda, argument_1, argument_2
            packet = (
                bytes((
                    ord("C"),
                    self.sequence,
                    target,
                    command
                ))
                + struct.pack("<hh", arg1, arg2)
            )

            if len(packet) != 8:
                raise RuntimeError("Nieprawidłowy rozmiar pakietu.")

            await self.client.write_gatt_char(
                PYBRICKS_UUID,
                b"\x06" + packet,
                response=True
            )

            try:
                while True:
                    sequence, status = await asyncio.wait_for(
                        self.responses.get(),
                        timeout=5
                    )

                    # Pomijamy stare potwierdzenia.
                    if sequence != self.sequence:
                        continue

                    if status != 0:
                        raise RuntimeError(
                            "Hub odrzucił komendę."
                        )

                    return {
                        "accepted": True,
                        "sequence": sequence
                    }

            except asyncio.TimeoutError as error:
                raise TimeoutError(
                    "Brak potwierdzenia z głównego huba."
                ) from error

    async def disconnect(self):
        """Zamyka połączenie BLE."""

        if self.client and self.client.is_connected:
            await self.client.stop_notify(PYBRICKS_UUID)
            await self.client.disconnect()

        self.client = None
