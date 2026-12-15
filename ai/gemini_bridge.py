"""Bridge rozmowy Gemini, pamięci i sterowania robotem LEGO SPIKE Prime."""

import asyncio
import json
import os

genai = None
types = None

from bridge_pc import RobotBridge
from ai.provider_manager import ProviderManager
from robot_simulator import RobotSimulator
from ai.text_to_speech import TTS
from ai.robot_memory import RobotMemory
from ai.personality import PersonalityManager


FLASH_MODEL = "gemini-3.8-flash"
ROBOTICS_MODEL = "gemini-robotics-er-2-preview"

client = None
flash_chat = None
chat_lock = None
provider_manager = None
robot = None
simulation_mode = False
tts_enabled = True
last_conversation_language = "pl"
memory = RobotMemory()
personality = PersonalityManager()

EMOTION_CODES = {
    "NEUTRAL": None,
    "ANGRY": "zlosc",
    "HAPPY": "radosc",
    "SAD": "smutek",
    "SURPRISED": "zdziwienie",
    "LOVE": "zauroczenie",
    "FEAR": "strach",
    "DISGUST": "wstret",
    "SHAME": "wstyd",
    "JEALOUSY": "zazdrosc",
    "PRIDE": "duma",
    "RELIEF": "ulga",
    "HOPE": "nadzieja",
    "DISAPPOINTMENT": "rozczarowanie",
    "EXCITEMENT": "ekscytacja",
    "NOSTALGIA": "nostalgia",
}

CHAT_INSTRUCTIONS = """
Jesteś AI robota humanoidalnego LEGO SPIKE Prime.
Rozmawiasz w języku użytkownika. Dopasuj język odpowiedzi do ostatniej wiadomości. Obsługuj wiele języków naturalnych oraz sztucznych. Jeśli użytkownik używa języka sztucznego (np. Esperanto, Ido, Interlingua, Lojban, Lingua Franca Nova, Klingon, Quenya, Sindarin, Lang Belta, Pyash lub Xextan), spróbuj odpowiedzieć w tym języku; nie udawaj biegłości, jeśli nie znasz słownictwa. Interslavic traktuj jako odrębny język, nie jako polski ani rosyjski. Możesz także rozpoznawać języki fikcyjne, np. Huttese ze Star Wars, i odpowiadać w nich eksperymentalnie; jeśli nie znasz poprawnych słów, jasno to zaznacz. Nie wymyślaj słownictwa i nie mieszaj języków. Jeśli użytkownik zmieni język, natychmiast przejdź na nowy język. Nie tłumacz, chyba że o to poprosi. Pisz naturalnie, konkretnie i logicznie.
Możesz korzystać z przekazanych informacji z lokalnej pamięci robota.
Nie wymyślaj wspomnień ani możliwości sprzętu.

AKTUALNE MOŻLIWOŚCI:
- STOP: zatrzymanie modułów przez główny hub.
- Mimika: wszystkie 15 wzorów z Huby/head.py na czterech matrycach LED głowy.
- Spojrzenie: przesuwanie wzoru oczu w lewo i prawo na matrycach LED.
- Kamera: wykrywanie twarzy na komputerze i sterowanie kierunkiem spojrzenia LED.
- Obracanie całej głowy: niedostępne, ponieważ silnik portu E jest opisany jako napęd uszu.
- Chodzenie i gesty: nie są dostępne przez bridge PC.

ZASADY:
1. Nigdy nie twierdź, że robot wykonał ruch bez potwierdzenia.
2. Nie udawaj, że widzisz obraz z kamery.
3. Rozpoznawanie emocji z głosu jest tylko szacowaniem tonu, nie pewnym odczytem stanu człowieka.
4. Nie twierdź, że zapamiętasz informację, jeśli nie została zapisana w pamięci.
5. Pytanie o możliwość wykonania ruchu nie jest poleceniem.
6.Nie używaj ** (makrkdown nied działa)
"""

FLASH_ANALYSIS_INSTRUCTIONS = """
Jesteś modułem rozpoznawania poleceń robota. Rozumiesz polecenia w języku użytkownika. Zwracasz wyłącznie JSON, zachowując dokładne wartości enum ze schematu.
NO_ACTION: zwykła rozmowa, pytanie lub niejasna wypowiedź.
STOP_ROBOT: jednoznaczne żądanie zatrzymania robota.
ROBOT_ACTION: żądanie innego działania robota.
Nie interpretuj pytań jako poleceń. Przy niepewności wybierz NO_ACTION.
"""

