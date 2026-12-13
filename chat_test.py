"""Test rozmowy, pamięci, kamery i mimiki z fizycznym robotem."""

import asyncio

from ai import gemini_bridge
from ai.speech_to_text import SpeechToText
from ai.face_tracking import FaceTracker


async def process_message(message, audio_data=None):
    if not message:
        return
    try:
        result = await gemini_bridge.chat(message, audio_data=audio_data)
        print("\nRobot:", result["response"], "\n")
    except Exception as error:
        print(f"\nBłąd rozmowy: {error}\n")


async def microphone_once():
    try:
        microphone = SpeechToText()
        message, audio_data = await asyncio.to_thread(microphone.listen_with_audio)
        if message:
            await process_message(message, audio_data)
    except Exception as error:
        print(f"[MIC] {error}")


async def voice_mode():
    print("\nTryb głosowy aktywny. Powiedz 'koniec trybu głosowego', aby wrócić.\n")
    try:
        microphone = SpeechToText()
    except Exception as error:
        print(f"[MIC] {error}")
        return

    while True:
        try:
            message, audio_data = await asyncio.to_thread(microphone.listen_with_audio)
            if not message:
                continue
            if message.lower().strip() in (
                "koniec trybu głosowego", "wyłącz tryb głosowy", "wróć do tekstu"
            ):
                print("[MIC] Wyłączono tryb głosowy.")
                break
            await process_message(message, audio_data)
        except Exception as error:
            print(f"[MIC] {error}\nSpróbuję ponownie.")


async def camera_mode():
    loop = asyncio.get_running_loop()

    def send_gaze(offset):
        future = asyncio.run_coroutine_threadsafe(
            gemini_bridge.set_gaze(offset), loop
        )

        def report_error(done):
            try:
                done.result()
            except Exception as error:
                print(f"[VISION] Nie udało się ustawić spojrzenia: {error}")

        future.add_done_callback(report_error)

    try:
        tracker = FaceTracker(camera_index=0, on_gaze=send_gaze)
        await asyncio.to_thread(tracker.run)
    except Exception as error:
        print(f"[VISION] {error}")


def show_memory():
    data = gemini_bridge.get_memory_summary()
    print("\nZAPISANE FAKTY:")
    for category, content in data["facts"]:
        print(f"- [{category}] {content}")
    if not data["facts"]:
        print("- Brak zapisanych faktów.")
    print("\nOSTATNIE WIADOMOŚCI:")
    for role, content in data["recent_messages"]:
        print(f"{'Ty' if role == 'user' else 'Robot'}: {content}")
    if not data["recent_messages"]:
        print("- Brak historii.")
    print()


async def main():
    await gemini_bridge.initialize(connect_robot=True, simulation=False)
    print("\nRobot AI uruchomiony.")
    print("/mic                 - jedna wypowiedź z mikrofonu")
    print("/voice               - ciągła rozmowa głosowa")
    print("/camera              - śledzenie twarzy i spojrzenie LED")
    print("/emotion zlosc       - test mimiki (15 emocji, nazwy w documentation/EMOCJE.md)")
    print("/remember treść      - zapisz fakt w pamięci lokalnej")
    print("/memory              - pokaż pamięć")
    print("/tts on | /tts off   - sterowanie głosem TTS")
    print("/reset               - nowa sesja Gemini, bez kasowania pamięci")
    print("exit                 - zakończ program\n")

    try:
        while True:
            message = input("Ty: ").strip()
            lowered = message.lower()

            if lowered == "exit":
                break
            if lowered == "/mic":
                await microphone_once()
                continue
            if lowered == "/voice":
                await voice_mode()
                continue
            if lowered == "/camera":
                await camera_mode()
                continue
            if lowered == "/memory":
                show_memory()
                continue
            if lowered.startswith("/remember "):
                fact = message[len("/remember "):].strip()
                print("Zapisano." if gemini_bridge.remember_fact(fact) else "Ta informacja już istnieje lub jest pusta.")
                continue
            if lowered.startswith("/emotion "):
                emotion = lowered.split(maxsplit=1)[1]
                try:
                    print(await gemini_bridge.set_face_emotion(emotion))
                except Exception as error:
                    print(f"[FACE] {error}")
                continue
            if lowered == "/reset":
                gemini_bridge.reset_chat()
                print("Sesja Gemini zresetowana. Pamięć lokalna została zachowana.\n")
                continue
            if lowered == "/tts on":
                gemini_bridge.set_tts_enabled(True)
                continue
            if lowered == "/tts off":
                gemini_bridge.set_tts_enabled(False)
                continue

            await process_message(message)
    except KeyboardInterrupt:
        print("\nPrzerwano program.")
    finally:
        await gemini_bridge.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
