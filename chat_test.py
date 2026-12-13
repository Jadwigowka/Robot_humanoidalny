
import asyncio

from ai.gemini_bridge import (
    initialize,
    chat,
    reset_chat,
    shutdown
)


async def main():
    await initialize()

    print("Robot AI uruchomiony.")
    print("Wpisz 'exit', aby zakończyć.")
    print("Wpisz '/reset', aby wyczyścić historię.\n")

    try:
        while True:
            message = input("Ty: ").strip()

            if message.lower() == "exit":
                break

            if message.lower() == "/reset":
                reset_chat()
                print("Historia rozmowy wyczyszczona.\n")
                continue

            if not message:
                continue

            try:
                result = await chat(message)
                print("\nRobot:", result["response"], "\n")

            except Exception as error:
                print("Błąd:", error)

    finally:
        await shutdown()


asyncio.run(main())
