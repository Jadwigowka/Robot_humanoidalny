"""Testy wielojęzycznej syntezy mowy bez sieci i urządzeń audio."""
from unittest.mock import patch
from ai.text_to_speech import TTS


def reset_config():
    TTS._config = {
        "provider": "auto",
        "language": "auto",
        "fallback": ["edge-tts", "gtts", "espeak-ng", "pyttsx3"],
        "rate": 150,
        "volume": 1.0,
    }


def test_language_aliases():
    reset_config()
    assert TTS._language("Hello there, how are you?", "en") == "en"
    assert TTS._language("Cześć, jak się masz?", "pl-PL") == "pl"
    assert TTS._language("Bonjour tout le monde", "fr") == "fr"
    assert TTS._language("Saluton, kiel vi fartas?", "eo") == "eo"
    assert TTS._language("Saluton, kiel vi fartas?", "esperanto") == "eo"
    assert TTS._language("nu, dobro", "interslavic") == "isv"
    assert TTS._language("Qapla!", "klingon") == "piqd"
    assert TTS._language("Oya, beratna", "Lang Belta") == "qdb"
    assert TTS._language("Dobrý den", "čeština") == "cs"
    assert TTS._language("Zdravo", "hr") == "hr"
    assert TTS._language("Saluton", "xextan") == "xex"
    assert TTS._language("Hallo", "afrikaans") == "af"
    assert TTS._language("Bonjour", "zh-cn") == "zh"


def test_language_detection_uses_confidence_and_fallback():
    import sys
    from types import SimpleNamespace

    reset_config()
    detector = SimpleNamespace(seed=None)
    fake_langdetect = SimpleNamespace(
        DetectorFactory=detector,
        detect_langs=lambda text: [SimpleNamespace(lang="en", prob=0.95)],
    )
    with patch.dict(sys.modules, {"langdetect": fake_langdetect}):
        assert TTS.detect_language("This is a sufficiently clear English sentence.") == "en"

    fake_langdetect.detect_langs = lambda text: [SimpleNamespace(lang="de", prob=0.40)]
    with patch.dict(sys.modules, {"langdetect": fake_langdetect}):
        assert TTS.detect_language("Short unclear text", fallback="pl") == "pl"


def test_fallback_to_second_engine():
    reset_config()
    with patch.object(TTS, "_speak_piper", side_effect=RuntimeError("offline")), patch.object(TTS, "_speak_espeak", side_effect=RuntimeError("offline")), patch.object(TTS, "_speak_pyttsx3", side_effect=RuntimeError("offline")), patch.object(TTS, "_speak_edge", side_effect=RuntimeError("offline")), patch.object(TTS, "_speak_gtts", return_value=None):
        result = TTS.say("Hello, this is a test.", language="en")
    assert result == {"spoken": True, "provider": "gtts", "language": "en", "approximation": False}


def test_manual_provider_is_tried_first():
    reset_config()
    TTS._config["provider"] = "pyttsx3"
    with patch.object(TTS, "_speak_pyttsx3", return_value=None) as local:
        result = TTS.say("Dzień dobry.", language="pl")
    local.assert_called_once()
    assert result["provider"] == "pyttsx3"


def test_esperanto_uses_espeak_ng_fallback():
    reset_config()
    with patch.object(TTS, "_speak_espeak", return_value=None) as esperanto:
        result = TTS.say("Saluton, mondo!", language="eo")
    esperanto.assert_called_once()
    assert result == {"spoken": True, "provider": "espeak-ng", "language": "eo", "approximation": False}


def test_empty_text_does_not_speak():
    reset_config()
    assert TTS.say("   ")["spoken"] is False


def test_pyttsx3_does_not_use_wrong_language_voice():
    from types import SimpleNamespace
    import sys

    class FakeEngine:
        def __init__(self, voices):
            self.voices = voices
            self.selected_voice = None

        def getProperty(self, name):
            return self.voices

        def setProperty(self, name, value):
            if name == "voice":
                self.selected_voice = value

        def say(self, text):
            pass

        def runAndWait(self):
            pass

    english_voice = SimpleNamespace(id="english", name="Microsoft Desktop English", languages=[b"\\\x05en-us"])
    engine = FakeEngine([english_voice])
    fake_module = SimpleNamespace(init=lambda: engine)
    TTS._engine = None
    with patch.dict(sys.modules, {"pyttsx3": fake_module}):
        TTS._speak_pyttsx3("Hello", "en", 150, 1.0)
    assert engine.selected_voice == "english"

    for language in ("pl", "de"):
        engine_without_language = FakeEngine([english_voice])
        TTS._engine = engine_without_language
        with patch.dict(sys.modules, {"pyttsx3": fake_module}):
            try:
                TTS._speak_pyttsx3("Test", language, 150, 1.0)
            except Exception as error:
                assert "Brak lokalnego głosu pyttsx3" in str(error)
            else:
                raise AssertionError(
                    f"pyttsx3 nie może użyć głosu en dla języka {language}"
                )
    TTS._engine = None


if __name__ == "__main__":
    test_language_aliases()
    test_fallback_to_second_engine()
    test_manual_provider_is_tried_first()
    test_esperanto_uses_espeak_ng_fallback()
    test_empty_text_does_not_speak()
    test_pyttsx3_does_not_use_wrong_language_voice()
    print("OK: języki, wybór silnika i fallback TTS.")
