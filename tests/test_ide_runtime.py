import pytest

from desktop_app.ide_runtime import execute_ide_program, validate_ide_program


class FakeRobot:
    def __init__(self, fail_at=None):
        self.calls = []
        self.fail_at = fail_at

    def _call(self, name, *args):
        self.calls.append((name, *args))
        if self.fail_at == name:
            raise RuntimeError("simulated failure")
        return {"accepted": True}

    def emotion(self, emotion):
        return self._call("emotion", emotion)

    def gaze(self, offset):
        return self._call("gaze", offset)

    def motor_target(self, target, motor, angle):
        return self._call("motor_target", target, motor, angle)

    def stop(self):
        return self._call("stop")


def test_program_without_motor_motion_runs_without_physical_approval():
    robot = FakeRobot()
    result = execute_ide_program(
        [{"type": "emotion", "emotion": "radosc"}, {"type": "gaze", "offset": 20}],
        robot,
    )
    assert result["executed"] == 2
    assert robot.calls == [("emotion", "radosc"), ("gaze", 20)]


def test_motor_motion_requires_explicit_approval():
    program = [{"type": "motor_target", "target": 3, "motor": 0, "angle": 20}]
    with pytest.raises(PermissionError):
        validate_ide_program(program)
    assert validate_ide_program(program, physical_approval=True)[0]["angle"] == 20


@pytest.mark.parametrize("program", [
    [{"type": "run_python", "code": "import os"}],
    [{"type": "motor_target", "target": 1, "motor": 0, "angle": 10}],
    [{"type": "motor_target", "target": 3, "motor": 1, "angle": 10}],
    [{"type": "motor_target", "target": 3, "motor": 0, "angle": 26}],
    [{"type": "gaze", "offset": 101}],
    [{"type": "wait", "seconds": 5.1}, {"type": "wait", "seconds": 5.1}],
    [{"type": "wait", "seconds": True}],
    [{"type": "emotion", "emotion": "not-an-emotion"}],
])
def test_invalid_program_is_rejected(program):
    with pytest.raises((ValueError, PermissionError)):
        validate_ide_program(program, physical_approval=True)


def test_whole_program_is_validated_before_first_action():
    robot = FakeRobot()
    program = [
        {"type": "emotion", "emotion": "radosc"},
        {"type": "run_python", "code": "while True: pass"},
    ]
    with pytest.raises(ValueError):
        execute_ide_program(program, robot)
    assert robot.calls == []


def test_failure_triggers_emergency_stop():
    robot = FakeRobot(fail_at="motor_target")
    with pytest.raises(RuntimeError):
        execute_ide_program(
            [{"type": "motor_target", "target": 4, "motor": 3, "angle": -10}],
            robot,
            physical_approval=True,
        )
    assert robot.calls[-1] == ("stop",)


def test_wait_uses_injected_sleep_function():
    robot = FakeRobot()
    waited = []
    result = execute_ide_program(
        [{"type": "wait", "seconds": 0.25}],
        robot,
        sleep=waited.append,
    )
    assert waited == [0.25]
    assert result["executed"] == 1
