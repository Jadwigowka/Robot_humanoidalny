
import os
import mimetypes

from google import genai
from google.genai import types


FLASH_MODEL = "gemini-3.8-flash"
ROBOTICS_MODEL = "gemini-robotics-er-2-preview"


FLASH_INSTRUCTIONS = """
Jesteś sztuczną inteligencją robota humanoidalnego LEGO SPIKE Prime.

Rozmawiasz w języku użytkownika. Dopasuj język odpowiedzi do ostatniej wiadomości. Obsługuj wiele języków naturalnych i sztucznych, w tym Esperanto, Ido, Interlingua, Lojban, Lingua Franca Nova, Klingon, Quenya, Sindarin, Lang Belta, Pyash, Xextan i Interslavic. Eksperymentalnie rozpoznawaj także fikcyjne języki, np. Huttese ze Star Wars; nie wymyślaj słownictwa. Nie udawaj biegłości, jeśli nie znasz danego języka. Jeśli użytkownik zmieni język, przejdź na nowy język. Nie tłumacz, chyba że użytkownik o to poprosi.
Odpowiadasz naturalnie i konkretnie.
Potrafisz rozpoznawać polecenia dotyczące robota.

Nie twierdzisz, że wykonałeś ruch, jeśli nie otrzymałeś
potwierdzenia z systemu sterowania.

Nie wymyślasz możliwości robota.
"""


ROBOTICS_INSTRUCTIONS = """
Jesteś systemem planowania zadań dla robota humanoidalnego. Rozumiesz polecenia w języku użytkownika i opisuj plan w tym samym języku.

Analizujesz polecenia użytkownika i przygotowujesz plan
możliwy do wykonania przez robota.

Uwzględniaj ograniczenia fizyczne robota.
Nie wymyślaj czujników ani silników.
Nie zakładaj, że funkcje niezaimplementowane już działają.

Nie generujesz fikcyjnych potwierdzeń wykonania ruchu.
Zwracasz plan i ewentualne wymagania.
"""


class GeminiAI:

    def __init__(self):
        api_key = os.getenv("GEMINI_API_KEY")

        project = os.getenv("GOOGLE_CLOUD_PROJECT")

        if not api_key:
            raise RuntimeError("Brak GEMINI_API_KEY.")

        if not project:
            raise RuntimeError("Brak GOOGLE_CLOUD_PROJECT.")

        # Model konwersacyjny
        self.flash_client = genai.Client(
            api_key=api_key
        )

        self.flash_chat = self.flash_client.chats.create(
            model=FLASH_MODEL,
            config=types.GenerateContentConfig(
                system_instruction=FLASH_INSTRUCTIONS
            )
        )

        # Model robotyczny
        self.robotics_client = genai.Client(
            enterprise=True,
            project=project,
            location=os.getenv(
                "GOOGLE_CLOUD_LOCATION",
                "global"
            )
        )

    def chat(self, message):
        """Zwykła rozmowa z Gemini Flash."""

        response = self.flash_chat.send_message(message)

        return response.text

    def prepare_robotics_task(self, message):
        """Przygotowuje polecenie dla modelu Robotics-ER."""

        prompt = f"""
        {ROBOTICS_INSTRUCTIONS}

        Polecenie użytkownika:
        {message}

        Przygotuj precyzyjne zadanie dla systemu robotycznego.
        Nie wykonuj żadnych ruchów.
        """

        response = self.flash_client.models.generate_content(
            model=FLASH_MODEL,
            contents=prompt
        )

        return response.text

    def analyze_robotics(
        self,
        task,
        image_path=None
    ):
        """Przekazuje zadanie do Gemini Robotics-ER."""

        prompt = f"""
        {ROBOTICS_INSTRUCTIONS}

        Zadanie:
        {task}

        Przeanalizuj zadanie i przygotuj plan działania.
        Jeżeli brakuje informacji, wskaż czego brakuje.
        """

        contents = [prompt]

        if image_path:
            mime_type, _ = mimetypes.guess_type(image_path)

            if not mime_type:
                raise ValueError("Nieznany format obrazu.")

            with open(image_path, "rb") as file:
                image_data = file.read()

            contents.append(
                types.Part.from_bytes(
                    data=image_data,
                    mime_type=mime_type
                )
            )

        response = self.robotics_client.models.generate_content(
            model=ROBOTICS_MODEL,
            contents=contents
        )

        return response.text

    def robot_task(self, message, image_path=None):
        """
        Przepływ:
        Flash -> Robotics-ER -> Flash.
        """

        print("Gemini Flash przygotowuje zadanie...")

        task = self.prepare_robotics_task(message)

        print("Gemini Robotics-ER analizuje zadanie...")

        plan = self.analyze_robotics(
            task,
            image_path
        )

        print("Gemini Flash przygotowuje odpowiedź...")

        final_response = self.flash_client.models.generate_content(
            model=FLASH_MODEL,
            contents=f"""
            Użytkownik poprosił o wykonanie zadania przez robota.

            Zadanie:
            {message}

            Plan przygotowany przez Robotics-ER:
            {plan}

            Wyjaśnij użytkownikowi plan w języku jego polecenia.
            Nie twierdź, że robot wykonał zadanie.
            """
        )

        return {
            "task": task,
            "plan": plan,
            "answer": final_response.text
        }

    def close(self):
        self.flash_client.close()
        self.robotics_client.close()
