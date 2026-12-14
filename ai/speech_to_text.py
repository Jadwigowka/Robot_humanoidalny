"""Rozpoznawanie mowy z mikrofonu z zachowaniem próbki audio."""

import speech_recognition as sr


class SpeechToText:
    """Odbiera wypowiedź, rozpoznaje tekst i udostępnia oryginalne audio."""

    def __init__(self, microphone_index=None, language="pl-PL"):
        self.recognizer = sr.Recognizer()
        self.microphone_index = microphone_index
        self.language = language
        print("[MIC] Inicjalizacja mikrofonu...")

        try:
            with sr.Microphone(device_index=self.microphone_index) as microphone:
                print("[MIC] Kalibracja szumu otoczenia...")
                self.recognizer.adjust_for_ambient_noise(microphone, duration=1)
            print("[MIC] Mikrofon gotowy.")
        except OSError as error:
            raise RuntimeError(f"Nie można otworzyć mikrofonu: {error}") from error

    def listen_with_audio(self):
        """Zwraca (tekst, WAV bytes); audio służy do analizy tonu głosu."""
        try:
            with sr.Microphone(device_index=self.microphone_index) as microphone:
                print("[MIC] Słucham...")
                audio = self.recognizer.listen(
                    microphone, timeout=5, phrase_time_limit=12
                )

            print("[MIC] Rozpoznawanie mowy...")
            text = self.recognizer.recognize_google(audio, language=self.language)
            wav_data = audio.get_wav_data()
            print(f"[MIC] Rozpoznano: {text}")
            return text, wav_data

        except sr.WaitTimeoutError:
            print("[MIC] Nie wykryto wypowiedzi.")
            return None, None
        except sr.UnknownValueError:
            print("[MIC] Nie udało się rozpoznać mowy.")
            return None, None
        except sr.RequestError as error:
            raise RuntimeError(f"Błąd usługi rozpoznawania mowy: {error}") from error
        except OSError as error:
            raise RuntimeError(f"Błąd dostępu do mikrofonu: {error}") from error

    def set_language(self, language):
        self.language = str(language).strip()
        return self.language

    def listen(self):
        """Wstecznie zgodna metoda zwracająca sam tekst."""
        text, _ = self.listen_with_audio()
        return text
