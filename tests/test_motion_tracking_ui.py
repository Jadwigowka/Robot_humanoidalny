from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def test_motion_tracking_ui_has_explicit_consent_and_stop_controls():
    html = read("desktop_app/web/index.html")
    for element_id in (
        "pose-overlay", "motion-consent", "motion-start", "motion-stop",
        "motion-min-angle", "motion-max-angle",
    ):
        assert f'id="{element_id}"' in html


def test_motion_tracking_sends_joint_angles_not_camera_frames():
    app = read("desktop_app/web/app.js")
    assert 'post("/api/robot/motion/pose",{commands})' in app
    assert "detectForVideo(video" in app
    assert "image:" not in app[app.index("async function motionTrackingFrame"):app.index('$("#motion-start")')]


def test_motion_tracking_api_is_routed_to_validated_robot_control():
    server = read("desktop_app/server.py")
    control = read("desktop_app/robot_control.py")
    assert 'parsed.path == "/api/robot/motion/pose"' in server
    assert 'self.robot.motion_pose(data.get("commands"))' in server
    assert "validate_joint_target" in control


def test_arm_firmware_supports_bounded_position_commands():
    for path in ("Huby/left_arm.py", "Huby/right_arm.py"):
        firmware = read(path)
        assert "silnik.run_target(120, kat, wait=False)" in firmware
        assert "komenda == 5" in firmware
        assert "shoulder_pitch.reset_angle(0)" in firmware
        assert "elbow_pitch.reset_angle(0)" in firmware
