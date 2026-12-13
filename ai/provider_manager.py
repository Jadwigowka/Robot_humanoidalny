"""Wspólny interfejs do wielu dostawców modeli językowych.

Obsługiwane typy:
- Gemini przez oficjalny pakiet google-genai.
- API zgodne z OpenAI: Groq, DeepSeek, OpenRouter i inne.
"""

import json
import os
import urllib.error
import urllib.request
from pathlib import Path


DEFAULT_CONFIG = {
    "active_provider": "gemini",
    "fallback": ["groq", "deepseek", "openrouter"],
    "providers": {
        "gemini": {
            "enabled": True,
            "model": "gemini-3.8-flash",
            "api_key_env": "GEMINI_API_KEY"
        },
        "groq": {
            "enabled": True,
            "model": "llama-3.3-70b-versatile",
            "base_url": "https://api.groq.com/openai/v1",
            "api_key_env": "GROQ_API_KEY"
        },
        "deepseek": {
            "enabled": True,
            "model": "deepseek-chat",
            "base_url": "https://api.deepseek.com",
            "api_key_env": "DEEPSEEK_API_KEY"
        },
        "openrouter": {
            "enabled": True,
            "model": "openai/gpt-oss-20b:free",
            "base_url": "https://openrouter.ai/api/v1",
            "api_key_env": "OPENROUTER_API_KEY"
        }
    },
    "request_timeout": 45
}


class ProviderError(RuntimeError):
    """Błąd komunikacji z dostawcą AI."""


