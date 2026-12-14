"""Test mapowania emocji i symulatora bez BLE oraz fizycznych hubów."""

import ast
import asyncio
from pathlib import Path
from robot_simulator import RobotSimulator, EMOTION_CODES

EXPECTED = [
    "zlosc", "radosc", "smutek", "zdziwienie", "zauroczenie",
    "strach", "wstret", "wstyd", "zazdrosc", "duma", "ulga",
    "nadzieja", "rozczarowanie", "ekscytacja", "nostalgia",
]


def check_bridge_mapping():
    source = (Path(__file__).resolve().parents[1] / "bridge_pc.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "EMOTION_CODES"
            for target in node.targets
        ):
            mapping = ast.literal_eval(node.value)
            assert list(mapping) == EXPECTED
            return
    raise AssertionError("Brak EMOTION_CODES w bridge_pc.py")


async def check_simulator():
    sim = RobotSimulator()
    for emotion in EXPECTED:
        result = await sim.send_emotion(emotion)
        assert result["accepted"] is True
    assert len(sim.get_history()) == len(EXPECTED)
    assert sim.current_emotion == "nostalgia"
    await sim.disconnect()


if __name__ == "__main__":
    check_bridge_mapping()
    asyncio.run(check_simulator())
    print("OK: 15 emocji, mapowanie bridge i symulator.")
