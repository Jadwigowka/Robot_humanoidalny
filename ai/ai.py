import os
from google import genai
from google.genai import types
from text_to_speech import TTS

def rusz_robota(kierunek: str, dystans_cm: int):
    """Porusza robotem w kierunku ('przod', 'tyl', 'lewo', 'prawo') o dystans w cm."""
    pass

def zatrzymaj_robota():
    """Zatrzymuje robota."""
    pass

client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

czat = client.chats.create(
    model="gemini-robotics-er-2-preview",  # <-- dedykowany model do robotyki
    config=types.GenerateContentConfig(
        system_instruction="Sterujesz robotem. Wywołuj funkcje i odpowiadaj krótko po polsku.",
        tools=[rusz_robota, zatrzymaj_robota],
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
    )
)

def obsluz_komende(tekst: str):
    odpowiedz = czat.send_message(tekst)

    if odpowiedz.function_calls:
        for call in odpowiedz.function_calls:
            wynik = {"status": "nieznana funkcja"}   # gdy model zawoła coś, czego nie obsługujemy

            if call.name == "rusz_robota":
                kierunek = call.args["kierunek"]
                dystans = call.args["dystans_cm"]
                # TUTAJ KOD RUCHU ROBOTA
                wynik = {"status": "wykonano"}

            elif call.name == "zatrzymaj_robota":
                # TUTAJ KOD ZATRZYMANIA ROBOTA
                wynik = {"status": "zatrzymano"}

            odpowiedz_koncowa = czat.send_message(
                types.Part.from_function_response(
                    name=call.name,
                    response=wynik
                )
            )
            TTS.say(odpowiedz_koncowa.text)

    elif odpowiedz.text:
        TTS.say(odpowiedz.text)