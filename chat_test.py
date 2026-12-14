"""Test rozmowy, pamięci, kamery i mimiki z fizycznym robotem."""
import asyncio
from ai import gemini_bridge
from ai.speech_to_text import SpeechToText
from ai.face_tracking import FaceTracker
from ai.camera_vision import CameraVision

speech_language = "auto"
speech_provider = "auto"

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
        microphone = SpeechToText(language=speech_language, provider=speech_provider)
        message, audio_data = await asyncio.to_thread(microphone.listen_with_audio)
        if message:
            await process_message(message, audio_data)
    except Exception as error:
        print(f"[MIC] {error}")

async def voice_mode():
    print("\nTryb głosowy aktywny. Powiedz 'koniec trybu głosowego', aby wrócić.\n")
    try:
        microphone = SpeechToText(language=speech_language, provider=speech_provider)
    except Exception as error:
        print(f"[MIC] {error}")
        return
    while True:
        try:
            message, audio_data = await asyncio.to_thread(microphone.listen_with_audio)
            if not message:
                continue
            if message.lower().strip() in ("koniec trybu głosowego", "wyłącz tryb głosowy", "wróć do tekstu"):
                print("[MIC] Wyłączono tryb głosowy.")
                break
            await process_message(message, audio_data)
        except Exception as error:
            print(f"[MIC] {error}\nSpróbuję ponownie.")

async def camera_mode():
    loop = asyncio.get_running_loop()
    def send_gaze(offset):
        future = asyncio.run_coroutine_threadsafe(gemini_bridge.set_gaze(offset), loop)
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

async def look_once(prompt="Opisz, co widzisz przed robotem."):
    """Pobiera jedno zdjęcie i przekazuje je do analizy AI."""
    camera = None
    try:
        camera = CameraVision(camera_index=0)
        image_data = await asyncio.to_thread(camera.capture_jpeg)
        answer = await asyncio.to_thread(gemini_bridge.analyze_image, image_data, prompt)
        print()
        print("[CAMERA] " + answer)
        print()
    except Exception as error:
        print(f"[CAMERA] {error}")
    finally:
        if camera is not None:
            camera.close()


