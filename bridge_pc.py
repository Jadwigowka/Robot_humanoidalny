"""Bridge BLE między komputerem a głównym hubem Pybricks."""

import asyncio
import struct
from bleak import BleakClient, BleakScanner

PYBRICKS_UUID = "c5f50002-8280-46da-89f4-6d8051e4aeef"
HUB_NAME = "Pybricks Hub"
TARGETS = (1, 2, 3, 4, 6)
HEAD_CHANNEL = 2
MOTOR_COMMAND = 4
MAX_MANUAL_SPEED = 300

# ID muszą odpowiadać KODY_EMOCJI w Huby/head.py.
EMOTION_CODES = {
    "zlosc": 0,
    "radosc": 1,
    "smutek": 2,
    "zdziwienie": 3,
    "zauroczenie": 4,
    "strach": 5,
    "wstret": 6,
    "wstyd": 7,
    "zazdrosc": 8,
    "duma": 9,
    "ulga": 10,
    "nadzieja": 11,
    "rozczarowanie": 12,
    "ekscytacja": 13,
    "nostalgia": 14,
}

EMOTION_ALIASES = {
    "złość": "zlosc", "radość": "radosc", "zdziwienie": "zdziwienie",
    "zauroczenie": "zauroczenie", "wstręt": "wstret", "wstyd": "wstyd",
    "zazdrość": "zazdrosc", "duma": "duma", "ulga": "ulga",
    "nadzieja": "nadzieja", "rozczarowanie": "rozczarowanie",
    "ekscytacja": "ekscytacja", "nostalgia": "nostalgia",
    "anger": "zlosc", "angry": "zlosc", "happy": "radosc",
    "joy": "radosc", "sad": "smutek", "sadness": "smutek",
    "surprised": "zdziwienie", "surprise": "zdziwienie",
    "love": "zauroczenie", "fear": "strach", "disgust": "wstret",
    "shame": "wstyd", "jealousy": "zazdrosc", "pride": "duma",
    "relief": "ulga", "hope": "nadzieja", "disappointment": "rozczarowanie",
    "excitement": "ekscytacja", "nostalgia": "nostalgia",
}


class RobotBridge:
    """Wysyła komendy do głównego huba i czeka na ACK przyjęcia."""

    def __init__(self, hub_name=HUB_NAME):
        self.hub_name = hub_name
        self.client = None
        self.ready = asyncio.Event()
        self.responses = asyncio.Queue()
        self.buffer = bytearray()
        self.sequence = 0
        self.command_lock = asyncio.Lock()

    async def connect(self):
        print("Szukam głównego huba...")
        device = await BleakScanner.find_device_by_name(self.hub_name, timeout=20)
        if device is None:
            raise ConnectionError("Nie znaleziono huba Pybricks.")
        self.client = BleakClient(device)
        await self.client.connect()
        if not self.client.is_connected:
            raise ConnectionError("Nie udało się połączyć z hubem.")
        await self.client.start_notify(PYBRICKS_UUID, self._receive)
        print("Połączono z hubem.")

    def _receive(self, sender, data):
        if not data or data[0] != 0x01:
            return
        self.buffer.extend(data[1:])
        while self.buffer:
            if self.buffer[0] == ord("R"):
                del self.buffer[0]
                self.ready.set()
                continue
            if self.buffer[0] == ord("A"):
                if len(self.buffer) < 3:
                    break
                _, sequence, status = self.buffer[:3]
                del self.buffer[:3]
                self.responses.put_nowait((sequence, status))
                continue
            del self.buffer[0]

    async def wait_ready(self, timeout=30):
        await asyncio.wait_for(self.ready.wait(), timeout=timeout)

    @staticmethod
    def _validate_command(target, command, arg1, arg2):
        if target not in TARGETS:
            raise ValueError("Nieprawidłowy kanał docelowy.")
        if command == 0:
            if arg1 != 0 or arg2 != 0:
                raise ValueError("STOP nie przyjmuje argumentów.")
            return
        if command == 4:
            motor_counts = {1: 3, 2: 1, 3: 4, 4: 4}
            if target not in motor_counts or not 0 <= arg1 < motor_counts[target]:
                raise ValueError("Nieprawidłowy numer silnika dla wybranego modułu.")
            if not -MAX_MANUAL_SPEED <= arg2 <= MAX_MANUAL_SPEED:
                raise ValueError("Prędkość musi mieścić się w zakresie -300..300.")
            return
        if command == 5:
            if target not in (3, 4) or arg1 not in (0, 3):
                raise ValueError("Śledzenie może sterować wyłącznie barkiem i łokciem ramion.")
            if not -90 <= arg2 <= 90:
                raise ValueError("Kąt docelowy musi mieścić się w zakresie -90..90.")
            return
        if target != HEAD_CHANNEL or arg2 != 0:
            raise ValueError("Ta komenda może sterować wyłącznie głową.")
        if command == 2 and 0 <= arg1 < len(EMOTION_CODES):
            return
        if command == 3 and -100 <= arg1 <= 100:
            return
        raise ValueError("Nieobsługiwana komenda lub nieprawidłowe argumenty.")

    async def send_command(self, target, command, arg1=0, arg2=0):
        self._validate_command(target, command, arg1, arg2)
        async with self.command_lock:
            if not self.client or not self.client.is_connected:
                raise ConnectionError("Hub nie jest połączony.")
            await self.wait_ready(timeout=30)
            self.ready.clear()
            self.sequence = self.sequence % 255 + 1
            packet = bytes((ord("C"), self.sequence, target, command)) + struct.pack("<hh", arg1, arg2)
            await self.client.write_gatt_char(PYBRICKS_UUID, b"\x06" + packet, response=True)
            try:
                while True:
                    sequence, status = await asyncio.wait_for(self.responses.get(), timeout=5)
                    if sequence != self.sequence:
                        continue
                    if status != 0:
                        raise RuntimeError("Hub odrzucił komendę.")
                    return {"accepted": True, "sequence": sequence}
            except asyncio.TimeoutError as error:
                raise TimeoutError("Brak potwierdzenia z głównego huba.") from error

    async def send_emotion(self, emotion):
        key = str(emotion).strip().lower()
        key = EMOTION_ALIASES.get(key, key)
        if key not in EMOTION_CODES:
            raise ValueError("Nieznana emocja. Dostępne: " + ", ".join(EMOTION_CODES))
        return await self.send_command(HEAD_CHANNEL, 2, EMOTION_CODES[key], 0)

    async def send_gaze(self, horizontal_offset):
        offset = max(-100, min(100, int(horizontal_offset)))
        return await self.send_command(HEAD_CHANNEL, 3, offset, 0)

    async def send_motor_target(self, target, motor_index, angle):
        """Ustawia ograniczony kąt barku lub łokcia ramienia."""
        return await self.send_command(
            int(target), 5, int(motor_index), max(-90, min(90, int(angle)))
        )

    async def send_motor(self, target, motor_index, speed):
        """Steruje jednym silnikiem; speed=0 zatrzymuje i trzyma silnik."""
        return await self.send_command(
            int(target), MOTOR_COMMAND, int(motor_index),
            max(-MAX_MANUAL_SPEED, min(MAX_MANUAL_SPEED, int(speed)))
        )

    async def emergency_stop(self):
        """Wysyła STOP do wszystkich modułów."""
        return await self.send_command(6, 0, 0, 0)

    async def disconnect(self):
        if self.client and self.client.is_connected:
            await self.client.stop_notify(PYBRICKS_UUID)
            await self.client.disconnect()
        self.client = None
