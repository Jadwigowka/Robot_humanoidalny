"""Śledzenie twarzy kamerą komputera i sterowanie spojrzeniem LED robota.

Moduł nie obraca mechanicznie głowy. Wysyła poziome przesunięcie spojrzenia
do czterech matryc LED w głowie robota.
"""

import time


class FaceTracker:
    """Wykrywa największą twarz i przekazuje jej położenie do callbacku."""

    def __init__(self, camera_index=0, on_gaze=None):
        try:
            import cv2
        except ImportError as error:
            raise RuntimeError(
                "Brakuje OpenCV. Zainstaluj zależności z requirements.txt."
            ) from error

        self.cv2 = cv2
        self.camera_index = camera_index
        self.on_gaze = on_gaze
        cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        self.detector = cv2.CascadeClassifier(cascade_path)
        if self.detector.empty():
            raise RuntimeError("Nie udało się załadować detektora twarzy OpenCV.")

        self.last_sent_offset = None
        self.last_sent_at = 0.0

    def _send_gaze(self, offset):
        """Ogranicza liczbę komend wysyłanych przez BLE."""
        now = time.monotonic()
        if self.on_gaze is None:
            return
        if self.last_sent_offset is not None:
            if abs(offset - self.last_sent_offset) < 20 and now - self.last_sent_at < 0.6:
                return
        if now - self.last_sent_at < 0.25:
            return

        self.last_sent_offset = offset
        self.last_sent_at = now
        self.on_gaze(offset)

    def run(self):
        """Uruchamia okno kamery; naciśnij Q, aby zakończyć."""
        cv2 = self.cv2
        camera = cv2.VideoCapture(self.camera_index)
        if not camera.isOpened():
            raise RuntimeError(
                f"Nie można otworzyć kamery o indeksie {self.camera_index}."
            )

        print("[VISION] Śledzenie twarzy aktywne. Naciśnij Q w oknie kamery, aby zakończyć.")
        last_offset = 0

        try:
            while True:
                success, frame = camera.read()
                if not success:
                    print("[VISION] Nie udało się odczytać obrazu z kamery.")
                    break

                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                faces = self.detector.detectMultiScale(
                    gray,
                    scaleFactor=1.1,
                    minNeighbors=5,
                    minSize=(65, 65)
                )

                height, width = frame.shape[:2]
                frame_center = width // 2

                if len(faces):
                    x, y, face_width, face_height = max(
                        faces, key=lambda face: face[2] * face[3]
                    )
                    face_center = x + face_width // 2
                    offset = int((face_center - frame_center) / max(1, frame_center) * 100)
                    offset = max(-100, min(100, offset))
                    last_offset = offset

                    cv2.rectangle(
                        frame, (x, y), (x + face_width, y + face_height),
                        (0, 220, 0), 2
                    )
                    cv2.circle(frame, (face_center, y + face_height // 2), 5, (0, 0, 255), -1)
                    cv2.putText(
                        frame, f"Twarz | kierunek: {offset}", (x, max(25, y - 10)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 220, 0), 2
                    )
                    self._send_gaze(offset)
                else:
                    cv2.putText(
                        frame, "Nie wykryto twarzy", (20, 35),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 180, 255), 2
                    )
                    if last_offset != 0:
                        last_offset = 0
                        self._send_gaze(0)

                cv2.line(frame, (frame_center, 0), (frame_center, height), (180, 180, 180), 1)
                cv2.imshow("Robot - sledzenie twarzy", frame)

                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
        finally:
            camera.release()
            cv2.destroyAllWindows()
            self._send_gaze(0)
            print("[VISION] Zakończono śledzenie twarzy.")
