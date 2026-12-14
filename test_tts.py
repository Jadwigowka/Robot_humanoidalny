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


if __name__ == "__main__":
    test_language_aliases()
    test_fallback_to_second_engine()
    test_manual_provider_is_tried_first()
    test_esperanto_uses_espeak_ng_fallback()
    test_empty_text_does_not_speak()
    print("OK: języki, wybór silnika i fallback TTS.")
