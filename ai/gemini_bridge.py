
import os
import json
import asyncio

from google import genai
from bridge_pc import RobotBridge


API_KEY = os.environ["GEMINI_API_KEY"]

CHAT_MODEL = "gemini-2.5-flash"
ROBOTICS_MODEL = "gemini-robotics-er-1.5-preview"

client = genai.Client(api_key=API_KEY)

robot = RobotBridge()

conversation = []

CHAT_PROMPT = """
Jesteś sztuczną inteligencją sterującą robotem humanoidalnym LEGO SPIKE Prime.

Rozmawiasz naturalnie z użytkownikiem.
Masz własną osobowość, ale nie udajesz, że wykonałeś ruch,
jeśli nie otrzymałeś potwierdzenia.

Jeżeli użytkownik prosi o ruch robota, przekaż jego intencję
do modułu Robotics AI.
Nie wymyślaj wykonanych czynności.
"""

ROBOTICS_PROMPT = """
Jesteś modułem interpretacji poleceń dla robota humanoidalnego.

Otrzymujesz polecenie użytkownika i określasz, czy wymaga
ono działania robota.

Zwracaj wyłącznie JSON w formacie:

{
    "action": "none",
    "target": 6,
    "command": 0,
    "arg1": 0,
    "arg2": 0,
    "explanation": "opis"
}

Dostępne obecnie komendy:
0 = STOP

Komendy ruchu nie są jeszcze zaimplementowane.
Nie twórz nieistniejących komend.
Jeśli polecenie nie wymaga działania, użyj action = none.
Jeśli użytkownik prosi o niezaimplementowany ruch,
również użyj action = none i wyjaśnij ograniczenie.
"""


async def interpret_command(message):
    response = client.models.generate_content(
        model=ROBOTICS_MODEL,
        contents=[
            ROBOTICS_PROMPT,
            "Polecenie użytkownika: " + message
        ]
    )

    text = response.text.strip()
    text = text.replace("```json", "").replace("```", "").strip()

    return json.loads(text)


async def execute_robotics(message):
    try:
        result = await interpret_command(message)

        if result["action"] == "none":
            return result["explanation"]

        if result["action"] == "stop":
            await robot.send_command(
                target=6,
                command=0
            )
            return "Wysłano polecenie STOP."

        return "Nieznana komenda."

    except Exception as error:
        return "Błąd modułu robotycznego: " + str(error)


async def chat(message):
    conversation.append({
        "role": "user",
        "parts": [{"text": message}]
    })

    response = client.models.generate_content(
        model=CHAT_MODEL,
        contents=[
            CHAT_PROMPT,
            *conversation
        ]
    )

    answer = response.text

    conversation.append({
        "role": "model",
        "parts": [{"text": answer}]
    })

    robotics_result = await execute_robotics(message)

    print("\nRobotics AI:", robotics_result)

    return answer


async def main():
    await robot.connect()
    await robot.wait_until_ready()

    print("\nAI ROBOT GOTOWY")
    print("Wpisz 'exit', aby zakończyć.\n")

    try:
        while True:
            message = input("Ty: ").strip()

            if message.lower() == "exit":
                break

            if not message:
                continue

            answer = await chat(message)
            print("\nAI:", answer)

    finally:
        await robot.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
