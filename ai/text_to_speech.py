"""Wielosilnikowe TTS: lokalne silniki mają pierwszeństwo przed usługami online."""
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
    # Główne języki i nazwy w języku polskim / angielskim.
    "polski":"pl", "polish":"pl", "pl-pl":"pl", "angielski":"en", "english":"en", "en-us":"en", "en-gb":"en",
    "niemiecki":"de", "german":"de", "francuski":"fr", "french":"fr", "hiszpański":"es", "spanish":"es",
    "włoski":"it", "italian":"it", "portugalski":"pt", "portuguese":"pt", "rosyjski":"ru", "russian":"ru",
    "ukraiński":"uk", "ukrainian":"uk", "japoński":"ja", "japanese":"ja", "chiński":"zh", "chinese":"zh",
    "białoruski":"be", "belarusian":"be", "czeski":"cs", "czech":"cs", "słowacki":"sk", "slovak":"sk",
    "słoweński":"sl", "slovenian":"sl", "chorwacki":"hr", "croatian":"hr", "serbski":"sr", "serbian":"sr",
    "čeština":"cs", "czech":"cs", "slovenčina":"sk", "slovak":"sk", "afrikaans":"af", "albański":"sq", "albanian":"sq",
    "arabski":"ar", "arabic":"ar", "ormiański":"hy", "armenian":"hy", "azeri":"az", "azerbaijani":"az",
    "duński":"da", "danish":"da", "niderlandzki":"nl", "dutch":"nl", "fiński":"fi", "finnish":"fi",
    "grecki":"el", "greek":"el", "węgierski":"hu", "hungarian":"hu", "islandzki":"is", "icelandic":"is",
    "indonezyjski":"id", "indonesian":"id", "koreański":"ko", "korean":"ko", "łacina":"la", "latin":"la",
    "łotewski":"lv", "latvian":"lv", "litewski":"lt", "lithuanian":"lt", "maoryski":"mi", "maori":"mi",
    "norweski":"nb", "norwegian":"nb", "rumuński":"ro", "romanian":"ro", "szwedzki":"sv", "swedish":"sv",
    "turecki":"tr", "turkish":"tr", "wietnamski":"vi", "vietnamese":"vi", "walijski":"cy", "welsh":"cy",
    "hebrajski":"he", "hebrew":"he", "hindi":"hi", "perski":"fa", "persian":"fa", "tajski":"th", "thai":"th",
    "suahili":"sw", "swahili":"sw", "estoński":"et", "estonian":"et", "chorwacki":"hr", "croatian":"hr",
    "xextan":"xex", "chiński uproszczony":"zh", "chiński tradycyjny":"zh", "mandarin":"zh", "cantonese":"yue", "zh-cn":"zh", "zh-tw":"zh",
    "bośniacki":"bs", "bosnian":"bs", "bułgarski":"bg", "bulgarian":"bg", "macedoński":"mk", "macedonian":"mk",
    "esperanto":"eo", "interlingua":"ia", "ido":"io", "lojban":"jbo", "klingon":"piqd", "tlhingan hol":"piqd", "lingua franca nova":"lfn",
    "lang belta":"qdb", "belter":"qdb", "quenya":"qya", "sindarin":"sjn", "pyash":"py",
    "lingua franca nova":"lfn", "interslavic":"isv", "międzysłowiański":"isv", "miedzyslowianski":"isv",
    "huttese":"x-huttese", "toki pona":"x-tok",
    # Kody zgodne z katalogiem eSpeak NG; rzeczywista dostępność zależy od instalacji.
    **{code: code for code in (
        "ab af sq am ar an hy hyw as az ba cv eu be bn bpy bs bg my ca chr yue hak haw cmn crh "
        "hr cs da nl en en-us en-029 en-gb-scotland eo et fa fa-latn fo fi fr fr-be fr-ch ga gd ka "
        "de grc el kl gn gu ht he hi hu is id ia io it ja kn kok ko ku kaa kk ky la lb ltg lv lfn "
        "lij lt jbo mi mk ms ml mt mr mto nci mn ne nb nog or om pap py ps pl pt pt-br qdb qu quc "
        "qya pa piqd ro rup ru ru-lv uk sjn sr tn sd shn si sk sl smj es es-419 sw sv ta ti th tk "
        "tt te tr ug ur uz vi vi-vn-x-central vi-vn-x-south cy xex"
    ).split()},
}
ESPEAK_LANGUAGE_CODES = {
    "zh": "cmn", "zh-cn": "cmn", "zh-tw": "cmn", "en-us": "en-us",
    "pt-br": "pt-br", "fr-ca": "fr", "es-mx": "es-419",
}
EDGE_VOICES = {
    "pl":"pl-PL-ZofiaNeural", "en":"en-US-AriaNeural", "de":"de-DE-KatjaNeural",
    "fr":"fr-FR-DeniseNeural", "es":"es-ES-ElviraNeural", "it":"it-IT-ElsaNeural",
    "pt":"pt-BR-FranciscaNeural", "ru":"ru-RU-SvetlanaNeural", "uk":"uk-UA-PolinaNeural",
    "ja":"ja-JP-NanamiNeural", "zh":"zh-CN-XiaoxiaoNeural",
}
# eSpeak NG contains natural and constructed languages. Availability depends on installed data.
ESPEAK_APPROX = {"isv":"pl"}  # No native Interslavic voice: Polish is only a pronunciation approximation.
TEXT_ONLY_LANGUAGES = {"x-huttese", "x-tok"}
DEFAULT_CONFIG = {
    "provider":"auto", "language":"auto",
    "fallback":["piper","espeak-ng","pyttsx3","edge-tts","gtts"],
    "piper_models":{}, "rate":150, "volume":1.0,
}

