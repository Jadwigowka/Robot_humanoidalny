import asyncio
import base64

import pytest

from desktop_app.ai_control import AIControl


class FakeBridge:
    def analyze_image(self, image_data, prompt):
        assert image_data.startswith(b"\\xff\\xd8")
        return "Rozpoznano obraz."


def make_control():
    control = AIControl.__new__(AIControl)
    control._initialized = True
    control.bridge = FakeBridge()
    return control


def test_vision_accepts_jpeg_and_returns_analysis():
    control = make_control()
    encoded = base64.b64encode(b"\\xff\\xd8fake-jpeg").decode("ascii")

    result = asyncio.run(control._vision(encoded, "Co widzisz?"))

    assert result == "Rozpoznano obraz."


def test_vision_rejects_invalid_base64():
    control = make_control()

    with pytest.raises(ValueError, match="Nieprawidłowe dane obrazu"):
        asyncio.run(control._vision("not base64!", "Opis"))


def test_vision_rejects_unknown_image_format():
    control = make_control()
    encoded = base64.b64encode(b"plain text").decode("ascii")

    with pytest.raises(ValueError, match="formaty obrazu"):
        asyncio.run(control._vision(encoded, "Opis"))


def test_vision_rejects_image_over_limit():
    control = make_control()
    encoded = base64.b64encode(b"\\xff\\xd8" + b"x" * (5 * 1024 * 1024)).decode("ascii")

    with pytest.raises(ValueError, match="5 MB"):
        asyncio.run(control._vision(encoded, "Opis"))


def test_chat_rejects_empty_and_oversized_input():
    control = make_control()

    with pytest.raises(ValueError, match="Wpisz wiadomość"):
        control.chat("   ")
    with pytest.raises(ValueError, match="8000"):
        control.chat("x" * 8001)
