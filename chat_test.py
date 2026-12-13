"""Test rozmowy Gemini z fizycznym robotem."""

import asyncio

from ai import gemini_bridge


async def main():

    await gemini_bridge.initialize(
        connect_robot=True,
        simulation=False
    )

    print("\nRobot AI uruchomiony.")
    print("Wpisz 'exit', aby zakończyć.")
    print("Wpisz '/reset', aby wyczyścić historię.")
    print("Wpisz '/tts on' lub '/tts off', aby sterować głosem.\n")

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

            if not message:
                continue

            try:

                result = await gemini_bridge.chat(message)

                print("\nRobot:", result["response"])
                print()

            except Exception as error:

                print(f"\nBłąd: {error}\n")

    finally:

        await gemini_bridge.shutdown()


if __name__ == "__main__":
    asyncio.run(main())