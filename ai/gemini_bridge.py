
"""Bridge rozmowy Gemini i sterowania robotem LEGO SPIKE Prime.

Gemini Flash:
- prowadzi rozmowę,
- rozpoznaje polecenia użytkownika,
- odpowiada po polsku.

Gemini Robotics-ER 2:
- analizuje polecenia dotyczące robota,
- sprawdza, czy można je wykonać.

RobotBridge:
- wysyła zatwierdzone komendy przez BLE.

Aktualnie wykonywaną komendą jest wyłącznie STOP.
"""

from robot_simulator import RobotSimulator

robot = None
simulation_mode = False

import os
import json
import asyncio

from google import genai
from google.genai import types

from bridge_pc import RobotBridge


# ============================================================
# KONFIGURACJA
# ============================================================

FLASH_MODEL = "gemini-3.8-flash"
ROBOTICS_MODEL = "gemini-robotics-er-2-preview"

robot = RobotBridge()

client = None
flash_chat = None

chat_lock = None


# ============================================================
# INSTRUKCJE MODELI
# ============================================================

CHAT_INSTRUCTIONS = """
Jesteś AI robota humanoidalnego LEGO SPIKE Prime.

Rozmawiasz po polsku.
Odpowiadasz naturalnie, konkretnie i logicznie.
Pamiętasz kontekst bieżącej rozmowy.

Twoje zadania:
- odpowiadanie na pytania,
- prowadzenie zwykłej rozmowy,
- wyjaśnianie działania robota,
- przyjmowanie poleceń dotyczących robota.

AKTUALNE MOŻLIWOŚCI ROBOTA:

- STOP: zatrzymanie wszystkich modułów.
- Chodzenie: niezaimplementowane.
- Gesty: niezaimplementowane.
- Obracanie tułowia: niedostępne przez bridge PC.
- Sterowanie mimiką: niedostępne przez bridge PC.

ZASADY:

1. Nigdy nie twierdź, że robot wykonał ruch bez potwierdzenia.
2. Nie wymyślaj możliwości robota.
3. Nie traktuj pytań jako poleceń wykonania ruchu.
4. Jeśli użytkownik pyta o możliwość wykonania ruchu,
   wyjaśnij aktualne ograniczenia.
5. Nie generuj fikcyjnych danych z czujników.
6. Nie udawaj, że widzisz obraz z kamery.
7. Polecenia sterujące są dodatkowo sprawdzane przez osobny system.
"""


FLASH_ANALYSIS_INSTRUCTIONS = """
Jesteś modułem rozpoznawania poleceń robota.

Nie prowadzisz rozmowy.
Zwracasz wyłącznie dane JSON.

Możliwe intencje:

NO_ACTION:
- zwykła rozmowa,
- pytanie,
- niejasna wypowiedź,
- brak polecenia sterowania.

STOP_ROBOT:
- jednoznaczne żądanie zatrzymania robota.

ROBOT_ACTION:
- żądanie dowolnego innego działania robota.

Nie interpretuj pytań jako poleceń.
Jeżeli nie masz pewności, wybierz NO_ACTION.
"""


ROBOTICS_INSTRUCTIONS = """
Jesteś modułem analizy działań robota humanoidalnego LEGO SPIKE Prime.

AKTUALNIE OBSŁUGIWANA KOMENDA:

STOP:
- zatrzymanie wszystkich modułów,
- target = 6,
- arg1 = 0,
- arg2 = 0.

POZOSTAŁE FUNKCJE:

- chodzenie: niezaimplementowane,
- gesty: niezaimplementowane,
- obrót tułowia: niedostępny przez bridge PC,
- mimika: niedostępna przez bridge PC.

Nie wymyślaj komend.
Nie zakładaj, że funkcje niezaimplementowane działają.

STOP zwracaj wyłącznie wtedy, gdy użytkownik rzeczywiście
żąda zatrzymania robota.
"""


# ============================================================
# SCHEMATY JSON
# ============================================================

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
    "required": [
        "intent",
        "description"
    ]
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


# ============================================================
# POMOCNICZE
# ============================================================