async def live_camera_mode(prompt="Opisz otoczenie i zwracaj uwagę na zauważalne zmiany."):
    """Pokazuje podgląd i analizuje kolejne klatki bez blokowania okna kamery."""
    camera = None
    analysis_task = None
    last_analysis = 0.0
    last_answer = "Oczekiwanie na analizę obrazu..."
    import time
    try:
        camera = CameraVision(camera_index=0)
        print("[CAMERA] Podgląd na żywo. Analiza AI co 3 sekundy. Q kończy tryb.")
        while True:
            frame = camera.read_frame()
            if frame is None:
                raise RuntimeError("Nie udało się odczytać obrazu z kamery.")

            if analysis_task is not None and analysis_task.done():
                try:
                    last_answer = analysis_task.result()
                    print(f"\n[CAMERA LIVE] {last_answer}\n")
                except Exception as error:
                    last_answer = f"Błąd analizy: {error}"
                    print(f"[CAMERA] {last_answer}")
                analysis_task = None

            now = time.monotonic()
            if analysis_task is None and now - last_analysis >= 3.0:
                image_data = camera.encode_jpeg(frame)
                analysis_task = asyncio.create_task(
                    asyncio.to_thread(gemini_bridge.analyze_image, image_data, prompt)
                )
                last_analysis = now

            camera.show(frame, last_answer)
            if camera.quit_requested():
                break
            await asyncio.sleep(0.01)
    except Exception as error:
        print(f"[CAMERA] {error}")
    finally:
        if analysis_task is not None:
            analysis_task.cancel()
        if camera is not None:
            camera.close()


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
    global speech_language, speech_provider
    await gemini_bridge.initialize(connect_robot=True, simulation=False)
    print("\nRobot AI uruchomiony.")
    print("/mic                 - jedna wypowiedź z mikrofonu")
    print("/voice               - ciągła rozmowa głosowa")
    print("/camera              - śledzenie twarzy i spojrzenie LED")
    print("/look [pytanie]      - zrób zdjęcie i zapytaj AI, co widzi")
    print("/camera-live [pytanie] - podgląd i analiza obrazu na żywo (Q kończy)")
    print("/emotion zlosc       - test mimiki (15 emocji, nazwy w documentation/EMOCJE.md)")
    print("/remember treść      - zapisz fakt w pamięci lokalnej")
    print("/memory              - pokaż pamięć")
    print("/tts on | /tts off   - sterowanie głosem TTS")
    print("/tts-provider auto|piper|espeak-ng|pyttsx3|edge-tts|gtts")
    print("/tts-language <kod lub nazwa języka>")
    print("/tts-languages       - lista języków dostępnych lokalnie")
    print("/tts-status          - diagnostyka TTS")
    print("/mic-language auto|pl-PL|en-US - język mikrofonu (auto wymaga lokalnego Whisper)")
    print("/mic-provider auto|offline|whisper|vosk|google - wybór STT")
    print("/provider <nazwa>    - wybierz dostawcę AI")
    print("/providers           - pokaż dostępność dostawców")
    print("/fallback on|off     - włącz lub wyłącz automatyczne przełączanie")
    print("/reset               - wyczyść historię rozmowy")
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
            if lowered == "/look" or lowered.startswith("/look "):
                prompt = message[len("/look"):].strip() or "Opisz, co widzisz przed robotem."
                await look_once(prompt)
                continue
            if lowered == "/camera-live" or lowered.startswith("/camera-live "):
                prompt = message[len("/camera-live"):].strip() or "Opisz otoczenie i zauważalne zmiany."
                await live_camera_mode(prompt)
                continue
            if lowered == "/memory":
                show_memory()
                continue
            if lowered.startswith("/remember "):
                fact = message[len("/remember "):].strip()
                print("Zapisano." if gemini_bridge.remember_fact(fact) else "Ta informacja już istnieje lub jest pusta.")
                continue
            if lowered.startswith("/emotion "):
                try:
                    print(await gemini_bridge.set_face_emotion(lowered.split(maxsplit=1)[1]))
                except Exception as error:
                    print(f"[FACE] {error}")
                continue
            if lowered == "/providers":
                manager = gemini_bridge.provider_manager
                print("\nDOSTAWCY AI:")
                for item in manager.available_providers():
                    marker = " [AKTYWNY]" if item["active"] else ""
                    state = "dostępny" if item["available"] else "brak klucza / wyłączony"
                    print(f"- {item['name']}: {state}, model={item['model']}{marker}")
                print(f"\nOstatnio użyty: {manager.last_provider or 'jeszcze nie użyto'}")
                print(f"Fallback: {'włączony' if manager.config.get('fallback_enabled', True) else 'wyłączony'}\n")
                continue
            if lowered.startswith("/provider "):
                try:
                    name = message.split(maxsplit=1)[1].strip()
                    gemini_bridge.provider_manager.set_active_provider(name)
                    gemini_bridge.provider_manager.save_config()
                    print(f"Aktywny provider ustawiony na: {name}\n")
                except Exception as error:
                    print(f"[PROVIDER] {error}\n")
                continue
            if lowered.startswith("/fallback "):
                value = lowered.split(maxsplit=1)[1].strip()
                if value not in ("on", "off"):
                    print("Użycie: /fallback on albo /fallback off\n")
                    continue
                enabled = value == "on"
                gemini_bridge.provider_manager.set_fallback_enabled(enabled)
                print("Fallback: " + ("włączony" if enabled else "wyłączony") + "\n")
                continue
            if lowered == "/reset":
                gemini_bridge.reset_chat()
                print("Historia rozmowy wyczyszczona. Zapisane fakty i konfiguracja providerów pozostały.\n")
                continue
            if lowered == "/tts on":
                gemini_bridge.set_tts_enabled(True)
                continue
            if lowered == "/tts off":
                gemini_bridge.set_tts_enabled(False)
                continue
            if lowered.startswith("/tts-provider "):
                try:
                    config = gemini_bridge.set_tts_provider(message.split(maxsplit=1)[1].strip())
                    print(f"Silnik TTS: {config['provider']}\n")
                except Exception as error:
                    print(f"[TTS] {error}\n")
                continue
            if lowered.startswith("/tts-language "):
                try:
                    config = gemini_bridge.set_tts_language(message.split(maxsplit=1)[1].strip())
                    print(f"Język TTS: {config['language']}\n")
                except Exception as error:
                    print(f"[TTS] {error}\n")
                continue
            if lowered == "/tts-languages":
                from ai.text_to_speech import TTS
                languages = TTS.languages()
                print("Języki lokalne / skonfigurowane:", ", ".join(languages) if languages else "brak wykrytych głosów")
                continue
            if lowered == "/tts-status":
                print("\nTTS:", gemini_bridge.get_tts_status(), "\n")
                continue
            if lowered.startswith("/mic-language "):
                speech_language = message.split(maxsplit=1)[1].strip()
                print(f"Język rozpoznawania mowy: {speech_language}\n")
                continue
            if lowered.startswith("/mic-provider "):
                value = message.split(maxsplit=1)[1].strip().lower()
                if value not in ("auto", "whisper", "vosk", "google", "offline"):
                    print("Użycie: /mic-provider auto|whisper|vosk|google\n")
                else:
                    speech_provider = value
                    print(f"STT: {speech_provider}\n")
                continue
            await process_message(message)
    except KeyboardInterrupt:
        print("\nPrzerwano program.")
    finally:
        await gemini_bridge.shutdown()

if __name__ == "__main__":
    asyncio.run(main())
