"""Rozpoznawanie mowy: Whisper/Vosk offline lub Google online."""
import io
import os
import wave
import importlib.util
import json
import speech_recognition as sr

class SpeechToText:
    def __init__(self,microphone_index=None,language="pl-PL",provider="auto"):
        self.recognizer=sr.Recognizer()
        self.microphone_index=microphone_index
        self.language=language
        self.provider=provider
        self._whisper=None
        self._vosk=None
        print("[MIC] Inicjalizacja mikrofonu...")
        try:
            with sr.Microphone(device_index=self.microphone_index) as mic:
                self.recognizer.adjust_for_ambient_noise(mic,duration=1)
            print("[MIC] Mikrofon gotowy.")
        except OSError as error:
            raise RuntimeError(f"Nie można otworzyć mikrofonu: {error}") from error

    def _offline_transcribe(self,wav_data):
        if self.provider in ("auto","whisper","offline") and importlib.util.find_spec("faster_whisper"):
            try:
                from faster_whisper import WhisperModel
                if self._whisper is None:
                    model=os.getenv("ROBOT_WHISPER_MODEL","small")
                    self._whisper=WhisperModel(model,device="cpu",compute_type="int8",local_files_only=True)
                segments,info=self._whisper.transcribe(io.BytesIO(wav_data),language=None if self.language=="auto" else self.language.split("-")[0])
                return " ".join(segment.text.strip() for segment in segments).strip()
            except Exception:
                if self.provider=="whisper": raise
        model_paths = {}
        try:
            model_paths = json.loads(os.getenv("VOSK_MODELS", "{}"))
        except json.JSONDecodeError:
            pass
        if not isinstance(model_paths, dict):
            model_paths = {}
        language_code = str(self.language).lower().split("-")[0]
        model_path = model_paths.get(language_code) or os.getenv("VOSK_MODEL_PATH")
        if self.provider in ("auto","vosk","offline") and model_path and importlib.util.find_spec("vosk"):
            from vosk import Model,KaldiRecognizer
            if self._vosk is None: self._vosk=Model(model_path)
            with wave.open(io.BytesIO(wav_data),"rb") as audio:
                rec=KaldiRecognizer(self._vosk,audio.getframerate())
                while data:=audio.readframes(4000): rec.AcceptWaveform(data)
                import json
                return json.loads(rec.FinalResult()).get("text","")
        if self.provider in ("whisper","vosk","offline"):
            raise RuntimeError("Brak modelu offline. Zainstaluj faster-whisper i pobierz model albo ustaw VOSK_MODEL_PATH.")
        return None

    def listen_with_audio(self):
        try:
            with sr.Microphone(device_index=self.microphone_index) as mic:
                print("[MIC] Słucham...")
                audio=self.recognizer.listen(mic,timeout=5,phrase_time_limit=12)
            wav_data=audio.get_wav_data()
            text=None
            if self.provider!="google":
                try: text=self._offline_transcribe(wav_data)
                except RuntimeError:
                    if self.provider!="auto": raise
            if not text:
                if self.language.lower() == "auto":
                    raise RuntimeError("Automatyczne wykrywanie wymaga lokalnego Whisper. Dla Google ustaw jawny język, np. /mic-language pl-PL.")
                text=self.recognizer.recognize_google(audio,language=self.language)
            print(f"[MIC] Rozpoznano: {text}")
            return text,wav_data
        except sr.WaitTimeoutError:
            print("[MIC] Nie wykryto wypowiedzi."); return None,None
        except sr.UnknownValueError:
            print("[MIC] Nie udało się rozpoznać mowy."); return None,None
        except sr.RequestError as error:
            raise RuntimeError(f"Google Speech Recognition wymaga internetu: {error}") from error
        except OSError as error:
            raise RuntimeError(f"Błąd dostępu do mikrofonu: {error}") from error

    def set_language(self,language):
        self.language=str(language).strip(); return self.language
    def listen(self):
        text,_=self.listen_with_audio(); return text
