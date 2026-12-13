
import os
import asyncio

from google import genai
from bridge_pc import RobotBridge


# -------------------- KONFIGURACJA --------------------

FLASH_MODEL = "gemini-3.8-flash"
ROBOTICS_MODEL = "gemini-robotics-er-2-preview"

client = genai.Client(
    api_key=os.environ["GEMINI_API_KEY"]
)

robot = RobotBridge()


# -------------------- SCHEMATY --------------------

FLASH_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "intent": {
            "type": "STRING",
            "enum": [
                "NO_ACTION",
                "STOP_ROBOT",
                "ROBOT_ACTION"
            ]
        },
        "description": {
            "type": "STRING"
        }
    },
    "required": ["intent", "description"]
}


ROBOTICS_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "action": {
            "type": "STRING",
            "enum": [
                "NONE",
                "STOP",
                "UNSUPPORTED"
            ]
        },
        "target": {
            "type": "INTEGER"
        },
        "arg1": {
            "type": "INTEGER"
        },
        "arg2": {
            "type": "INTEGER"
        },
        "reason": {
            "type": "STRING"
        }
    },
    "required": [
        "action",
        "target",
        "arg1",
        "arg2",
        "reason"
    ]
}


# -------------------- GEMINI FLASH --------------------

def analyze_with_flash(instruction):

    response = client.models.generate_content(
        model=FLASH_MODEL,
        contents=instruction,
        config={
            "system_instruction": """
            Jesteś modułem analizy poleceń robota.

            Nie prowadzisz rozmowy.
            Rozpoznajesz intencję polecenia.

            STOP_ROBOT oznacza jednoznaczne żądanie zatrzymania robota.
            ROBOT_ACTION oznacza żądanie innego działania robota.
            NO_ACTION oznacza brak żądania sterowania robotem.

            Nie uznawaj pytań o robota za polecenia ruchu.
            """,
            "response_mime_type": "application/json",
            "response_json_schema": FLASH_SCHEMA
        }
    )

    if not response.text:
        raise RuntimeError("Flash zwrócił pustą odpowiedź.")

    return response.parsed or __import__("json").loads(response.text)


# -------------------- ROBOTICS ER --------------------

def analyze_with_robotics(instruction, flash_result):

    response = client.models.generate_content(
        model=ROBOTICS_MODEL,
        contents=[
            "Polecenie źródłowe: " + instruction,
            "Analiza Gemini Flash: " + str(flash_result)
        ],
        config={
            "system_instruction": """
            Jesteś modułem analizy działań robota humanoidalnego.

            Dostępna implementacja:
            - STOP: zatrzymanie wszystkich modułów.

            Gesty, chodzenie, obracanie tułowia i mimika
            nie są obecnie dostępne przez protokół PC.

            Nie wymyślaj komend.
            Jeżeli nie ma obsługiwanej czynności, zwróć NONE
            albo UNSUPPORTED.

            Polecenie STOP musi oznaczać rzeczywiste żądanie
            zatrzymania robota.
            """,
            "response_mime_type": "application/json",
            "response_json_schema": ROBOTICS_SCHEMA
        }
    )

    if not response.text:
        raise RuntimeError("Robotics-ER zwrócił pustą odpowiedź.")

    return response.parsed or __import__("json").loads(response.text)


# -------------------- WALIDACJA --------------------

def validate_action(flash, robotics):

    if flash["intent"] == "NO_ACTION":
        return False

    if flash["intent"] != "STOP_ROBOT":
        return False

    if robotics["action"] != "STOP":
        return False

    if robotics["target"] != 6:
        return False

    return True


# -------------------- BRIDGE MODELI --------------------

async def process_instruction(instruction):

    flash_result = await asyncio.to_thread(
        analyze_with_flash,
        instruction
    )

    robotics_result = await asyncio.to_thread(
        analyze_with_robotics,
        instruction,
        flash_result
    )

    if not validate_action(flash_result, robotics_result):
        return {
            "executed": False,
            "flash": flash_result,
            "robotics": robotics_result
        }

    result = await robot.send_command(
        target=6,
        command=0,
        arg1=0,
        arg2=0
    )

    return {
        "executed": True,
        "robot": result,
        "flash": flash_result,
        "robotics": robotics_result
    }


# -------------------- POŁĄCZENIE Z ROBOTEM --------------------

async def initialize():
    await robot.connect()
    await robot.wait_ready()

    print("Gemini Robot Bridge: READY")


async def shutdown():
    await robot.disconnect()
