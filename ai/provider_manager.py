"""Wspólny menedżer Gemini i API zgodnych z OpenAI (Groq, DeepSeek, OpenRouter)."""
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

def load_env_file(env_path=None):
    """Wczytuje .env z katalogu projektu bez nadpisywania zmiennych systemowych."""
    path = Path(env_path) if env_path else Path(__file__).resolve().parents[1] / ".env"
    if not path.is_file():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if not key or key in os.environ:
            continue
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        elif " #" in value:
            value = value.split(" #", 1)[0].rstrip()
        os.environ[key] = value


DEFAULT_CONFIG = {
    "active_provider": "gemini",
    "fallback": ["gemini", "groq", "deepseek", "openrouter"],
    "request_timeout": 45,
    "providers": {
        "gemini": {"enabled": True, "model": "gemini-3.8-flash", "api_key_env": "GEMINI_API_KEY"},
        "groq": {"enabled": True, "model": "openai/gpt-oss-20b", "base_url": "https://api.groq.com/openai/v1", "api_key_env": "GROQ_API_KEY"},
        "deepseek": {"enabled": True, "model": "deepseek-flash", "base_url": "https://api.deepseek.com", "api_key_env": "DEEPSEEK_API_KEY"},
        "openrouter": {"enabled": True, "model": "openrouter/free", "base_url": "https://openrouter.ai/api/v1", "api_key_env": "OPENROUTER_API_KEY"}
    }
}


class ProviderError(RuntimeError):
    pass


