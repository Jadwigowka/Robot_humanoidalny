import pytest

from desktop_app.visual_programming import simulate_program, validate_program


def test_visual_program_simulates_supported_block_sequence():
    result = simulate_program(
        [
            {"type": "start"},
            {"type": "wait", "seconds": 1.5},
            {"type": "if_distance_below", "cm": 20},
            {"type": "set_emotion", "emotion": "surprised"},
            {"type": "stop"},
        ],
        distance_cm=10,
    )
    assert result["simulation_only"] is True
    assert len(result["steps"]) == 5
    assert result["steps"][2]["condition"] is True


def test_visual_program_does_not_trigger_distance_condition_when_far_away():
    result = simulate_program(
        [{"type": "if_distance_below", "cm": 20}],
        distance_cm=50,
    )
    assert result["steps"][0]["condition"] is False


@pytest.mark.parametrize(
    "program",
    [
        [],
        [{"type": "run_python", "code": "import os"}],
        [{"type": "wait", "seconds": 31}],
        [{"type": "if_distance_below", "cm": 0}],
        [{"type": "set_emotion", "emotion": "unknown"}],
    ],
)
def test_visual_program_rejects_invalid_or_unsupported_blocks(program):
    with pytest.raises(ValueError):
        validate_program(program)


def test_visual_program_limits_block_count():
    with pytest.raises(ValueError):
        validate_program([{"type": "start"}] * 101)
