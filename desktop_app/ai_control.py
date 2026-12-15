"""Warstwa integracyjna AI dla lokalnego panelu Robot Studio.

Uruchamia istniejący silnik rozmowy w jednym, dedykowanym wątku asyncio.
Nie łączy automatycznie huba — połączenie fizyczne obsługuje RobotControl.
"""
import asyncio
import base64
import binascii
import threading


class AIControl:
    def __init__(self):
        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(
            target=self.loop.run_forever, name="robot-ai-loop", daemon=True
        )
        self.thread.start()
        self.bridge = None
        self.speech = None
        self._initialized = False

    def _run(self, coroutine, timeout=90):
        future = asyncio.run_coroutine_threadsafe(coroutine, self.loop)
        return future.result(timeout=timeout)

    async def _ensure_initialized(self):
        if self._initialized:
            return
        from ai import gemini_bridge
        await gemini_bridge.initialize(connect_robot=False, simulation=False)
        self.bridge = gemini_bridge
        self._initialized = True

    async def _chat(self, message):
        await self._ensure_initialized()
        return await self.bridge.chat(message)

    def chat(self, message):
        if not isinstance(message, str) or not message.strip():
            raise ValueError("Wpisz wiadomość.")
        if len(message) > 8000:
            raise ValueError("Wiadomość jest za długa (limit 8000 znaków).")
        return self._run(self._chat(message))

    async def _voice(self, language="auto", provider="auto"):
        await self._ensure_initialized()
        from ai.speech_to_text import SpeechToText
        self.speech = SpeechToText(language=language, provider=provider)
        transcript, audio_data = await asyncio.to_thread(self.speech.listen_with_audio)
        if not transcript:
            return {"transcript": "", "response": "Nie rozpoznano wypowiedzi.", "execution": None}
        from ai.text_to_speech import TTS
        from ai.voice_activity import SpeechInterrupt
        monitor_stop = threading.Event()
        detector = SpeechInterrupt(threshold=650, consecutive_frames=3)
        monitor = threading.Thread(
            target=detector.monitor_microphone,
            args=(monitor_stop, TTS.is_speaking, TTS.stop, self.speech.microphone_index),
            name="robot-speech-interrupt",
            daemon=True,
        )
        monitor.start()
        try:
            result = await self.bridge.chat(transcript, audio_data=audio_data)
        finally:
            monitor_stop.set()
            monitor.join(timeout=1)
        result["transcript"] = transcript
        return result

    def voice(self, language="auto", provider="auto"):
        return self._run(self._voice(str(language), str(provider)), timeout=120)

    def stop_speech(self):
        from ai.text_to_speech import TTS
        return TTS.stop()

    async def _vision(self, encoded_image, prompt):
        await self._ensure_initialized()
        try:
            image_data = base64.b64decode(encoded_image, validate=True)
        except (ValueError, binascii.Error) as error:
            raise ValueError("Nieprawidłowe dane obrazu.") from error
        if not image_data or len(image_data) > 5 * 1024 * 1024:
            raise ValueError("Obraz musi mieć od 1 bajta do 5 MB.")
        if not (image_data.startswith(b"\xff\xd8") or image_data.startswith(b"\x89PNG\r\n\x1a\n") or image_data.startswith(b"RIFF")):
            raise ValueError("Obsługiwane formaty obrazu: JPEG, PNG i WebP.")
        if not isinstance(prompt, str) or len(prompt) > 1000:
            raise ValueError("Pytanie do obrazu jest nieprawidłowe.")
        return await asyncio.to_thread(self.bridge.analyze_image, image_data, prompt or "Opisz, co widzisz.")

    def vision(self, encoded_image, prompt="Opisz, co widzisz."):
        return self._run(self._vision(encoded_image, prompt), timeout=90)

    async def _status(self):
        await self._ensure_initialized()
        from ai.text_to_speech import TTS
        return {
            "providers": self.bridge.provider_manager.available_providers(),
            "active_provider": self.bridge.provider_manager.active_provider,
            "fallback_enabled": self.bridge.provider_manager.config.get("fallback_enabled", True),
            "tts": TTS.status(),
            "tts_enabled": self.bridge.tts_enabled,
        }

    def status(self):
        return self._run(self._status())

    async def _set_provider(self, name):
        await self._ensure_initialized()
        selected = self.bridge.provider_manager.set_active_provider(name)
        self.bridge.provider_manager.save_config()
        return {"active_provider": selected}

    def set_provider(self, name):
        return self._run(self._set_provider(name))

    async def _set_fallback(self, enabled):
        await self._ensure_initialized()
        value = self.bridge.provider_manager.set_fallback_enabled(bool(enabled))
        return {"fallback_enabled": value}

    def set_fallback(self, enabled):
        return self._run(self._set_fallback(enabled))

    async def _set_tts(self, enabled=None, provider=None, language=None):
        await self._ensure_initialized()
        from ai.text_to_speech import TTS
        if enabled is not None:
            self.bridge.set_tts_enabled(bool(enabled))
        if provider is not None or language is not None:
            TTS.configure(provider=provider, language=language)
        return {"enabled": self.bridge.tts_enabled, "status": TTS.status()}

    def set_tts(self, enabled=None, provider=None, language=None):
        return self._run(self._set_tts(enabled, provider, language))

    async def _memory(self):
        await self._ensure_initialized()
        return self.bridge.get_memory_summary()

    def memory(self):
        return self._run(self._memory())

    async def _remember(self, content, category="użytkownik"):
        await self._ensure_initialized()
        if not isinstance(content, str) or not content.strip():
            raise ValueError("Treść zapamiętywanej informacji nie może być pusta.")
        if len(content) > 1000:
            raise ValueError("Informacja jest za długa (limit 1000 znaków).")
        return {"saved": self.bridge.remember_fact(content, category)}

    def remember(self, content, category="użytkownik"):
        return self._run(self._remember(content, category))

    async def _reset(self):
        await self._ensure_initialized()
        self.bridge.reset_chat()
        return {"reset": True}

    def reset(self):
        return self._run(self._reset())

    def close(self):
        if self._initialized:
            try:
                self._run(self.bridge.shutdown(), timeout=15)
            except Exception:
                pass
        self.loop.call_soon_threadsafe(self.loop.stop)
        self.thread.join(timeout=2)
        if not self.loop.is_closed():
            self.loop.close()
