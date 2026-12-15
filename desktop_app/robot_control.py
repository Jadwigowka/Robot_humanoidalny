"""Asynchroniczny adapter BLE dla lokalnego panelu Robot Studio."""
import asyncio
import threading


class RobotControl:
    def __init__(self):
        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(target=self.loop.run_forever, daemon=True)
        self.thread.start()
        self.bridge = None

    def _run(self, coroutine, timeout=40):
        future = asyncio.run_coroutine_threadsafe(coroutine, self.loop)
        return future.result(timeout=timeout)

    async def _connect(self):
        from bridge_pc import RobotBridge
        if self.bridge and self.bridge.client and self.bridge.client.is_connected:
            return {"connected": True}
        self.bridge = RobotBridge()
        await self.bridge.connect()
        return {"connected": True}

    def connect(self):
        return self._run(self._connect())

    def status(self):
        connected = bool(
            self.bridge and self.bridge.client and self.bridge.client.is_connected
        )
        return {"connected": connected, "hub_name": "Pybricks Hub"}

    async def _motor(self, target, motor, speed):
        if not self.bridge or not self.bridge.client or not self.bridge.client.is_connected:
            raise ConnectionError("Najpierw połącz się z głównym hubem.")
        return await self.bridge.send_motor(target, motor, speed)

    def motor(self, target, motor, speed):
        return self._run(self._motor(target, motor, speed), timeout=12)

    async def _stop(self):
        if not self.bridge or not self.bridge.client or not self.bridge.client.is_connected:
            raise ConnectionError("Hub nie jest połączony.")
        return await self.bridge.emergency_stop()

    def stop(self):
        return self._run(self._stop(), timeout=12)

    async def _emotion(self, emotion):
        if not self.bridge or not self.bridge.client or not self.bridge.client.is_connected:
            raise ConnectionError("Najpierw połącz się z głównym hubem.")
        return await self.bridge.send_emotion(emotion)

    def emotion(self, emotion):
        return self._run(self._emotion(str(emotion)), timeout=12)

    async def _gaze(self, offset):
        if not self.bridge or not self.bridge.client or not self.bridge.client.is_connected:
            raise ConnectionError("Najpierw połącz się z głównym hubem.")
        return await self.bridge.send_gaze(int(offset))

    def gaze(self, offset):
        return self._run(self._gaze(offset), timeout=12)

    async def _disconnect(self):
        if self.bridge:
            await self.bridge.disconnect()
        return {"connected": False}

    def disconnect(self):
        return self._run(self._disconnect(), timeout=12)
