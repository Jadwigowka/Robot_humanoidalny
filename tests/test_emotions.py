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


def test_bridge_mapping():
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


async def run_simulator_test():
    sim = RobotSimulator()
    for emotion in EXPECTED:
        result = await sim.send_emotion(emotion)
        assert result["accepted"] is True
    assert len(sim.get_history()) == len(EXPECTED)
    assert sim.current_emotion == "nostalgia"
    await sim.disconnect()


def test_simulator():
    asyncio.run(run_simulator_test())
