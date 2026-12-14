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

## Sterowanie z poziomu chat_test.py

W konsoli programu dostępne są:

- `/providers` — pokazuje dostępność dostawców, modele, aktywny wybór i ostatnio użyty provider.
- `/provider groq` — zmienia aktywnego dostawcę; analogicznie `gemini`, `deepseek`, `openrouter`.
- `/fallback off` — wyłącza automatyczne przełączanie.
- `/fallback on` — ponownie je włącza.
- `/reset` — czyści historię rozmowy w SQLite, ale zachowuje zapisane fakty i konfigurację providerów.

Wybrany provider i ustawienie fallbacku są zapisywane w lokalnym `ai_config.json`, który jest ignorowany przez Git.

## Fallback

Najpierw wykonywany jest wybrany provider. Gdy nie ma klucza, wystąpi błąd HTTP, timeout lub niepoprawna odpowiedź, menedżer przechodzi po liście `fallback`. To przełączanie po błędzie, nie porównywanie jakości odpowiedzi.

## Granice integracji

Główna funkcja `gemini_bridge.chat()` korzysta teraz z `ProviderManager`, a więc z wybranego dostawcy i fallbacku. Historia rozmowy oraz fakty nadal pochodzą z lokalnej pamięci SQLite. Ostatni faktycznie użyty provider jest zwracany w wyniku rozmowy i wyświetlany przez `/providers`.

Ta warstwa obsługuje zwykły tekst i odpowiedzi JSON. Analiza emocji z nagrania WAV pozostaje w Gemini, ponieważ adaptery Groq/DeepSeek/OpenRouter w tej implementacji są tekstowe. Polecenia STOP również nadal przechodzą przez istniejącą analizę Gemini Flash + Robotics-ER. Jeśli Gemini nie jest skonfigurowane, zwykły chat nadal działa przez pozostałych providerów, ale analiza głosowa i interpretacja poleceń ruchowych są wyłączone. Gemini Robotics-ER i zatwierdzanie poleceń ruchowych pozostają osobną integracją. Nie należy oddawać modelom tekstowym bezpośredniego, niezweryfikowanego sterowania silnikami.

Pamięć SQLite, kamera i BLE nie są zmieniane przez sam menedżer providerów.


## Synteza mowy (TTS)

TTS jest niezależny od dostawcy tekstowego AI. Dostępne są `edge-tts`, `gTTS` i `pyttsx3`. Tryb `auto` przechodzi kolejno przez te silniki. Edge TTS i gTTS wymagają internetu; pyttsx3 działa lokalnie i korzysta z głosów zainstalowanych w systemie. Język jest wykrywany automatycznie, można go ustawić komendą `/tts-language en`, a silnik przez `/tts-provider edge-tts`. Diagnostyka: `/tts-status`.


### Esperanto

Esperanto (`eo`) jest obsługiwane przez lokalny eSpeak NG. Na Ubuntu/Debian: `sudo apt install espeak-ng`, potem `/tts-language eo`. Edge TTS nie ma skonfigurowanego głosu dla Esperanto, a aktualne wydania gTTS usunęły ten język. eSpeak NG działa lokalnie i ma bardziej syntetyczne brzmienie.
