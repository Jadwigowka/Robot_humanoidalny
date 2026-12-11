import pyttsx3


class TTS:

    engine = pyttsx3.init()

    @staticmethod
    def say(text, volume=1.0, speech_rate=150):
        TTS.engine.setProperty('volume', volume)        # setting up volume level  between 0 and 1
        TTS.engine.setProperty('rate', speech_rate)     # Speed of speech
        TTS.engine.say(text)
        TTS.engine.runAndWait()