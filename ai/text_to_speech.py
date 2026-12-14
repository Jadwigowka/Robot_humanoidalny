"""Wielosilnikowa synteza mowy z doborem języka i fallbackiem."""
import asyncio
import importlib.util
import json
import os
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "ai_config.json"
LANGUAGE_ALIASES = {
    "pl": "pl", "pl-pl": "pl", "polish": "pl", "polski": "pl",
    "en": "en", "en-us": "en", "en-gb": "en", "english": "en", "angielski": "en",
    "de": "de", "de-de": "de", "german": "de", "niemiecki": "de",
    "fr": "fr", "fr-fr": "fr", "french": "fr", "francuski": "fr",
    "es": "es", "es-es": "es", "spanish": "es", "hiszpański": "es",
    "it": "it", "it-it": "it", "italian": "it", "włoski": "it",
    "pt": "pt", "pt-br": "pt", "portuguese": "pt", "portugalski": "pt",
    "ru": "ru", "ru-ru": "ru", "russian": "ru", "rosyjski": "ru",
    "uk": "uk", "uk-ua": "uk", "ukrainian": "uk", "ukraiński": "uk",
    "ja": "ja", "ja-jp": "ja", "japanese": "ja", "japoński": "ja",
    "zh": "zh-cn", "zh-cn": "zh-cn", "chinese": "zh-cn", "chiński": "zh-cn",
    "eo": "eo", "esperanto": "eo",
}
EDGE_VOICES = {
    "pl": "pl-PL-ZofiaNeural", "en": "en-US-AriaNeural",
    "de": "de-DE-KatjaNeural", "fr": "fr-FR-DeniseNeural",
    "es": "es-ES-ElviraNeural", "it": "it-IT-ElsaNeural",
    "pt": "pt-BR-FranciscaNeural", "ru": "ru-RU-SvetlanaNeural",
    "uk": "uk-UA-PolinaNeural", "ja": "ja-JP-NanamiNeural",
    "zh-cn": "zh-CN-XiaoxiaoNeural",
}
DEFAULT_CONFIG = {
    "provider": "auto", "language": "auto",
    "fallback": ["edge-tts", "gtts", "pyttsx3"],
    "rate": 150, "volume": 1.0,
}

class TTSError(RuntimeError):
    pass

