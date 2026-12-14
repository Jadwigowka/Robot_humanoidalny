"""Testy wielojęzycznej syntezy mowy bez sieci i urządzeń audio."""
from unittest.mock import patch
from ai.text_to_speech import TTS


def reset_config():
    TTS._config = {
        "provider": "auto",
        "language": "auto",
        "fallback": ["edge-tts", "gtts", "pyttsx3"],
        "rate": 150,
        "volume": 1.0,
    }


def test_language_aliases():
    reset_config()
    assert TTS._language("Hello there, how are you?", "en") == "en"
    assert TTS._language("Cześć, jak się masz?", "pl-PL") == "pl"
    assert TTS._language("Bonjour tout le monde", "fr") == "fr"


def test_fallback_to_second_engine():
    reset_config()
    with patch.object(TTS, "_speak_edge", side_effect=RuntimeError("offline")), patch.object(TTS, "_speak_gtts", return_value=None):
        result = TTS.say("Hello, this is a test.", language="en")
    assert result == {"spoken": True, "provider": "gtts", "language": "en"}


def test_manual_provider_is_tried_first():
    reset_config()
    TTS._config["provider"] = "pyttsx3"
    with patch.object(TTS, "_speak_pyttsx3", return_value=None) as local:
        result = TTS.say("Dzień dobry.", language="pl")
    local.assert_called_once()
    assert result["provider"] == "pyttsx3"


def test_empty_text_does_not_speak():
    reset_config()
    assert TTS.say("   ")["spoken"] is False


if __name__ == "__main__":
    test_language_aliases()
    test_fallback_to_second_engine()
    test_manual_provider_is_tried_first()
    test_empty_text_does_not_speak()
    print("OK: języki, wybór silnika i fallback TTS.")
