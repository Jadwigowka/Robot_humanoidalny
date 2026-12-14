"""Obsługa kamery PC dla analizy obrazu przez moduł AI."""


class CameraVision:
    def __init__(self, camera_index=0, width=640, height=480):
        try:
            import cv2
        except ImportError as error:
            raise RuntimeError("Brakuje OpenCV. Zainstaluj: pip install opencv-python") from error
        self.cv2 = cv2
        self.camera = cv2.VideoCapture(camera_index)
        if not self.camera.isOpened():
            self.camera.release()
            raise RuntimeError(f"Nie można otworzyć kamery o indeksie {camera_index}.")
        self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, height)

    def read_frame(self):
        success, frame = self.camera.read()
        return frame if success else None

    def encode_jpeg(self, frame):
        success, encoded = self.cv2.imencode(".jpg", frame, [self.cv2.IMWRITE_JPEG_QUALITY, 85])
        if not success:
            raise RuntimeError("Nie udało się zakodować obrazu JPEG.")
        return encoded.tobytes()

    def capture_jpeg(self):
        frame = self.read_frame()
        if frame is None:
            raise RuntimeError("Nie udało się pobrać zdjęcia z kamery.")
        return self.encode_jpeg(frame)

    def show(self, frame, status):
        preview = frame.copy()
        lines = [status[index:index + 75] for index in range(0, min(len(status), 225), 75)]
        for index, line in enumerate(lines):
            self.cv2.putText(preview, line, (12, 24 + index * 22),
                             self.cv2.FONT_HERSHEY_SIMPLEX, 0.48, (0, 220, 0), 1)
        self.cv2.imshow("Robot - kamera AI na zywo", preview)

    def quit_requested(self):
        return (self.cv2.waitKey(1) & 0xFF) == ord("q")

    def close(self):
        self.camera.release()
        self.cv2.destroyAllWindows()
