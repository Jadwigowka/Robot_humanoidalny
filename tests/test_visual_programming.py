import re
from pathlib import Path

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



def test_emotion_dashboard_matches_all_firmware_emotions():
    root = Path(__file__).resolve().parents[1]
    html = (root / "desktop_app" / "web" / "index.html").read_text(encoding="utf-8")
    bridge = (root / "bridge_pc.py").read_text(encoding="utf-8")
    expected = [
        "zlosc", "radosc", "smutek", "zdziwienie", "zauroczenie",
        "strach", "wstret", "wstyd", "zazdrosc", "duma", "ulga",
        "nadzieja", "rozczarowanie", "ekscytacja", "nostalgia",
    ]
    emotion_view = html.split('<section id="view-emotions"', 1)[1].split("</section>", 1)[0]
    displayed = re.findall(r'data-emotion="([^"]+)"', emotion_view)
    assert displayed == expected
    assert "EMOTION_CODES" in bridge


def test_programming_workspace_has_both_editors_and_python_export():
    root = Path(__file__).resolve().parents[1]
    html = (root / "desktop_app" / "web" / "index.html").read_text(encoding="utf-8")
    blockly = (root / "desktop_app" / "web" / "blockly.js").read_text(encoding="utf-8")
    app = (root / "desktop_app" / "web" / "app.js").read_text(encoding="utf-8")
    assert 'data-program-tab="blocks"' in html
    assert 'data-program-tab="pybricks"' in html
    assert 'id="program-panel-blocks"' in html
    assert 'id="program-panel-pybricks"' in html
    assert 'id="python-download"' in html
    assert "function toPython()" in blockly
    assert "robot.motor_target(" in blockly
    assert 'function switchProgramTab(name)' in app
    assert "loadIDEStatus();" in app
    assert "nie jest to Pybricks MicroPython" in blockly


def test_motion_tracking_covers_face_hands_full_body_and_joint_readout():
    root = Path(__file__).resolve().parents[1]
    html = (root / "desktop_app" / "web" / "index.html").read_text(encoding="utf-8")
    app = (root / "desktop_app" / "web" / "app.js").read_text(encoding="utf-8")
    assert 'id="motion-joints"' in html
    assert "FaceLandmarker.createFromOptions" in app
    assert "FACE_LANDMARKS_TESSELATION" in app
    assert "HandLandmarker.createFromOptions" in app
    assert '"Kolano L"' in app and '"Kostka P"' in app
    assert 'CIAŁO ' in app and 'TWARZ ' in app
    assert "updateJointReadout(state.smoothedPose)" in app


def test_motion_tracking_has_black_dots_only_view():
    root = Path(__file__).resolve().parents[1]
    html = (root / "desktop_app" / "web" / "index.html").read_text(encoding="utf-8")
    app = (root / "desktop_app" / "web" / "app.js").read_text(encoding="utf-8")
    css = (root / "desktop_app" / "web" / "style.css").read_text(encoding="utf-8")
    assert 'id="motion-view-mode"' in html
    assert 'option value="dots">Same punkty na czarnym tle' in html
    assert 'value==="dots"' in app
    assert 'fillStyle="#000000"' in app
    assert 'classList.toggle("dots-only"' in app
    assert ".camera-stage.dots-only video{visibility:hidden}" in css
    assert "if(!dotsOnly) for(const [a,b] of POSE_CONNECTIONS)" in app


def test_motion_tracking_samples_dense_torso_and_leg_silhouette_points():
    root = Path(__file__).resolve().parents[1]
    app = (root / "desktop_app" / "web" / "app.js").read_text(encoding="utf-8")
    html = (root / "desktop_app" / "web" / "index.html").read_text(encoding="utf-8")
    assert "outputSegmentationMasks:true" in app
    assert "function sampleSilhouettePoints(mask,landmarks)" in app
    assert 'band(cx,y,Math.max(tw*0.42,0.025),"klatka")' in app
    assert '"noga"+side' in app
    assert "result.segmentationMasks?.[0]" in app
    assert "DODATKOWE " in app
    assert "punkty obrysu klatki piersiowej, brzucha, ud i łydek" in html
