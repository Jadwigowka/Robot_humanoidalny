"""Symulator bridge'a robota — działa bez fizycznych hubów."""

import asyncio


TARGETS = (1, 2, 3, 4, 6)


class RobotSimulator:
    """Symuluje przyjmowanie komend przez główny hub."""

    def __init__(self):

        self.sequence = 0
        self.command_lock = asyncio.Lock()
        self.history = []
        self.connected = True

        print(
            "[SIMULATOR] Tryb testowy aktywny. "
            "Brak połączenia z hubami."
        )

    async def send_command(
        self,
        target,
        command,
        arg1=0,
        arg2=0
    ):
        """Sprawdza i zapisuje komendę."""

        async with self.command_lock:

            if not self.connected:
                raise ConnectionError(
                    "Symulator jest wyłączony."
                )

            if target not in TARGETS:
                raise ValueError(
                    "Nieprawidłowy kanał docelowy."
                )

            if command != 0:
                raise ValueError(
                    "Nieobsługiwana komenda."
                )

            if arg1 != 0 or arg2 != 0:
                raise ValueError(
                    "STOP nie przyjmuje argumentów."
                )

            self.sequence = self.sequence % 255 + 1

            record = {
                "sequence": self.sequence,
                "target": target,
                "command": command,
                "arg1": arg1,
                "arg2": arg2,
                "name": "STOP",
                "status": "SIMULATED"
            }

            self.history.append(record)

            print(
                f"[SIMULATOR] STOP przyjęty | "
                f"kanał={target} | "
                f"numer={self.sequence}"
            )

            return {
                "accepted": True,
                "simulated": True,
                "sequence": self.sequence
            }

    def get_history(self):
        """Zwraca historię komend."""

        return list(self.history)

    async def disconnect(self):
        """Wyłącza symulator."""

        self.connected = False

        print("[SIMULATOR] Zatrzymano.")