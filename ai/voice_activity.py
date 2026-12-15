"""Detekcja aktywności głosowej i przerywanie odtwarzania TTS.

Moduł nie korzysta z audioop, którego nie ma w Pythonie 3.13+.
Próbki wejściowe powinny być podpisanym PCM little-endian.
"""
import math
import threading


class SpeechInterrupt:
    """Wykrywa głośne, kolejne ramki PCM i może przerwać aktywne TTS."""

    def __init__(self, threshold=700, consecutive_frames=3):
        if threshold <= 0 or consecutive_frames < 1:
            raise ValueError("Nieprawidłowe parametry detektora mowy.")
        self.threshold = int(threshold)
        self.consecutive_frames = int(consecutive_frames)
        self._active_frames = 0
        self._stop = threading.Event()

    @staticmethod
    def _pcm_rms(frame, sample_width):
        """Oblicza RMS dla podpisanego PCM little-endian (1–4 bajty)."""
        if sample_width not in (1, 2, 3, 4):
            raise ValueError("Szerokość próbki PCM musi wynosić od 1 do 4 bajtów.")
        usable_length = len(frame) - len(frame) % sample_width
        if usable_length == 0:
            return 0
        samples = (
            int.from_bytes(frame[index:index + sample_width], "little", signed=True)
            for index in range(0, usable_length, sample_width)
        )
        total = 0
        count = 0
        for sample in samples:
            total += sample * sample
            count += 1
        return math.isqrt(total // count)

    def feed_pcm(self, frame, sample_width=2):
        if not isinstance(frame, (bytes, bytearray)) or not frame:
            return False
        level = self._pcm_rms(bytes(frame), sample_width)
        self._active_frames = self._active_frames + 1 if level >= self.threshold else 0
        if self._active_frames >= self.consecutive_frames:
            self._stop.set()
        return self._stop.is_set()

    def interrupt_requested(self):
        return self._stop.is_set()

    def reset(self):
        self._active_frames = 0
        self._stop.clear()

    def interruptible_wait(self, seconds):
        """Zwraca True, gdy wykryto mowę przed upływem czasu."""
        return self._stop.wait(max(0, float(seconds)))

    def monitor_microphone(
        self,
        stop_event,
        is_speaking,
        stop_speech,
        microphone_index=None,
    ):
        """Monitoruje mikrofon podczas TTS i zatrzymuje bieżącą wypowiedź.

        Wymaga SpeechRecognition oraz PyAudio. Mikrofon jest otwierany raz
        na czas odpowiedzi AI, a kolejne wypowiedzi TTS są monitorowane osobno.
        """
        try:
            import speech_recognition as sr

            with sr.Microphone(device_index=microphone_index) as source:
                interrupted = False
                while not stop_event.is_set():
                    if not is_speaking():
                        self.reset()
                        interrupted = False
                        stop_event.wait(0.02)
                        continue

                    if interrupted:
                        stop_event.wait(0.02)
                        continue

                    frame = source.stream.read(
                        source.CHUNK,
                        exception_on_overflow=False,
                    )
                    if self.feed_pcm(frame, source.SAMPLE_WIDTH):
                        stop_speech()
                        interrupted = True
        except (ImportError, OSError) as error:
            return {"monitored": False, "error": str(error)}
        return {"monitored": True, "interrupted": self.interrupt_requested()}
