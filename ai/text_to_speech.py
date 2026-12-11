import pyttsx3

engine = pyttsx3.init()
def say()
engine.setProperty('rate', 50)  # Speed of speech
engine.say("Hello! This is running completely offline.")
engine.runAndWait()