ROBOTICS_INSTRUCTIONS = """
Rozumiej instrukcje niezależnie od języka. Zwracaj wyłącznie dane zgodne ze schematem, nie zmieniaj nazw pól ani wartości enum.
Aktualnie obsługiwana komenda ruchowa przez PC to wyłącznie STOP:
- action=STOP, target=6, arg1=0, arg2=0.
Chodzenie i gesty nie są dostępne. Nie wymyślaj komend.
"""

VOICE_EMOTION_INSTRUCTIONS = """
Oceń prawdopodobny ton emocjonalny nagrania głosu.
Korzystaj wyłącznie z cech akustycznych: intonacji, tempa, głośności,
barwy, napięcia i rytmu mowy. Nie wyciągaj wniosków z semantycznego
znaczenia wypowiedzianych słów. Nie zakładaj, że emocję da się odczytać
z pewnością. W razie niejednoznaczności wybierz NEUTRAL i niską pewność.
Dozwolone etykiety: NEUTRAL, ANGRY, HAPPY, SAD, SURPRISED, LOVE, FEAR, DISGUST, SHAME, JEALOUSY, PRIDE, RELIEF, HOPE, DISAPPOINTMENT, EXCITEMENT, NOSTALGIA. NEUTRAL oznacza brak zmiany mimiki.
"""

FLASH_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "intent": {"type": "STRING", "enum": ["NO_ACTION", "STOP_ROBOT", "ROBOT_ACTION"]},
        "description": {"type": "STRING"},
    },
    "required": ["intent", "description"],
}

ROBOTICS_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "action": {"type": "STRING", "enum": ["NONE", "STOP", "UNSUPPORTED"]},
        "target": {"type": "INTEGER"},
        "arg1": {"type": "INTEGER"},
        "arg2": {"type": "INTEGER"},
        "reason": {"type": "STRING"},
    },
    "required": ["action", "target", "arg1", "arg2", "reason"],
}

VOICE_EMOTION_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "emotion": {"type": "STRING", "enum": list(EMOTION_CODES)},
        "confidence": {"type": "NUMBER"},
    },
    "required": ["emotion", "confidence"],
}


def parse_response(response):
    """Konwertuje odpowiedź Gemini na słownik JSON."""
    if response.parsed is not None:
        if isinstance(response.parsed, dict):
            return response.parsed
        if hasattr(response.parsed, "model_dump"):
            return response.parsed.model_dump()

    if not response.text:
        raise RuntimeError("Gemini zwróciło pustą odpowiedź.")

    content = response.text.strip()
    if content.startswith("```"):
        content = content.split("\n", 1)[-1]
        if content.endswith("```"):
            content = content[:-3]
    return json.loads(content)


def check_initialized():
    if client is None:
        raise RuntimeError(
            "Ta funkcja wymaga GEMINI_API_KEY. Zwykły chat może działać przez innego providera."
        )


def speak(text, language=None):
    if not tts_enabled:
        return
    try:
        result = TTS.say(text, language=language)
        if result.get("spoken"):
            print(f"[TTS] Silnik: {result['provider']}, język: {result['language']}")
    except Exception as error:
        print(f"[TTS] Błąd syntezatora mowy: {error}")

def analyze_with_flash(instruction):
    check_initialized()
    config = types.GenerateContentConfig(
        system_instruction=FLASH_ANALYSIS_INSTRUCTIONS,
        response_mime_type="application/json",
        response_json_schema=FLASH_SCHEMA,
    )
    response = client.models.generate_content(
        model=FLASH_MODEL, contents=instruction, config=config
    )
    return parse_response(response)


def analyze_with_robotics(instruction, flash_result):
    check_initialized()
    prompt = (
        f"Polecenie użytkownika:\n{instruction}\n\n"
        f"Analiza Gemini Flash:\n{json.dumps(flash_result, ensure_ascii=False)}\n\n"
        "Zwróć dane zgodne ze schematem JSON."
    )
    config = types.GenerateContentConfig(
        system_instruction=ROBOTICS_INSTRUCTIONS,
        response_mime_type="application/json",
        response_json_schema=ROBOTICS_SCHEMA,
    )
    response = client.models.generate_content(
        model=ROBOTICS_MODEL, contents=prompt, config=config
    )
    return parse_response(response)


