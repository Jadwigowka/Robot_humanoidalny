"""Prosty VAD dla próbek PCM i sygnał przerwania syntezy mowy."""
import audioop
import threading
import time
import wave
from io import BytesIO


class SpeechInterrupt:
    """Wykrywa mowę z poziomu energii sygnału; nie rozpoznaje treści ani emocji."""
    def __init__(self, threshold=700, consecutive_frames=3):
        if threshold <= 0 or consecutive_frames < 1:
            raise ValueError("Nieprawidłowe parametry detektora mowy.")
        self.threshold = int(threshold)
        self.consecutive_frames = int(consecutive_frames)
        self._active_frames = 0
        self._stop = threading.Event()

    def feed_pcm(self, frame, sample_width=2):
        if not isinstance(frame, (bytes, bytearray)) or not frame:
            return False
        level = audioop.rms(bytes(frame), sample_width)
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
