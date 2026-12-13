
"""Rozpoznawanie mowy z mikrofonu."""

import speech_recognition as sr


class SpeechToText:
    """Odbiera mowę z mikrofonu i zamienia ją na tekst."""

    def __init__(self, microphone_index=None):
        self.recognizer = sr.Recognizer()
        self.microphone_index = microphone_index

        print("[MIC] Inicjalizacja mikrofonu...")

        try:
            with sr.Microphone(
                device_index=self.microphone_index
            ) as microphone:

                print("[MIC] Kalibracja szumu otoczenia...")
                self.recognizer.adjust_for_ambient_noise(
                    microphone,
                    duration=1
                )

            print("[MIC] Mikrofon gotowy.")

        except OSError as error:
            raise RuntimeError(
                f"Nie można otworzyć mikrofonu: {error}"
            ) from error

    def listen(self):
        """Nasłuchuje jednej wypowiedzi i zwraca rozpoznany tekst."""

        try:
            with sr.Microphone(
                device_index=self.microphone_index
            ) as microphone:

                print("[MIC] Słucham...")

                audio = self.recognizer.listen(
                    microphone,
                    timeout=5,
                    phrase_time_limit=12
                )

            print("[MIC] Rozpoznawanie mowy...")

            text = self.recognizer.recognize_google(
                audio,
                language="pl-PL"
            )

            print(f"[MIC] Rozpoznano: {text}")

            return text

        except sr.WaitTimeoutError:
            print("[MIC] Nie wykryto wypowiedzi.")
            return None

        except sr.UnknownValueError:
            print("[MIC] Nie udało się rozpoznać mowy.")
            return None

        except sr.RequestError as error:
            raise RuntimeError(
                f"Błąd usługi rozpoznawania mowy: {error}"
            ) from error

        except OSError as error:
            raise RuntimeError(
                f"Błąd dostępu do mikrofonu: {error}"
            ) from error