def validate_action(flash_result, robotics_result):
    return (
        flash_result.get("intent") == "STOP_ROBOT"
        and robotics_result.get("action") == "STOP"
        and robotics_result.get("target") == 6
        and robotics_result.get("arg1") == 0
        and robotics_result.get("arg2") == 0
    )


async def process_instruction(instruction):
    """Analizuje polecenie i wykonuje wyłącznie zatwierdzony STOP."""
    check_initialized()
    if not isinstance(instruction, str) or not instruction.strip():
        raise ValueError("Polecenie nie może być puste.")

    instruction = instruction.strip()
    flash_result = await asyncio.to_thread(analyze_with_flash, instruction)
    if flash_result.get("intent") == "NO_ACTION":
        return {"executed": False, "status": "NO_ACTION", "flash": flash_result}

    robotics_result = await asyncio.to_thread(
        analyze_with_robotics, instruction, flash_result
    )
    if not validate_action(flash_result, robotics_result):
        return {
            "executed": False,
            "status": "REJECTED",
            "flash": flash_result,
            "robotics": robotics_result,
        }

    if robot is None:
        return {
            "executed": False,
            "status": "NO_CONNECTION",
            "flash": flash_result,
            "robotics": robotics_result,
        }

    result = await robot.send_command(target=6, command=0, arg1=0, arg2=0)
    return {
        "executed": True,
        "status": "SIMULATED" if simulation_mode else "ACCEPTED",
        "simulated": simulation_mode,
        "robot": result,
        "flash": flash_result,
        "robotics": robotics_result,
    }


def analyze_image(image_data, prompt="Opisz, co widzisz na obrazie."):
    """Analizuje pojedynczy obraz z kamery przez Gemini Vision."""
    check_initialized()
    if not isinstance(image_data, (bytes, bytearray)) or not image_data:
        raise ValueError("Obraz jest pusty lub ma nieprawidłowy format.")

    image_part = types.Part.from_bytes(data=bytes(image_data), mime_type="image/jpeg")
    config = types.GenerateContentConfig(
        system_instruction=(
            "Jesteś modułem wzrokowym robota humanoidalnego. Opisuj tylko " 
            "elementy rzeczywiście widoczne na obrazie. Nie zgaduj tożsamości, " 
            "nie dopowiadaj szczegółów i zaznaczaj niepewność. Odpowiadaj po polsku, " 
            "chyba że użytkownik wyraźnie poprosi o inny język."
        ),
        temperature=0.2,
    )
    response = client.models.generate_content(
        model=FLASH_MODEL,
        contents=[image_part, str(prompt)],
        config=config,
    )
    if not response.text:
        raise RuntimeError("Gemini Vision zwróciło pustą odpowiedź.")
    return response.text.strip()


def analyze_voice_emotion(audio_data):
    """Szacuje emocję z akustycznych cech nagrania, bez analizy obrazu."""
    check_initialized()
    if not audio_data:
        return None

    audio_part = types.Part.from_bytes(data=audio_data, mime_type="audio/wav")
    config = types.GenerateContentConfig(
        system_instruction=VOICE_EMOTION_INSTRUCTIONS,
        response_mime_type="application/json",
        response_json_schema=VOICE_EMOTION_SCHEMA,
        temperature=0.1,
    )
    response = client.models.generate_content(
        model=FLASH_MODEL,
        contents=[audio_part, "Oceń ton głosu i zwróć wyłącznie wymagany JSON."],
        config=config,
    )
    result = parse_response(response)

    emotion = result.get("emotion")
    try:
        confidence = float(result.get("confidence", 0.0))
    except (TypeError, ValueError):
        confidence = 0.0

    if emotion not in EMOTION_CODES or emotion == "NEUTRAL" or confidence < 0.75:
        return {
            "emotion": "NEUTRAL",
            "face": None,
            "confidence": confidence,
            "accepted": False,
        }

    return {
        "emotion": emotion,
        "face": EMOTION_CODES[emotion],
        "confidence": confidence,
        "accepted": True,
    }


async def set_face_emotion(emotion):
    """Ustawia mimikę na głowie, jeśli bridge lub symulator jest dostępny."""
    if robot is None:
        return {"accepted": False, "reason": "Brak połączenia z robotem."}
    return await robot.send_emotion(emotion)


