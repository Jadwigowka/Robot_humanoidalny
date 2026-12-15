import pytest

from desktop_app.visual_programming import simulate_program, validate_program


def test_nested_if_and_repeat_execute_only_selected_branch():
    result = simulate_program(
        [
            {"type": "start"},
            {
                "type": "if_distance_below",
                "cm": 20,
                "then": [
                    {"type": "repeat", "times": 2, "body": [
                        {"type": "set_emotion", "emotion": "radosc"}
                    ]}
                ],
                "else": [{"type": "set_emotion", "emotion": "smutek"}],
            },
            {"type": "stop"},
        ],
        distance_cm=10,
    )
    assert result["simulation_only"] is True
    assert result["stopped"] is True
    assert [step["type"] for step in result["steps"]] == [
        "start", "if_distance_below", "repeat", "set_emotion",
        "set_emotion", "stop",
    ]


def test_else_branch_runs_when_distance_is_unknown_or_too_large():
    result = simulate_program(
        [
            {"type": "start"},
            {
                "type": "if_distance_below", "cm": 20,
                "then": [{"type": "set_emotion", "emotion": "radosc"}],
                "else": [{"type": "set_emotion", "emotion": "neutral"}],
            },
        ],
        distance_cm=50,
    )
    assert result["steps"][1]["condition"] is False
    assert result["steps"][2]["emotion"] == "neutral"


def test_motor_and_gaze_blocks_are_simulated_only():
    result = simulate_program([
        {"type": "start"},
        {"type": "gaze", "offset": -25},
        {"type": "motor_target", "target": 3, "motor": 0, "angle": 15},
    ])
    assert result["steps"][1]["offset"] == -25
    assert result["steps"][2]["simulated_only"] is True


@pytest.mark.parametrize("program", [
    [],
    [{"type": "run_python", "code": "import os"}],
    [{"type": "start"}, {"type": "wait", "seconds": 31}],
    [{"type": "start"}, {"type": "wait", "seconds": float("nan")}],
    [{"type": "start"}, {"type": "if_distance_below", "cm": 0}],
    [{"type": "start"}, {"type": "repeat", "times": 21, "body": []}],
    [{"type": "start"}, {"type": "set_emotion", "emotion": "unknown"}],
    [{"type": "wait", "seconds": 1}],
])
def test_invalid_or_unsupported_program_is_rejected(program):
    with pytest.raises(ValueError):
        validate_program(program)


def test_program_limits_total_nested_block_count():
    program = [{"type": "start"}, {
        "type": "repeat", "times": 1,
        "body": [{"type": "wait", "seconds": 1}] * 99,
    }]
    with pytest.raises(ValueError):
        validate_program(program)


def test_program_limits_nesting_depth():
    nested = [{"type": "wait", "seconds": 1}]
    for _ in range(9):
        nested = [{"type": "repeat", "times": 1, "body": nested}]
    with pytest.raises(ValueError):
        validate_program([{"type": "start"}] + nested)