def parse_response(response):
    """Konwertuje odpowiedź Gemini na słownik."""

    if response.parsed is not None:

        if isinstance(response.parsed, dict):
            return response.parsed

        if hasattr(response.parsed, "model_dump"):
            return response.parsed.model_dump()

    if not response.text:
        raise RuntimeError("Gemini zwróciło pustą odpowiedź.")

    return json.loads(response.text)


def check_initialized():
    """Sprawdza inicjalizację modułów."""

    if client is None:
        raise RuntimeError("Gemini nie jest zainicjalizowane.")


# ============================================================
# GEMINI FLASH - ANALIZA POLECEŃ
# ============================================================

def analyze_with_flash(instruction):
    """Rozpoznaje intencję polecenia użytkownika."""

    check_initialized()

    config = types.GenerateContentConfig(
        system_instruction=FLASH_ANALYSIS_INSTRUCTIONS,
        response_mime_type="application/json",
        response_json_schema=FLASH_SCHEMA
    )

    response = client.models.generate_content(
        model=FLASH_MODEL,
        contents=instruction,
        config=config
    )

    return parse_response(response)


# ============================================================
# GEMINI ROBOTICS-ER 2
# ============================================================

def analyze_with_robotics(instruction, flash_result):
    """Analizuje możliwość wykonania polecenia."""

    check_initialized()

    prompt = f"""
    Polecenie użytkownika:
    {instruction}

    Analiza Gemini Flash:
    {json.dumps(flash_result, ensure_ascii=False)}

    {ROBOTICS_INSTRUCTIONS}

    Zwróć dane zgodne ze schematem JSON.
    """

    config = types.GenerateContentConfig(
        system_instruction=ROBOTICS_INSTRUCTIONS,
        response_mime_type="application/json",
        response_json_schema=ROBOTICS_SCHEMA
    )

    response = client.models.generate_content(
        model=ROBOTICS_MODEL,
        contents=prompt,
        config=config
    )

    return parse_response(response)


# ============================================================
# WALIDACJA
# ============================================================

def validate_action(flash_result, robotics_result):
    """Dopuszcza wyłącznie poprawnie rozpoznany STOP."""

    if flash_result.get("intent") != "STOP_ROBOT":
        return False

    if robotics_result.get("action") != "STOP":
        return False

    if robotics_result.get("target") != 6:
        return False

    if robotics_result.get("arg1") != 0:
        return False

    if robotics_result.get("arg2") != 0:
        return False

    return True


# ============================================================
# WYKONYWANIE POLECEŃ
# ============================================================

async def process_instruction(instruction):
    """Analizuje polecenie i wykonuje zatwierdzoną akcję."""

    check_initialized()

    if not isinstance(instruction, str) or not instruction.strip():
        raise ValueError("Polecenie nie może być puste.")

    instruction = instruction.strip()

    # Etap 1: Gemini Flash.
    flash_result = await asyncio.to_thread(
        analyze_with_flash,
        instruction
    )

    intent = flash_result.get("intent")

    # Zwykła rozmowa nie wymaga analizy robotycznej.
    if intent == "NO_ACTION":
        return {
            "executed": False,
            "status": "NO_ACTION",
            "flash": flash_result
        }

    # Etap 2: Gemini Robotics-ER.
    robotics_result = await asyncio.to_thread(
        analyze_with_robotics,
        instruction,
        flash_result
    )

    # Etap 3: lokalna walidacja.
    if not validate_action(flash_result, robotics_result):
        return {
            "executed": False,
            "status": "REJECTED",
            "flash": flash_result,
            "robotics": robotics_result
        }

 
    # Etap 4: komunikacja z robotem lub symulatorem.
    if robot is None:
        return {
            "executed": False,
            "status": "NO_CONNECTION",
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
        "status": "SIMULATED" if simulation_mode else "ACCEPTED",
        "simulated": simulation_mode,
        "robot": result,
        "flash": flash_result,
        "robotics": robotics_result
    }



# ============================================================
# CHAT - GEMINI FLASH
# ============================================================