class TTS:
    _lock = threading.RLock()
    _engine = None
    _config = None

    @classmethod
    def _load_config(cls):
        if cls._config is None:
            config = dict(DEFAULT_CONFIG)
            try:
                root = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
                config.update(root.get("tts", {}))
            except (OSError, json.JSONDecodeError, AttributeError):
                pass
            cls._config = config
        return cls._config

    @classmethod
    def configure(cls, provider=None, language=None, fallback=None, speech_rate=None, volume=None):
        config = cls._load_config()
        if provider is not None:
            provider = str(provider).strip().lower()
            if provider not in {"auto", "edge-tts", "gtts", "espeak-ng", "pyttsx3"}:
                raise ValueError("Dostępne silniki TTS: auto, edge-tts, gtts, espeak-ng, pyttsx3.")
            config["provider"] = provider
        if language is not None:
            language = str(language).strip().lower()
            if language != "auto" and language not in LANGUAGE_ALIASES:
                raise ValueError("Nieobsługiwany język TTS.")
            config["language"] = language
        if fallback is not None:
            allowed = {"edge-tts", "gtts", "pyttsx3"}
            config["fallback"] = list(dict.fromkeys(
                str(item).strip().lower() for item in fallback
                if str(item).strip().lower() in allowed
            ))
        if speech_rate is not None:
            config["rate"] = max(80, min(300, int(speech_rate)))
        if volume is not None:
            config["volume"] = max(0.0, min(1.0, float(volume)))
        try:
            root = json.loads(CONFIG_PATH.read_text(encoding="utf-8")) if CONFIG_PATH.exists() else {}
            root["tts"] = config
            CONFIG_PATH.write_text(json.dumps(root, ensure_ascii=False, indent=4), encoding="utf-8")
        except (OSError, json.JSONDecodeError) as error:
            raise TTSError(f"Nie można zapisać konfiguracji TTS: {error}") from error
        return dict(config)

    @staticmethod
    def detect_language(text, fallback="pl"):
        if len(str(text or "").strip()) < 3:
            return fallback
        try:
            from langdetect import DetectorFactory, detect
            DetectorFactory.seed = 0
            language = detect(str(text))
            return LANGUAGE_ALIASES.get(language, language)
        except Exception:
            return fallback

    @classmethod
    def _language(cls, text, requested):
        selected = requested or cls._load_config().get("language", "auto")
        if selected == "auto":
            selected = cls.detect_language(text)
        language = LANGUAGE_ALIASES.get(str(selected).lower(), str(selected).lower())
        return language if language in EDGE_VOICES or language == "eo" else "en"

    @staticmethod
    def _play_file(path):
        try:
            from playsound import playsound
        except ImportError as error:
            raise TTSError("Brak playsound. Zainstaluj zależności z requirements.txt.") from error
        playsound(path, block=True)

    @classmethod
    def _speak_edge(cls, text, language, rate, volume):
        try:
            import edge_tts
        except ImportError as error:
            raise TTSError("Brak pakietu edge-tts.") from error
        voice = EDGE_VOICES.get(language)
        if not voice:
            raise TTSError(f"Brak skonfigurowanego głosu Edge TTS dla {language}.")
        rate_pct = int((rate / 150 - 1) * 100)
        volume_pct = int((volume - 1) * 100)
        async def synthesize(path):
            await edge_tts.Communicate(
                text, voice, rate=f"{rate_pct:+d}%", volume=f"{volume_pct:+d}%"
            ).save(path)
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as audio:
            path = audio.name
        try:
            asyncio.run(synthesize(path))
            cls._play_file(path)
        finally:
            try: os.unlink(path)
            except OSError: pass

    @classmethod
    def _speak_gtts(cls, text, language, rate, volume):
        try:
            from gtts import gTTS
            from gtts.lang import tts_langs
        except ImportError as error:
            raise TTSError("Brak pakietu gTTS.") from error
        if language not in tts_langs():
            raise TTSError(f"Zainstalowana wersja gTTS nie obsługuje języka {language}.")
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as audio:
            path = audio.name
        try:
            gTTS(text=text, lang=language, slow=rate < 130).save(path)
            cls._play_file(path)
        finally:
            try: os.unlink(path)
            except OSError: pass

    @staticmethod
    def _speak_espeak_ng(text, language, rate, volume):
        executable = shutil.which("espeak-ng")
        if executable is None:
            raise TTSError("Brak programu espeak-ng. Zainstaluj go przez: sudo apt install espeak-ng")
        if language != "eo":
            raise TTSError("Silnik espeak-ng jest tu skonfigurowany jako zapasowy głos Esperanto.")
        subprocess.run(
            [executable, "-v", "eo", "-s", str(rate), "-a", str(round(volume * 200)), str(text)],
            check=True,
        )

    @classmethod
    def _speak_pyttsx3(cls, text, language, rate, volume):
        try:
            import pyttsx3
        except ImportError as error:
            raise TTSError("Brak pakietu pyttsx3.") from error
        if cls._engine is None:
            cls._engine = pyttsx3.init()
        engine = cls._engine
        engine.setProperty("rate", rate)
        engine.setProperty("volume", volume)
        markers = {
            "pl": ("pl", "polish"), "en": ("en", "english"),
            "de": ("de", "german"), "fr": ("fr", "french"),
            "es": ("es", "spanish"), "it": ("it", "italian"),
            "pt": ("pt", "portuguese"), "ru": ("ru", "russian"),
            "uk": ("uk", "ukrainian"),
        }.get(language, (language,))
        for voice in engine.getProperty("voices"):
            metadata = " ".join(
                [str(getattr(voice, "id", "")), str(getattr(voice, "name", ""))]
                + [str(item) for item in getattr(voice, "languages", [])]
            ).lower()
            if any(marker in metadata for marker in markers):
                engine.setProperty("voice", voice.id)
                break
        engine.say(str(text))
        engine.runAndWait()

    @classmethod
    def say(cls, text, language=None, volume=None, speech_rate=None, provider=None):
        if not text or not str(text).strip():
            return {"spoken": False, "provider": None, "language": None}
        with cls._lock:
            config = cls._load_config()
            lang = cls._language(text, language)
            selected = (provider or config.get("provider", "auto")).lower()
            order = ["edge-tts", "gtts", "espeak-ng", "pyttsx3"] if selected == "auto" else [selected]
            order.extend(config.get("fallback", []))
            order = list(dict.fromkeys(order))
            rate = int(speech_rate if speech_rate is not None else config.get("rate", 150))
            level = float(volume if volume is not None else config.get("volume", 1.0))
            errors = []
            for name in order:
                try:
                    if name == "edge-tts": cls._speak_edge(str(text), lang, rate, level)
                    elif name == "gtts": cls._speak_gtts(str(text), lang, rate, level)
                    elif name == "espeak-ng": cls._speak_espeak_ng(str(text), lang, rate, level)
                    elif name == "pyttsx3": cls._speak_pyttsx3(str(text), lang, rate, level)
                    else: continue
                    return {"spoken": True, "provider": name, "language": lang}
                except Exception as error:
                    errors.append(f"{name}: {error}")
            raise TTSError("Żaden silnik TTS nie zadziałał. " + " | ".join(errors))

    @classmethod
    def status(cls):
        config = cls._load_config()
        modules = {"edge-tts": "edge_tts", "gtts": "gtts", "pyttsx3": "pyttsx3"}
        return {
            "provider": config.get("provider", "auto"),
            "language": config.get("language", "auto"),
            "fallback": list(config.get("fallback", [])),
            "available": {
                **{
                    name: importlib.util.find_spec(module) is not None
                    for name, module in modules.items()
                },
                "espeak-ng": shutil.which("espeak-ng") is not None,
            },
        }

    @classmethod
    def stop(cls):
        with cls._lock:
            if cls._engine is not None:
                cls._engine.stop()
