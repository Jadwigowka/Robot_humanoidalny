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

    async def _motor_target(self, target, motor, angle):
        if not self.bridge or not self.bridge.client or not self.bridge.client.is_connected:
            raise ConnectionError("Najpierw połącz się z głównym hubem.")
        return await self.bridge.send_motor_target(target, motor, angle)

    def motor_target(self, target, motor, angle):
        return self._run(self._motor_target(target, motor, angle), timeout=12)

    async def _motion_pose(self, commands):
        from ai.motion_tracking import validate_joint_target

        if not isinstance(commands, list) or not 1 <= len(commands) <= 4:
            raise ValueError("Poza musi zawierać od 1 do 4 komend silników.")
        validated = [
            validate_joint_target(item.get("target"), item.get("motor"), item.get("angle"))
            for item in commands
            if isinstance(item, dict)
        ]
        if len(validated) != len(commands):
            raise ValueError("Każda komenda pozy musi być obiektem.")
        keys = [(item["target"], item["motor"]) for item in validated]
        if len(keys) != len(set(keys)):
            raise ValueError("Poza zawiera powtórzone silniki.")
        if not self.bridge or not self.bridge.client or not self.bridge.client.is_connected:
            raise ConnectionError("Najpierw połącz się z głównym hubem.")
        results = []
        try:
            for item in validated:
                result = await self.bridge.send_motor_target(
                    item["target"], item["motor"], item["angle"]
                )
                results.append(result)
        except Exception:
            try:
                await self.bridge.emergency_stop()
            except Exception:
                pass
            raise
        return {"commands_sent": len(results), "results": results}

    def motion_pose(self, commands):
        return self._run(self._motion_pose(commands), timeout=20)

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