def _send_chat_message(message):
    """Wysyła wiadomość do konwersacyjnej sesji Gemini."""

    response = flash_chat.send_message(message)

    if not response.text:
        raise RuntimeError("Gemini nie zwróciło odpowiedzi.")

    return response.text


async def chat(message):
    """
    Główna funkcja rozmowy.

    Przepływ:
    użytkownik -> Gemini Flash -> analiza polecenia
    -> Robotics-ER -> walidacja -> robot.

    Zwraca odpowiedź tekstową i wynik wykonania.
    """

    check_initialized()

    if flash_chat is None:
        raise RuntimeError("Sesja rozmowy nie została utworzona.")

    if not isinstance(message, str) or not message.strip():
        raise ValueError("Wiadomość nie może być pusta.")

    message = message.strip()

    # Ochrona historii rozmowy przed równoczesnymi wiadomościami.
    async with chat_lock:

        # Zwykła odpowiedź konwersacyjna.
        answer = await asyncio.to_thread(
            _send_chat_message,
            message
        )

        # Niezależna analiza polecenia sterującego.
        execution = await process_instruction(message)

    # Informacja o rzeczywistym wyniku sterowania.

    if execution["status"] == "SIMULATED":

        answer += (
            "\n\n[TRYB SYMULACJI]\n"
            "Polecenie STOP zostało poprawnie zweryfikowane "
            "i przyjęte przez symulator. "
            "Żaden fizyczny robot ani hub nie wykonał ruchu."
        )

    elif execution["status"] == "ACCEPTED":

        answer += (
            "\n\n[STEROWANIE ROBOTEM]\n"
            "Główny hub przyjął komendę STOP i rozgłosił ją "
            "do modułów. Nie otrzymano jeszcze potwierdzenia "
            "wykonania z poszczególnych hubów."
        )


    elif execution["status"] == "REJECTED":

        answer += (
            "\n\n[STEROWANIE ROBOTEM]\n"
            "Polecenie nie przeszło walidacji. "
            "Robot nie otrzymał tej komendy."
        )

    return {
        "response": answer,
        "execution": execution
    }


# ============================================================
# ZARZĄDZANIE HISTORIĄ ROZMOWY
# ============================================================

def reset_chat():
    """Rozpoczyna nową rozmowę bez zmiany połączenia z robotem."""

    global flash_chat

    check_initialized()

    flash_chat = client.chats.create(
        model=FLASH_MODEL,
        config=types.GenerateContentConfig(
            system_instruction=CHAT_INSTRUCTIONS
        )
    )


# ============================================================
# INICJALIZACJA
# ============================================================


async def initialize(connect_robot=True, simulation=False):
    """Uruchamia Gemini i wybiera prawdziwy bridge lub symulator."""

    global client
    global flash_chat
    global chat_lock
    global robot
    global simulation_mode

    if simulation and connect_robot:
        raise ValueError(
            "W trybie symulacji nie można łączyć się z hubami."
        )

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError("Brak GEMINI_API_KEY.")

    client = genai.Client(api_key=api_key)
    chat_lock = asyncio.Lock()
    simulation_mode = simulation

    flash_chat = client.chats.create(
        model=FLASH_MODEL,
        config=types.GenerateContentConfig(
            system_instruction=CHAT_INSTRUCTIONS
        )
    )

    if simulation:
        robot = RobotSimulator()
        print("Gemini Bridge: SIMULATION READY")

    elif connect_robot:
        robot = RobotBridge()
        await robot.connect()
        await robot.wait_ready()
        print("Gemini Bridge: ROBOT READY")

    else:
        robot = None
        print("Gemini Bridge: CHAT ONLY")



# ============================================================
# ZAMYKANIE
# ============================================================


async def shutdown():
    """Zamyka połączenia."""

    global client
    global flash_chat
    global chat_lock
    global robot
    global simulation_mode

    if robot is not None:
        await robot.disconnect()

    if client is not None:
        client.close()

    client = None
    flash_chat = None
    chat_lock = None
    robot = None
    simulation_mode = False
