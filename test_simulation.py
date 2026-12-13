
import asyncio

from ai.gemini_bridge import initialize, chat, shutdown


async def main():
    await initialize(
        connect_robot=False,
        simulation=True
    )

    print("\nTryb testowy. Wpisz 'exit', aby zakończyć.")
    print("Wpisz '/history', aby zobaczyć historię komend.\n")

    try:
        while True:
            message = input("Ty: ").strip()

            if message.lower() == "exit":
                break

            if message == "/history":
                if isinstance(robot := __import__(
                    "ai.gemini_bridge",
                    fromlist=["robot"]
                ).robot, object):
                    for command in robot.get_history():
                        print(command)
                continue

            if not message:
                continue

            result = await chat(message)

            print("\nAI:", result["response"])
            print()

    finally:
        await shutdown()


if __name__ == "__main__":
    asyncio.run(main())
