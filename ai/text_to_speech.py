import pyttsx3

engine = pyttsx3.init()
engine.setProperty('rate', 150)  # Speed of speech
engine.say("Hello! This is running completely offline.")
engine.runAndWait()
