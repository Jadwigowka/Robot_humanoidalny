"""Synteza mowy na komputerze za pomocą pyttsx3."""

import threading
import pyttsx3


class TTS:
    engine = None
    lock = threading.Lock()

    @staticmethod
    def initialize():
        if TTS.engine is None:
            TTS.engine = pyttsx3.init()

    @staticmethod
    def say(text, volume=1.0, speech_rate=150, launguage == "en"):
        if not text:
            return
        with TTS.lock:
            if launguage == "pl":
                TTS.initialize()
                TTS.engine.setProperty("volume", volume)
                TTS.engine.setProperty("rate", speech_rate)
                TTS.engine.say(str(text))
                TTS.engine.runAndWait()
            elif launguage == "en":
                TTS.initialize()
                TTS.engine.setProperty("volume", volume)
                TTS.engine.setProperty("rate", speech_rate)
                TTS.engine.say(str(text))
                TTS.engine.runAndWait()

    @staticmethod
    def stop():
        if TTS.engine is not None:
            with TTS.lock:
                TTS.engine.stop()
