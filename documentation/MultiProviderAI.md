# Wielu dostawców AI

## Obsługiwani dostawcy

- Gemini przez oficjalny pakiet `google-genai`.
- Groq, DeepSeek i OpenRouter przez zgodny endpoint OpenAI Chat Completions.
- Można dodać inne API zgodne z tym formatem, zmieniając `base_url`, model i nazwę zmiennej środowiskowej.

## Instalacja i konfiguracja

Skopiuj `ai_config.example.json` do `ai_config.json` w katalogu głównym. Klucze API ustaw jako zmienne środowiskowe, nigdy w pliku JSON:

```bash
export GEMINI_API_KEY="..."
export GROQ_API_KEY="..."
export DEEPSEEK_API_KEY="..."
export OPENROUTER_API_KEY="..."
```

Przykładowe modele w konfiguracji są punktami startowymi. Modele i ich dostępność zmieniają się, dlatego nazwy można edytować. OpenRouter `openrouter/free` kieruje do dostępnego modelu z darmowej puli; darmowe endpointy mają limity i mogą być chwilowo niedostępne.

## Użycie

```python
from ai.provider_manager import ProviderManager

ai = ProviderManager()
answer = ai.generate_text(
    "Jesteś asystentem robota. Odpowiadaj po polsku.",
    "Przedstaw się."
)
print(answer)
print("Odpowiedział:", ai.last_provider)
ai.close()
```

Wybór: `ai.set_active_provider("groq")`. Lista statusów: `ai.available_providers()`.

## Fallback

Najpierw wykonywany jest wybrany provider. Gdy nie ma klucza, wystąpi błąd HTTP, timeout lub niepoprawna odpowiedź, menedżer przechodzi po liście `fallback`. To przełączanie po błędzie, nie porównywanie jakości odpowiedzi.

## Granice integracji

Ta warstwa obsługuje zwykły tekst i odpowiedzi JSON. Analiza emocji z nagrania WAV pozostaje w Gemini, ponieważ adaptery Groq/DeepSeek/OpenRouter w tej implementacji są tekstowe. Gemini Robotics-ER i zatwierdzanie poleceń ruchowych pozostają osobną integracją. Nie należy oddawać modelom tekstowym bezpośredniego, niezweryfikowanego sterowania silnikami.

Pamięć SQLite, kamera i BLE nie są zmieniane przez sam menedżer providerów.