class TTSError(RuntimeError):
    pass

class TTS:
    _lock = threading.RLock()
    _engine = None
    _config = None
    _state_lock = threading.RLock()
    _playback_process = None
    _speaking = threading.Event()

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
            if provider not in {"auto","piper","espeak-ng","pyttsx3","edge-tts","gtts"}:
                raise ValueError("Silniki: auto, piper, espeak-ng, pyttsx3, edge-tts, gtts.")
            config["provider"] = provider
        if language is not None:
            language = str(language).strip().lower()
            if language != "auto" and language not in LANGUAGE_ALIASES and not language.replace("-","").isalnum():
                raise ValueError("Nieprawidłowy kod języka.")
            config["language"] = language
        if fallback is not None:
            allowed = {"piper","espeak-ng","pyttsx3","edge-tts","gtts"}
            config["fallback"] = list(dict.fromkeys(x for x in fallback if x in allowed))
        if speech_rate is not None: config["rate"] = max(80,min(300,int(speech_rate)))
        if volume is not None: config["volume"] = max(0.0,min(1.0,float(volume)))
        try:
            root = json.loads(CONFIG_PATH.read_text(encoding="utf-8")) if CONFIG_PATH.exists() else {}
            root["tts"] = config
            CONFIG_PATH.write_text(json.dumps(root,ensure_ascii=False,indent=4),encoding="utf-8")
        except (OSError,json.JSONDecodeError) as error:
            raise TTSError(f"Nie można zapisać konfiguracji TTS: {error}") from error
        return dict(config)

    @staticmethod
    def detect_language(text, fallback="pl"):
        """Wykrywa język tekstu; przy niskiej pewności zachowuje poprzedni."""
        if not str(text or "").strip():
            return fallback
        try:
            from langdetect import DetectorFactory, detect_langs
            DetectorFactory.seed = 0
            candidates = detect_langs(str(text))
            if not candidates or candidates[0].prob < 0.60:
                return fallback
            detected = candidates[0].lang
            return LANGUAGE_ALIASES.get(detected, detected)
        except Exception:
            return fallback

    @classmethod
    def _language(cls,text,requested):
        selected = requested or cls._load_config().get("language","auto")
        if selected == "auto": selected = cls.detect_language(text)
        return LANGUAGE_ALIASES.get(str(selected).lower(),str(selected).lower())

    @classmethod
    def _play(cls, path):
        """Odtwarza audio procesem, który można zakończyć przez TTS.stop()."""
        suffix = Path(path).suffix.lower()
        commands = []
        if shutil.which("ffplay"):
            commands.append([shutil.which("ffplay"), "-nodisp", "-autoexit", "-loglevel", "quiet", path])
        if suffix == ".wav":
            for executable in ("aplay", "paplay", "afplay"):
                if shutil.which(executable):
                    commands.append([shutil.which(executable), path])
        elif suffix == ".mp3":
            for executable in ("mpg123", "afplay"):
                if shutil.which(executable):
                    commands.append([shutil.which(executable), path])
        if not commands:
            from playsound import playsound
            playsound(path, block=True)
            return
        last_error = None
        for command in commands:
            process = None
            try:
                process = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                with cls._state_lock:
                    cls._playback_process = process
                code = process.wait()
                if code == 0:
                    return
                last_error = TTSError("Odtwarzacz audio zakończył pracę z kodem {}.".format(code))
            except OSError as error:
                last_error = error
            finally:
                with cls._state_lock:
                    if cls._playback_process is process:
                        cls._playback_process = None
        if last_error:
            raise TTSError("Nie udało się odtworzyć audio: {}".format(last_error))

    @classmethod
    def is_speaking(cls):
        return cls._speaking.is_set()

    @classmethod
    def stop(cls):
        """Przerywa odtwarzanie audio; nie czeka na blokadę całego TTS."""
        stopped = False
        with cls._state_lock:
            process = cls._playback_process
            engine = cls._engine
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=1)
            except subprocess.TimeoutExpired:
                process.kill()
            stopped = True
        if engine is not None:
            try:
                engine.stop()
                stopped = True
            except Exception:
                pass
        return {"stopped": stopped}

    @classmethod
    def _speak_espeak(cls,text,language,rate,volume):
        exe = shutil.which("espeak-ng")
        if not exe: raise TTSError("Brak espeak-ng (Ubuntu: sudo apt install espeak-ng).")
        voice = ESPEAK_APPROX.get(language,ESPEAK_LANGUAGE_CODES.get(language,language))
        listing = subprocess.run([exe,"--voices"],capture_output=True,text=True,check=True).stdout
        if not any(line.split() and line.split()[1].startswith(voice) for line in listing.splitlines()[1:]):
            raise TTSError(f"Brak głosu eSpeak NG dla {language}.")
        with tempfile.NamedTemporaryFile(suffix=".wav",delete=False) as audio: path=audio.name
        try:
            subprocess.run([exe,"-v",voice,"-s",str(rate),"-a",str(round(volume*200)),"-w",path,str(text)],check=True)
            cls._play(path)
        finally:
            try: os.unlink(path)
            except OSError: pass

    @classmethod
    def _speak_piper(cls,text,language,rate,volume):
        config=cls._load_config()
        model=config.get("piper_models",{}).get(language)
        exe=shutil.which("piper")
        if not exe or not model or not Path(model).is_file():
            raise TTSError(f"Brak lokalnego modelu Piper dla {language}; ustaw tts.piper_models.{language}.")
        with tempfile.NamedTemporaryFile(suffix=".wav",delete=False) as audio: path=audio.name
        try:
            subprocess.run([exe,"--model",model,"--output_file",path],input=str(text),text=True,check=True)
            cls._play(path)
        finally:
            try: os.unlink(path)
            except OSError: pass

    @classmethod
    def _speak_pyttsx3(cls,text,language,rate,volume):
        import pyttsx3
        if cls._engine is None: cls._engine=pyttsx3.init()
        engine=cls._engine
        engine.setProperty("rate",rate); engine.setProperty("volume",volume)
        matching_voice = None
        for voice in engine.getProperty("voices"):
            metadata = [str(voice.id), str(voice.name)]
            for item in getattr(voice, "languages", []):
                if isinstance(item, bytes):
                    item = item.decode("utf-8", errors="ignore")
                metadata.append("".join(char for char in str(item) if char.isprintable()))
            searchable = " ".join(metadata).lower()
            # Match language tags such as en, en-us or pl-pl, not accidental
            # substrings in voice names such as "Desktop" or "English".
            import re
            language_pattern = rf"(?<![a-z]){re.escape(language.lower())}(?:[-_][a-z0-9]+)?(?![a-z])"
            if re.search(language_pattern, searchable):
                matching_voice = voice
                break
        if matching_voice is None:
            raise TTSError(f"Brak lokalnego głosu pyttsx3 dla języka {language}.")
        engine.setProperty("voice", matching_voice.id)
        engine.say(str(text))
        engine.runAndWait()

    @classmethod
    def _speak_edge(cls,text,language,rate,volume):
        import edge_tts
        voice=EDGE_VOICES.get(language)
        if not voice: raise TTSError(f"Brak skonfigurowanego głosu Edge dla {language}.")
        async def make(path):
            await edge_tts.Communicate(text,voice).save(path)
        with tempfile.NamedTemporaryFile(suffix=".mp3",delete=False) as audio: path=audio.name
        try:
            asyncio.run(make(path)); cls._play(path)
        finally:
            try: os.unlink(path)
            except OSError: pass

    @classmethod
    def _speak_gtts(cls,text,language,rate,volume):
        from gtts import gTTS
        from gtts.lang import tts_langs
        code={"zh":"zh-cn"}.get(language,language)
        if code not in tts_langs(): raise TTSError(f"gTTS nie obsługuje {language}.")
        with tempfile.NamedTemporaryFile(suffix=".mp3",delete=False) as audio: path=audio.name
        try:
            gTTS(text=text,lang=code,slow=rate<130).save(path); cls._play(path)
        finally:
            try: os.unlink(path)
            except OSError: pass

    @classmethod
    def say(cls,text,language=None,volume=None,speech_rate=None,provider=None):
        if not str(text or "").strip():
            return {"spoken":False,"provider":None,"language":None}
        with cls._lock:
            cfg=cls._load_config(); lang=cls._language(text,language)
            selected=(provider or cfg.get("provider","auto")).lower()
            order=["piper","espeak-ng","pyttsx3","edge-tts","gtts"] if selected=="auto" else [selected]
            order += cfg.get("fallback",[])
            rate=int(speech_rate or cfg.get("rate",150)); level=float(cfg.get("volume",1.0) if volume is None else volume)
            errors=[]
            cls._speaking.set()
            try:
                for name in dict.fromkeys(order):
                    try:
                        if lang in TEXT_ONLY_LANGUAGES and name not in {"edge-tts","gtts"}: continue
                        if name=="piper": cls._speak_piper(str(text),lang,rate,level)
                        elif name=="espeak-ng": cls._speak_espeak(str(text),lang,rate,level)
                        elif name=="pyttsx3": cls._speak_pyttsx3(str(text),lang,rate,level)
                        elif name=="edge-tts": cls._speak_edge(str(text),lang,rate,level)
                        elif name=="gtts": cls._speak_gtts(str(text),lang,rate,level)
                        else: continue
                        return {"spoken":True,"provider":name,"language":lang,"approximation":lang in ESPEAK_APPROX and name=="espeak-ng"}
                    except Exception as error:
                        errors.append("{}: {}".format(name,error))
                raise TTSError("Żaden TTS nie zadziałał. "+" | ".join(errors))
            finally:
                cls._speaking.clear()

    @classmethod
    def languages(cls):
        """Zwraca języki dostępne lokalnie lub skonfigurowane w TTS."""
        found = set(cls._load_config().get("piper_models", {}))
        exe = shutil.which("espeak-ng")
        if exe:
            try:
                listing = subprocess.run([exe, "--voices"], capture_output=True, text=True, check=True).stdout
                for line in listing.splitlines()[1:]:
                    columns = line.split()
                    if len(columns) > 1:
                        found.add(columns[1].lower())
            except (OSError, subprocess.SubprocessError):
                pass
        return sorted(found)

    @classmethod
    def status(cls):
        cfg=cls._load_config()
        return {"provider":cfg["provider"],"language":cfg["language"],"fallback":cfg["fallback"],
            "available":{"piper":shutil.which("piper") is not None,"espeak-ng":shutil.which("espeak-ng") is not None,
            "pyttsx3":importlib.util.find_spec("pyttsx3") is not None,"edge-tts":importlib.util.find_spec("edge_tts") is not None,
            "gtts":importlib.util.find_spec("gtts") is not None},
            "piper_models":list(cfg.get("piper_models",{})), "local_languages":cls.languages()}
    @classmethod
    def stop(cls):
        with cls._lock:
            if cls._engine is not None: cls._engine.stop()