class ProviderManager:
    def __init__(self, config_path=None):
        load_env_file()
        self.config_path = Path(config_path or Path(__file__).resolve().parents[1] / "ai_config.json")
        self.config = self._load_config()
        self.active_provider = self.config.get("active_provider", "gemini")
        self.last_provider = None
        self.last_error = None
        self._gemini_client = None

    def _load_config(self):
        if not self.config_path.exists():
            return json.loads(json.dumps(DEFAULT_CONFIG))
        try:
            loaded = json.loads(self.config_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise ProviderError(f"Nie można odczytać konfiguracji: {error}") from error
        config = json.loads(json.dumps(DEFAULT_CONFIG))
        config.update({k: v for k, v in loaded.items() if k != "providers"})
        config["providers"].update(loaded.get("providers", {}))
        return config

    def save_config(self):
        self.config["active_provider"] = self.active_provider
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        self.config_path.write_text(json.dumps(self.config, ensure_ascii=False, indent=4), encoding="utf-8")

    def set_active_provider(self, name):
        name = str(name).strip().lower()
        settings = self.config["providers"].get(name)
        if settings is None:
            raise ValueError(f"Nieznany dostawca: {name}")
        if not settings.get("enabled", True):
            raise ProviderError(f"Dostawca {name} jest wyłączony.")
        key_env = settings.get("api_key_env")
        if key_env and not os.getenv(key_env):
            raise ProviderError(f"Brak klucza API: {key_env}")
        self.active_provider = name
        return name

    def available_providers(self):
        result = []
        for name, settings in self.config["providers"].items():
            env = settings.get("api_key_env")
            result.append({
                "name": name,
                "available": settings.get("enabled", True) and (not env or bool(os.getenv(env))),
                "active": name == self.active_provider,
                "model": settings.get("model")
            })
        return result

    def _order(self):
        configured = self.config["providers"]
        fallback = self.config.get("fallback", []) if self.config.get("fallback_enabled", True) else []
        candidates = [self.active_provider, *fallback]
        return list(dict.fromkeys(name for name in candidates if name in configured))

    def set_fallback_enabled(self, enabled):
        self.config["fallback_enabled"] = bool(enabled)
        self.save_config()
        return self.config["fallback_enabled"]

    @staticmethod
    def _key(name, settings):
        env = settings.get("api_key_env")
        key = os.getenv(env) if env else None
        if not key:
            raise ProviderError(f"Brak klucza API dla {name}. Ustaw {env}.")
        return key

    def _gemini(self, settings, system, messages, schema, temperature):
        try:
            from google import genai
            from google.genai import types
        except ImportError as error:
            raise ProviderError("Zainstaluj google-genai dla Gemini.") from error
        key = self._key("gemini", settings)
        if self._gemini_client is None:
            self._gemini_client = genai.Client(api_key=key)
        prompt = "\n\n".join(
            ("Użytkownik" if m["role"] == "user" else "Asystent") + ": " + str(m["content"])
            for m in messages
        )
        options = {"system_instruction": system}
        if schema is not None:
            options.update(response_mime_type="application/json", response_json_schema=schema)
        if temperature is not None:
            options["temperature"] = temperature
        response = self._gemini_client.models.generate_content(
            model=settings["model"], contents=prompt,
            config=types.GenerateContentConfig(**options)
        )
        if not response.text:
            raise ProviderError("Gemini zwróciło pustą odpowiedź.")
        return response.text

    def _compatible(self, name, settings, system, messages, schema, temperature):
        key = self._key(name, settings)
        base = settings.get("base_url", "").rstrip("/")
        if not base:
            raise ProviderError(f"Brak base_url dla {name}.")
        request_messages = [{"role": "system", "content": system}, *messages]
        payload = {"model": settings["model"], "messages": request_messages}
        if temperature is not None:
            payload["temperature"] = temperature
        if schema is not None:
            payload["response_format"] = {"type": "json_object"}
            request_messages[0]["content"] += (
                "\nZwróć poprawny JSON zgodny ze schematem: "
                + json.dumps(schema, ensure_ascii=False)
            )
        headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
        if name == "openrouter":
            headers["HTTP-Referer"] = "https://github.com/Jadwigowka/Robot_humanoidalny"
            headers["X-Title"] = "Robot humanoidalny LEGO SPIKE Prime"
        req = urllib.request.Request(
            base + "/chat/completions",
            data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=float(self.config.get("request_timeout", 45))) as response:
                data = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")[:800]
            raise ProviderError(f"{name} HTTP {error.code}: {detail}") from error
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            raise ProviderError(f"Błąd połączenia z {name}: {error}") from error
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as error:
            raise ProviderError(f"{name}: nieoczekiwany format odpowiedzi.") from error
        if not isinstance(content, str) or not content:
            raise ProviderError(f"{name}: pusta lub nieobsługiwana odpowiedź.")
        return content

    def _request(self, name, system, messages, schema, temperature):
        settings = self.config["providers"][name]
        if not settings.get("enabled", True):
            raise ProviderError(f"Dostawca {name} jest wyłączony.")
        if name == "gemini":
            return self._gemini(settings, system, messages, schema, temperature)
        return self._compatible(name, settings, system, messages, schema, temperature)

    def generate(self, system_instruction, messages, json_schema=None, temperature=None):
        errors = []
        for name in self._order():
            try:
                result = self._request(name, system_instruction, messages, json_schema, temperature)
                self.last_provider, self.last_error = name, None
                return result
            except Exception as error:
                self.last_error = str(error)
                errors.append(f"{name}: {error}")
        raise ProviderError("Żaden dostawca AI nie odpowiedział.\n" + "\n".join(errors))

    def generate_text(self, system_instruction, prompt, history=None):
        messages = list(history or [])
        messages.append({"role": "user", "content": str(prompt)})
        return self.generate(system_instruction, messages)

    def generate_json(self, system_instruction, prompt, schema, history=None):
        """Pobiera JSON; błędny format odpowiedzi uruchamia fallback."""
        messages = list(history or [])
        messages.append({"role": "user", "content": str(prompt)})
        errors = []

        for name in self._order():
            try:
                raw = self._request(name, system_instruction, messages, schema, 0.1)
                try:
                    result = json.loads(raw)
                except (TypeError, json.JSONDecodeError) as error:
                    raise ProviderError(
                        f"Niepoprawny JSON od {name}: {raw!r}"
                    ) from error

                self.last_provider = name
                self.last_error = None
                return result
            except Exception as error:
                self.last_error = str(error)
                errors.append(f"{name}: {error}")

        raise ProviderError(
            "Żaden dostawca AI nie zwrócił poprawnego JSON.\n" + "\n".join(errors)
        )

    def close(self):
        if self._gemini_client is not None:
            self._gemini_client.close()
            self._gemini_client = None
