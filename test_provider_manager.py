"""Testy fallbacku bez dostępu do sieci."""
import json
import tempfile
from pathlib import Path
from ai.provider_manager import ProviderManager, ProviderError


def create_manager():
    temp = tempfile.TemporaryDirectory()
    path = Path(temp.name) / "config.json"
    path.write_text(json.dumps({
        "active_provider": "first",
        "fallback": ["second"],
        "providers": {
            "first": {"enabled": True, "model": "a", "api_key_env": ""},
            "second": {"enabled": True, "model": "b", "api_key_env": ""}
        }
    }), encoding="utf-8")
    return temp, ProviderManager(path)


def test_fallback():
    temp, manager = create_manager()
    calls = []

    def fake(name, system, messages, schema, temperature):
        calls.append(name)
        if name == "first":
            raise ProviderError("test")
        return "odpowiedź"

    manager._request = fake
    assert manager.generate_text("system", "pytanie") == "odpowiedź"
    assert calls == ["first", "second"]
    assert manager.last_provider == "second"
    temp.cleanup()


def test_fallback_disabled():
    temp, manager = create_manager()
    manager.config["fallback_enabled"] = False
    assert manager._order() == ["first"]
    temp.cleanup()


def test_failure():
    temp, manager = create_manager()
    manager._request = lambda *args: (_ for _ in ()).throw(ProviderError("test"))
    try:
        manager.generate_text("system", "pytanie")
    except ProviderError as error:
        assert "Żaden dostawca" in str(error)
    else:
        raise AssertionError("Oczekiwano ProviderError")
    temp.cleanup()

def test_json_fallback_on_invalid_response():
    temp, manager = create_manager()
    calls = []

    def fake(name, system, messages, schema, temperature):
        calls.append(name)
        if name == "first":
            return "to nie jest JSON"
        return '{"ok": true}'

    manager._request = fake
    result = manager.generate_json("system", "pytanie", {"type": "OBJECT"})
    assert result == {"ok": True}
    assert calls == ["first", "second"]
    assert manager.last_provider == "second"
    assert manager.last_error is None
    manager.close()
    temp.cleanup()


def test_json_fallback_disabled():
    temp, manager = create_manager()
    manager.config["fallback_enabled"] = False
    manager._request = lambda *args: "błędny JSON"

    try:
        manager.generate_json("system", "pytanie", {"type": "OBJECT"})
    except ProviderError as error:
        assert "Żaden dostawca AI" in str(error)
    else:
        raise AssertionError("Oczekiwano ProviderError")

    manager.close()
    temp.cleanup()



def test_load_env_file():
    import os
    from ai.provider_manager import load_env_file

    temp = tempfile.TemporaryDirectory()
    env_path = Path(temp.name) / ".env"
    env_path.write_text(
        'ROBOT_TEST_KEY="test-value"\\n'
        'ROBOT_TEST_COMMENT=value # komentarz\\n'
        '# komentarz\\n',
        encoding="utf-8",
    )
    os.environ.pop("ROBOT_TEST_KEY", None)
    os.environ.pop("ROBOT_TEST_COMMENT", None)
    load_env_file(env_path)
    assert os.environ["ROBOT_TEST_KEY"] == "test-value"
    assert os.environ["ROBOT_TEST_COMMENT"] == "value"
    os.environ.pop("ROBOT_TEST_KEY", None)
    os.environ.pop("ROBOT_TEST_COMMENT", None)
    temp.cleanup()


if __name__ == "__main__":
    test_fallback()
    test_fallback_disabled()
    test_failure()
    test_json_fallback_on_invalid_response()
    test_json_fallback_disabled()
    test_load_env_file()
    print("OK: fallback tekstowy, JSON, wyłączenie fallbacku i błędy.")
