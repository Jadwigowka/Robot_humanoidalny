import pytest

from ai.personality import PersonalityManager
from ai.voice_activity import SpeechInterrupt
from desktop_app.plugin_sdk import EventBus, PluginContext, PluginPermissionError
from desktop_app.visual_programming import simulate_program
from desktop_app.skill_library import SkillLibrary
from desktop_app.plugin_reviews import PluginReviews


def test_personality_requires_opt_in_and_respects_quiet_hours(tmp_path):
    manager = PersonalityManager(tmp_path / "personality.json")
    assert not manager.may_initiate(12, 600, True)
    manager.set_proactive(True)
    assert manager.may_initiate(12, 600, True)
    assert not manager.may_initiate(23, 600, True)
    assert manager.set_profile("curious")["profile"] == "curious"


def test_personality_rejects_unknown_profile(tmp_path):
    with pytest.raises(ValueError):
        PersonalityManager(tmp_path / "p.json").set_profile("unbounded")


def test_voice_activity_interrupts_after_consecutive_frames():
    detector = SpeechInterrupt(threshold=100, consecutive_frames=2)
    loud = (1000).to_bytes(2, "little", signed=True) * 100
    assert not detector.feed_pcm(loud)
    assert detector.feed_pcm(loud)
    assert detector.interruptible_wait(0)


def test_voice_activity_supports_python_313_without_audioop():
    detector = SpeechInterrupt(threshold=100, consecutive_frames=1)
    loud_24_bit = (1000).to_bytes(3, "little", signed=True) * 20
    assert detector.feed_pcm(loud_24_bit, sample_width=3)


def test_voice_activity_monitor_stops_tts_on_consecutive_loud_frames(monkeypatch):
    import sys
    import threading
    import types

    stop_event = threading.Event()
    calls = []

    class FakeStream:
        def read(self, chunk, exception_on_overflow=False):
            return (1000).to_bytes(2, "little", signed=True) * chunk

    class FakeMicrophone:
        CHUNK = 4
        SAMPLE_WIDTH = 2

        def __init__(self, device_index=None):
            self.stream = FakeStream()

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    fake_sr = types.SimpleNamespace(Microphone=FakeMicrophone)
    monkeypatch.setitem(sys.modules, "speech_recognition", fake_sr)

    def stop_speech():
        calls.append("stopped")
        stop_event.set()

    detector = SpeechInterrupt(threshold=100, consecutive_frames=2)
    result = detector.monitor_microphone(
        stop_event,
        lambda: True,
        stop_speech,
    )
    assert result["monitored"] is True
    assert calls == ["stopped"]


def test_plugin_context_enforces_capabilities():
    context = PluginContext("sample", ["memory.read"], {"read": lambda: "ok"})
    assert context.call("memory.read", "read") == "ok"
    with pytest.raises(PluginPermissionError):
        context.call("robot.control", "move")


def test_event_bus_dispatches_events():
    bus = EventBus()
    seen = []
    bus.subscribe("obstacle.detected", lambda payload: seen.append(payload["cm"]))
    assert bus.publish("obstacle.detected", {"cm": 12}) == [None]
    assert seen == [12]


def test_visual_programming_is_simulation_only():
    result = simulate_program([
        {"type": "start"},
        {"type": "if_distance_below", "cm": 20},
        {"type": "stop"},
    ], distance_cm=10)
    assert result["simulation_only"] is True
    assert result["steps"][1]["condition"] is True


def test_visual_programming_rejects_unknown_blocks():
    with pytest.raises(ValueError):
        simulate_program([{"type": "run_arbitrary_python"}])


def test_skill_library_stores_demonstration_without_executing(tmp_path):
    library = SkillLibrary(tmp_path / "skills.db")
    result = library.save("wave", [{"action": "emotion", "emotion": "happy"}])
    assert result["executable"] is False
    assert library.list()[0]["name"] == "wave"
    library.close()


def test_skill_library_rejects_unsafe_motor_values(tmp_path):
    library = SkillLibrary(tmp_path / "skills.db")
    with pytest.raises(ValueError):
        library.save("unsafe", [{"action": "motor_position", "target": 99,
                                 "motor": 0, "angle": 900}])
    library.close()


def test_plugin_reviews_are_local_and_validated(tmp_path):
    reviews = PluginReviews(tmp_path / "reviews.json")
    assert reviews.rate("sample", 5, "Works")["scope"] == "local"
    with pytest.raises(ValueError):
        reviews.rate("sample", 8)



def test_tts_stop_does_not_wait_for_synthesis_lock():
    import threading
    from ai.text_to_speech import TTS

    finished = threading.Event()
    TTS._lock.acquire()
    try:
        worker = threading.Thread(target=lambda: (TTS.stop(), finished.set()))
        worker.start()
        assert finished.wait(0.5)
        worker.join(timeout=0.5)
    finally:
        TTS._lock.release()


def test_tts_stop_terminates_active_player():
    from ai.text_to_speech import TTS

    class FakeProcess:
        def __init__(self):
            self.terminated = False
        def poll(self):
            return None if not self.terminated else 0
        def terminate(self):
            self.terminated = True
        def wait(self, timeout=None):
            return 0
        def kill(self):
            self.terminated = True

    previous = TTS._playback_process
    fake = FakeProcess()
    TTS._playback_process = fake
    try:
        assert TTS.stop()["stopped"] is True
        assert fake.terminated is True
    finally:
        TTS._playback_process = previous