class ProviderManager:
    """Wybiera dostawcę, normalizuje odpowiedzi i realizuje fallback."""

    def __init__(self, config_path=None):
        if config_path is None:
            config_path = Path(__file__).resolve().parents[1] / "ai_config.json"
        self.config_path = Path(config_path)
        self.config = self._load_config()
        self.active_provider = self.config.get("active_provider", "gemini")
        self.last_provider = None
        self.last_error = None
        self._gemini_client = None

    def _load_config(self):
        if not self.config_path.exists():
            return DEFAULT_CONFIG.copy()
        try:
            with self.config_path.open("r", encoding="utf-8") as file:
                loaded = json.load(file)
        except (OSError, json.JSONDecodeError) as error:
            raise ProviderError(f"Nie można odczytać {self.config_path}: {error}") from error

        config = json.loads(json.dumps(DEFAULT_CONFIG))
        config.update({key: value for key, value in loaded.items() if key != "providers"})
        config["providers"].update(loaded.get("providers", {}))
        return config

    def save_config(self):
        self.config["active_provider"] = self.active_provider
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        with self.config_path.open("w", encoding="utf-8") as file:
            json.dump(self.config, file, ensure_ascii=False, indent=4)

    def set_active_provider(self, name):
        name = str(name).strip().lower()
        if name not in self.config["providers"]:
            raise ValueError(f"Nieznany dostawca: {name}")
        provider = self.config["providers"][name]
        if not provider.get("enabled", True):
            raise ProviderError(f"Dostawca {name} jest wyłączony w konfiguracji.")
        key_name = provider.get("api_key_env")
        if key_name and not os.getenv(key_name):
            raise ProviderError(f"Brak klucza API w zmiennej środowiskowej {key_name}.")
        self.active_provider = name
        return name

    def available_providers(self):
        result = []
        for name, settings in self.config["providers"].items():
            key_name = settings.get("api_key_env")
            available = settings.get("enabled", True) and (
                not key_name or bool(os.getenv(key_name))
            )
            result.append({
                "name": name,
                "available": available,
                "model": settings.get("model"),
                "active": name == self.active_provider
            })
        return result

    def _provider_order(self):
        order = [self.active_provider]
        order.extend(self.config.get("fallback", []))
        unique = []
        for name in order:
            if name in self.config["providers"] and name not in unique:
                unique.append(name)
        return unique

    def _api_key(self, name, settings):
        key_name = settings.get("api_key_env")
        key = os.getenv(key_name) if key_name else None
        if not key:
            raise ProviderError(
                f"Brak klucza API dla {name}. Ustaw zmienną {key_name}."
            )
        return key

    def _generate_gemini(self, settings, system_instruction, messages,
                         json_schema=None, temperature=None):
        try:
            from google import genai
            from google.genai import types
        except ImportError as error:
            raise ProviderError(
                "Dla Gemini zainstaluj pakiet google-genai."
            ) from error

        api_key = self._api_key("gemini", settings)
        if self._gemini_client is None:
            self._gemini_client = genai.Client(api_key=api_key)

        contents = []
        for item in messages:
            role = "Użytkownik" if item["role"] == "user" else "Asystent"
            contents.append(f"{role}: {item['content']}")
        prompt = "\n\n".join(contents) or "Odpowiedz na wiadomość użytkownika."

        kwargs = {"system_instruction": system_instruction}
        if json_schema is not None:
            kwargs["response_mime_type"] = "application/json"
            kwargs["response_json_schema"] = json_schema
        if temperature is not None:
            kwargs["temperature"] = temperature

        response = self._gemini_client.models.generate_content(
            model=settings["model"],
            contents=prompt,
            config=types.GenerateContentConfig(**kwargs)
        )
        if not response.text:
            raise ProviderError("Gemini zwróciło pustą odpowiedź.")
        return response.text

    def _generate_compatible(self, name, settings, system_instruction, messages,
                             json_schema=None, temperature=None):
        api_key = self._api_key(name, settings)
        base_url = settings.get("base_url", "").rstrip("/")
        if not base_url:
            raise ProviderError(f"Brak base_url dla dostawcy {name}.")

        request_messages = [{"role": "system", "content": system_instruction}]
        request_messages.extend(messages)
        payload = {
            "model": settings["model"],
            "messages": request_messages
        }
        if temperature is not None:
            payload["temperature"] = temperature
        if json_schema is not None:
            payload["response_format"] = {"type": "json_object"}
            payload["messages"][0]["content"] += (
                "\n\nZwróć wyłącznie poprawny JSON zgodny ze schematem:\n"
                + json.dumps(json_schema, ensure_ascii=False)
            )

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        if name == "openrouter":
            headers["HTTP-Referer"] = "https://github.com/Jadwigowka/Robot_humanoidalny"
            headers["X-Title"] = "Robot humanoidalny LEGO SPIKE Prime"

        request = urllib.request.Request(
            f"{base_url}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST"
        )
        timeout = float(self.config.get("request_timeout", 45))
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")[:1000]
            raise ProviderError(
                f"{name} zwrócił HTTP {error.code}: {detail}"
            ) from error
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            raise ProviderError(f"Połączenie z {name} nie powiodło się: {error}") from error

        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as error:
            raise ProviderError(f"{name} zwrócił nieoczekiwany format odpowiedzi.") from error

    def _generate_with(self, name, messages, system_instruction,
                       json_schema=None, temperature=None):
        settings = self.config["providers"][name]
        if not settings.get("enabled", True):
            raise ProviderError(f"Dostawca {name} jest wyłączony.")
        if name == "gemini":
            return self._generate_gemini(
                settings, system_instruction, messages, json_schema, temperature
            )
        return self._generate_compatible(
            name, settings, system_instruction, messages, json_schema, temperature
        )

    def generate(self, system_instruction, messages, json_schema=None,
                 temperature=None):
        """Generuje odpowiedź; po błędzie próbuje kolejnych dostawców."""
        errors = []
        for name in self._provider_order():
            try:
                result = self._generate_with(
                    name, messages, system_instruction, json_schema, temperature
                )
                self.last_provider = name
                self.last_error = None
                return result
            except Exception as error:
                errors.append(f"{name}: {error}")
                self.last_error = str(error)

        details = "\n".join(errors) if errors else "Brak skonfigurowanych dostawców."
        raise ProviderError("Żaden dostawca AI nie odpowiedział.\n" + details)

    def generate_text(self, system_instruction, prompt, history=None):
        messages = list(history or [])
        messages.append({"role": "user", "content": str(prompt)})
        return self.generate(system_instruction, messages)

    def generate_json(self, system_instruction, prompt, schema, history=None):
        messages = list(history or [])
        messages.append({"role": "user", "content": str(prompt)})
        raw = self.generate(
            system_instruction, messages, json_schema=schema, temperature=0.1
        )
        try:
            return json.loads(raw)
        except (TypeError, json.JSONDecodeError) as error:
            raise ProviderError(
                f"{self.last_provider or 'Model'} zwrócił niepoprawny JSON: {raw!r}"
            ) from error

    def close(self):
        if self._gemini_client is not None:
            self._gemini_client.close()
            self._gemini_client = None
