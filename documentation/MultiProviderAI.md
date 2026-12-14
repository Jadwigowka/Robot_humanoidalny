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


## Offline speech engines and constructed languages

TTS tries local Piper (when a model is configured), eSpeak NG and pyttsx3 before online Edge TTS/gTTS. The eSpeak NG development catalog lists 136 languages and accents, including many natural languages and constructed languages: Esperanto, Interlingua, Ido, Lojban, Lingua Franca Nova, Klingon, Lang Belta, Quenya, Sindarin, Pyash and the experimental Xextan voice. The exact set depends on the installed distribution; inspect it with `espeak-ng --voices` or `/tts-languages`. Interslavic currently uses Polish as an explicitly approximate pronunciation, not a native voice. Huttese (Star Wars) and Toki Pona are experimental text-only entries; no native TTS voice is claimed for them.

Install optional local engines with `pip install -r requirements-offline.txt`. Piper needs a separately downloaded ONNX voice model configured under `tts.piper_models` in `ai_config.json`. Install eSpeak NG on Ubuntu with `sudo apt install espeak-ng`.

STT supports optional local faster-whisper and Vosk backends. `/mic-provider auto` prefers a cached local Whisper model, then Vosk when `VOSK_MODEL_PATH` is set, and only then Google online recognition. Download model files beforehand. Set `VOSK_MODELS` to a JSON map of language codes to model directories to switch among multiple offline Vosk languages; `VOSK_MODEL_PATH` remains a single-model fallback. Automatic language detection requires local Whisper; Google recognition needs an explicit locale. Use `/mic-provider whisper` or `/mic-provider vosk` to require offline recognition.