async def set_gaze(horizontal_offset):
    """Ustawia kierunek spojrzenia LED na podstawie położenia twarzy."""
    if robot is None:
        return {"accepted": False, "reason": "Brak połączenia z robotem."}
    return await robot.send_gaze(horizontal_offset)


def parse_emotion_command(message):
    """Rozpoznaje jawne polecenie zmiany mimiki, bez zgadywania intencji."""
    import re

    aliases = {
        "złość": "zlosc", "radość": "radosc", "wstręt": "wstret",
        "zazdrość": "zazdrosc", "angry": "zlosc", "anger": "zlosc",
        "happy": "radosc", "joy": "radosc", "sad": "smutek",
        "sadness": "smutek", "surprised": "zdziwienie", "surprise": "zdziwienie",
        "love": "zauroczenie", "fear": "strach", "disgust": "wstret",
        "shame": "wstyd", "jealousy": "zazdrosc", "pride": "duma",
        "relief": "ulga", "hope": "nadzieja", "disappointment": "rozczarowanie",
        "excitement": "ekscytacja",
    }
    available = set(EMOTION_CODES.values()) | set(aliases)
    pattern = r"(?:ustaw|zmień|zmien|wyświetl|wyswietl)\s+(?:emocję|emocje|mimikę|mimike)(?:\s+na)?\s+([\wąćęłńóśźż]+)"
    match = re.search(pattern, message.lower())
    if not match:
        return None
    emotion = match.group(1)
    emotion = aliases.get(emotion, emotion)
    return emotion if emotion in available else None


async def chat(message, audio_data=None):
    """Prowadzi rozmowę przez wybranego providera i zachowuje lokalną pamięć."""
    if provider_manager is None:
        raise RuntimeError("Menedżer providerów nie został zainicjalizowany.")
    if not isinstance(message, str) or not message.strip():
        raise ValueError("Wiadomość nie może być pusta.")

    global last_conversation_language
    message = message.strip()
    detected_language = TTS.detect_language(
        message, fallback=last_conversation_language
    )
    last_conversation_language = detected_language
    if message.lower().startswith("zapamiętaj:"):
        fact = message.split(":", 1)[1].strip()
        if fact:
            memory.add_fact(fact)

    async with chat_lock:
        facts = memory.get_facts(limit=30)
        context = "\n".join(f"- {category}: {content}" for category, content in facts)
        system_instruction = CHAT_INSTRUCTIONS + "\n\nSTYL ROZMOWY:\n" + personality.prompt()
        if context:
            system_instruction += (
                "\n\nLOKALNA PAMIĘĆ ROBOTA (fakty zapisane przez użytkownika):\n"
                + context
                + "\nUżywaj tych informacji tylko, gdy są związane z pytaniem."
            )
        history = [
            {"role": role, "content": content}
            for role, content in memory.get_recent_messages(limit=8)
        ]
        answer = await asyncio.to_thread(
            provider_manager.generate_text, system_instruction, message, history
        )
        used_provider = provider_manager.last_provider
        memory.add_message("user", message)
        memory.add_message("assistant", answer)

    voice_emotion = None
    if audio_data:
        try:
            voice_emotion = await asyncio.to_thread(analyze_voice_emotion, audio_data)
            if voice_emotion and voice_emotion["accepted"] and robot is not None:
                await set_face_emotion(voice_emotion["face"])
        except Exception as error:
            print(f"[VOICE EMOTION] Analiza głosu nie powiodła się: {error}")
            voice_emotion = None

    if client is None:
        execution = {"executed": False, "status": "GEMINI_FEATURES_DISABLED"}
    else:
        try:
            execution = await process_instruction(message)
        except Exception as error:
            print(f"[AI] Błąd analizy polecenia: {error}")
            execution = {"executed": False, "status": "ANALYSIS_ERROR", "error": str(error)}

    requested_emotion = parse_emotion_command(message)
    if requested_emotion:
        try:
            face_result = await set_face_emotion(requested_emotion)
            accepted = bool(face_result.get("accepted"))
            execution = {
                "executed": accepted,
                "status": ("SIMULATED" if simulation_mode else "ACCEPTED") if accepted else "EMOTION_ERROR",
                "action": "EMOTION",
                "emotion": requested_emotion,
                "robot": face_result,
            }
        except Exception as error:
            execution = {"executed": False, "status": "EMOTION_ERROR", "error": str(error)}

    if execution.get("action") == "EMOTION" and execution.get("executed"):
        answer += f"\n\n[MIMIKA] Przyjęto polecenie ustawienia emocji: {execution['emotion']}."
    elif execution["status"] == "EMOTION_ERROR":
        answer += "\n\n[MIMIKA] Nie udało się ustawić wybranej emocji."
    elif execution["status"] == "SIMULATED":
        answer += (
            "\n\n[TRYB SYMULACJI] Polecenie STOP zostało zweryfikowane i przyjęte "
            "przez symulator. Fizyczny robot nie wykonał ruchu."
        )
    elif execution["status"] == "ACCEPTED":
        answer += (
            "\n\n[STEROWANIE ROBOTEM] Główny hub przyjął komendę STOP i rozgłosił "
            "ją do modułów. Nie otrzymano potwierdzenia wykonania z poszczególnych hubów."
        )
    elif execution["status"] == "REJECTED":
        answer += "\n\n[STEROWANIE ROBOTEM] Polecenie nie przeszło walidacji."
    elif execution["status"] == "NO_CONNECTION":
        answer += "\n\n[STEROWANIE ROBOTEM] Brak połączenia z robotem."
    elif execution["status"] == "ANALYSIS_ERROR":
        answer += "\n\n[INFORMACJA] Analiza polecenia nie powiodła się; rozmowa działa normalnie."

    if voice_emotion and voice_emotion["accepted"]:
        answer += (
            f"\n\n[TON GŁOSU] Szacowana emocja: {voice_emotion['emotion']} "
            f"(pewność modelu: {voice_emotion['confidence']:.2f})."
        )

    answer += f"\n\n[AI] Odpowiedział dostawca: {used_provider}."
    tts_language = (
        detected_language if TTS.status()["language"] == "auto" else None
    )
    await asyncio.to_thread(speak, answer, tts_language)
    return {
        "response": answer,
        "execution": execution,
        "voice_emotion": voice_emotion,
        "provider": used_provider,
    }


