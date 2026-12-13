"""Symulator bridge'a robota — działa bez fizycznych hubów."""

import asyncio

TARGETS = (1, 2, 3, 4, 6)
EMOTION_CODES = {
    "zlosc": 0, "radosc": 1, "smutek": 2, "zdziwienie": 3,
    "zauroczenie": 4, "strach": 5, "wstret": 6, "wstyd": 7,
    "zazdrosc": 8, "duma": 9, "ulga": 10, "nadzieja": 11,
    "rozczarowanie": 12, "ekscytacja": 13, "nostalgia": 14,
}
ALIASES = {
    "złość": "zlosc", "radość": "radosc", "wstręt": "wstret",
    "zazdrość": "zazdrosc", "angry": "zlosc", "anger": "zlosc",
    "happy": "radosc", "joy": "radosc", "sad": "smutek",
    "sadness": "smutek", "surprised": "zdziwienie", "surprise": "zdziwienie",
    "love": "zauroczenie", "fear": "strach", "disgust": "wstret",
    "shame": "wstyd", "jealousy": "zazdrosc", "pride": "duma",
    "relief": "ulga", "hope": "nadzieja", "disappointment": "rozczarowanie",
    "excitement": "ekscytacja",
}


class RobotSimulator:
    def __init__(self):
        self.sequence = 0
        self.command_lock = asyncio.Lock()
        self.history = []
        self.connected = True
        self.current_emotion = None
        self.current_gaze = 0
        print("[SIMULATOR] Tryb testowy aktywny. Brak połączenia z hubami.")

    async def _record(self, name, target, command, arg1=0, arg2=0, extra=None):
        async with self.command_lock:
            if not self.connected:
                raise ConnectionError("Symulator jest wyłączony.")
            self.sequence = self.sequence % 255 + 1
            record = {
                "sequence": self.sequence, "target": target, "command": command,
                "arg1": arg1, "arg2": arg2, "name": name, "status": "SIMULATED",
            }
            if extra:
                record.update(extra)
            self.history.append(record)
            print(f"[SIMULATOR] {name} | target={target} | arg1={arg1}")
            return {"accepted": True, "simulated": True, "sequence": self.sequence}

    async def send_command(self, target, command, arg1=0, arg2=0):
        if target not in TARGETS:
            raise ValueError("Nieprawidłowy kanał docelowy.")
        if command == 0 and arg1 == 0 and arg2 == 0:
            return await self._record("STOP", target, command, arg1, arg2)
        if target == 2 and command == 2 and 0 <= arg1 < len(EMOTION_CODES) and arg2 == 0:
            name = next(name for name, code in EMOTION_CODES.items() if code == arg1)
            self.current_emotion = name
            return await self._record("EMOTION", target, command, arg1, arg2, {"emotion": name})
        if target == 2 and command == 3 and -100 <= arg1 <= 100 and arg2 == 0:
            self.current_gaze = arg1
            return await self._record("GAZE", target, command, arg1, arg2)
        raise ValueError("Nieobsługiwana komenda lub nieprawidłowe argumenty.")

    async def send_emotion(self, emotion):
        key = str(emotion).strip().lower()
        key = ALIASES.get(key, key)
        if key not in EMOTION_CODES:
            raise ValueError("Nieznana emocja. Dostępne: " + ", ".join(EMOTION_CODES))
        return await self.send_command(2, 2, EMOTION_CODES[key], 0)

    async def send_gaze(self, horizontal_offset):
        offset = max(-100, min(100, int(horizontal_offset)))
        return await self.send_command(2, 3, offset, 0)

    def get_history(self):
        return list(self.history)

    async def disconnect(self):
        self.connected = False
        print("[SIMULATOR] Zatrzymano.")
