
"""Test rozmowy Gemini, mikrofonu i TTS bez fizycznych hubów."""

import asyncio

from ai import gemini_bridge
from ai.speech_to_text import SpeechToText


async def process_message(message):
    """Przekazuje wiadomość do Gemini."""

    if not message:
        return

    try:
        result = await gemini_bridge.chat(message)

        print("\nAI:", result["response"])
        print()

    except Exception as error:
        print(f"\nBłąd rozmowy: {error}\n")


async def microphone_once():
    """Nagrywa jedną wypowiedź."""

    try:
        microphone = SpeechToText()

        message = await asyncio.to_thread(
            microphone.listen
        )

        if message:
            await process_message(message)

    except Exception as error:
        print(f"[MIC] {error}")


async def voice_mode():
    """Prowadzi rozmowę głosową w pętli."""

    print("\nUruchomiono tryb głosowy.")
    print("Powiedz 'koniec trybu głosowego', aby wrócić.\n")

    try:
        microphone = SpeechToText()

    except Exception as error:
        print(f"[MIC] {error}")
        return

    while True:

        try:
            message = await asyncio.to_thread(
                microphone.listen
            )

            if not message:
                continue

            normalized = message.lower().strip()

            if normalized in (
                "koniec trybu głosowego",
                "wyłącz tryb głosowy",
                "wróć do tekstu"
            ):
                print("[MIC] Wyłączono tryb głosowy.")
                break

            await process_message(message)

        except Exception as error:
            print(f"[MIC] {error}")
            print("Spróbuję ponownie.\n")


async def main():

    await gemini_bridge.initialize(
        connect_robot=False,
        simulation=True
    )

    print("\nTryb testowy bez fizycznych hubów.")
    print("-----------------------------------")
    print("Wpisz wiadomość, aby rozmawiać.")
    print("/mic      - jedna wypowiedź z mikrofonu")
    print("/voice    - ciągła rozmowa głosowa")
    print("/tts on   - włącz głos")
    print("/tts off  - wyłącz głos")
    print("/history  - historia komend")
    print("/reset    - nowa rozmowa")
    print("exit      - zakończ program")
    print("-----------------------------------\n")

    try:

        while True:

            message = input("Ty: ").strip()

            if message.lower() == "exit":
                break

            if message.lower() == "/mic":
                await microphone_once()
                continue

            if message.lower() == "/voice":
                await voice_mode()
                continue

            if message.lower() == "/reset":
                gemini_bridge.reset_chat()
                print("Historia rozmowy wyczyszczona.\n")
                continue

            if message.lower() == "/tts on":
                gemini_bridge.set_tts_enabled(True)
                continue

            if message.lower() == "/tts off":
                gemini_bridge.set_tts_enabled(False)
                continue

            if message.lower() == "/history":

                history = gemini_bridge.robot.get_history()

                if history:
                    for command in history:
                        print(command)
                else:
                    print("Brak zapisanych komend.")

                print()
                continue

            await process_message(message)

    except KeyboardInterrupt:
        print("\nPrzerwano program.")

    finally:
        await gemini_bridge.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