def reset_chat():
    """Czyści historię rozmowy, zachowując zapisane fakty i konfigurację."""
    memory.clear_messages()


def get_memory_summary():
    return memory.summary()


def remember_fact(content, category="użytkownik"):
    return memory.add_fact(content, category)


def set_tts_provider(provider):
    return TTS.configure(provider=provider)


def set_tts_language(language):
    return TTS.configure(language=language)


def get_tts_status():
    return TTS.status()


def set_tts_enabled(enabled):
    global tts_enabled
    tts_enabled = bool(enabled)
    print("TTS: włączony" if tts_enabled else "TTS: wyłączony")


async def initialize(connect_robot=True, simulation=False):
    """Uruchamia wielu-providerowy chat i opcjonalne funkcje Gemini-only."""
    global client, flash_chat, chat_lock, provider_manager, robot, simulation_mode, genai, types

    if simulation and connect_robot:
        raise ValueError("W trybie symulacji nie można łączyć się z hubami.")
    if provider_manager is not None:
        raise RuntimeError("Bridge jest już zainicjalizowany.")

    provider_manager = ProviderManager()
    chat_lock = asyncio.Lock()
    simulation_mode = simulation

    # Gemini pozostaje opcjonalne dla analizy audio i Robotics-ER.
    if os.getenv("GEMINI_API_KEY"):
        try:
            from google import genai as google_genai
            from google.genai import types as google_types
            genai = google_genai
            types = google_types
            client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        except ImportError:
            genai = None
            types = None
            client = None
            print("[GEMINI] Brak pakietu google-genai. Funkcje Gemini-only są wyłączone.")
        flash_chat = None
    else:
        client = None
        flash_chat = None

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

    print("TTS: włączony" if tts_enabled else "TTS: wyłączony")


async def shutdown():
    """Zamyka połączenia i zwalnia zasoby."""
    global client, flash_chat, chat_lock, provider_manager, robot, simulation_mode

    if robot is not None:
        await robot.disconnect()
    if client is not None:
        client.close()
    if provider_manager is not None:
        provider_manager.close()

    client = None
    flash_chat = None
    chat_lock = None
    provider_manager = None
    robot = None
    simulation_mode = False
    print("Robot AI: STOPPED")
