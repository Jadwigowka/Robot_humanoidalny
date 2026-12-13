"""Test rozmowy Gemini i TTS bez fizycznych hubów."""

import asyncio

from ai import gemini_bridge


async def main():

    await gemini_bridge.initialize(
        connect_robot=False,
        simulation=True
    )

    print("\nTryb testowy bez hubów.")
    print("Wpisz 'exit', aby zakończyć.")
    print("Wpisz '/history', aby zobaczyć historię komend.")
    print("Wpisz '/tts on' lub '/tts off', aby sterować głosem.")
    print("Wpisz '/reset', aby wyczyścić historię rozmowy.\n")

    try:

        while True:

            message = input("Ty: ").strip()

            if message.lower() == "exit":
                break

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

                for command in gemini_bridge.robot.get_history():
                    print(command)

                if not gemini_bridge.robot.get_history():
                    print("Brak zapisanych komend.")

                print()
                continue

            if not message:
                continue

            try:

                result = await gemini_bridge.chat(message)

                print("\nAI:", result["response"])
                print()

            except Exception as error:

                print(f"\nBłąd rozmowy: {error}\n")

    finally:

        await gemini_bridge.shutdown()


if __name__ == "__main__":
    asyncio.run(main())