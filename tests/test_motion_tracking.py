import pytest

from ai.motion_tracking import (
    calculate_joint_angle,
    map_angle,
    validate_joint_target,
)


def test_calculate_joint_angle_for_right_angle():
    assert calculate_joint_angle((1, 0), (0, 0), (0, 1)) == pytest.approx(90)


def test_calculate_joint_angle_rejects_zero_length_vector():
    with pytest.raises(ValueError):
        calculate_joint_angle((0, 0), (0, 0), (1, 1))


def test_map_angle_clamps_and_maps_motor_range():
    assert map_angle(0, 0, 180, -35, 35) == -35
    assert map_angle(90, 0, 180, -35, 35) == 0
    assert map_angle(200, 0, 180, -35, 35) == 35


def test_map_angle_rejects_unsafe_motor_range():
    with pytest.raises(ValueError):
        map_angle(90, 0, 180, -120, 35)


@pytest.mark.parametrize("target,motor", [(3, 0), (3, 3), (4, 0), (4, 3)])
def test_validate_supported_arm_joints(target, motor):
    assert validate_joint_target(target, motor, 45) == {
        "target": target, "motor": motor, "angle": 45
    }


@pytest.mark.parametrize("target,motor,angle", [
    (1, 0, 0), (2, 0, 0), (3, 1, 0), (4, 2, 0),
    (3, 0, 91), (4, 3, -91),
])
def test_validate_rejects_unsupported_or_unsafe_joint(target, motor, angle):
    with pytest.raises(ValueError):
        validate_joint_target(target, motor, angle)
