import pyttsx3
class TTS:

    engine = pyttsx3.init()

    def say(text, volume, speech_rate):
        engine.setProperty('volume',volume)        # setting up volume level  between 0 and 1
        engine.setProperty('rate', speech_rate)  # Speed of speech
        engine.say(text)
        engine.runAndWait()