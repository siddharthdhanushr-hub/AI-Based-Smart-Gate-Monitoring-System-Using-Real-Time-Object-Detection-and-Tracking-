import cv2
import numpy as np

from backend.app.services.camera_service import CameraService


def _read_stream_frame(service):
    service.is_running = True
    stream = service.get_mjpeg_stream()
    try:
        part = next(stream)
    finally:
        stream.close()
        service.is_running = False

    image_bytes = part.split(b"\r\n\r\n", 1)[1].rsplit(b"\r\n", 1)[0]
    return cv2.imdecode(np.frombuffer(image_bytes, dtype=np.uint8), cv2.IMREAD_COLOR)


def test_mjpeg_stream_prefers_annotated_frames():
    service = CameraService()
    service.current_frame = np.zeros((16, 16, 3), dtype=np.uint8)
    annotated_frame = np.zeros((16, 16, 3), dtype=np.uint8)
    annotated_frame[:, :, 1] = 255
    service.set_annotated_frame(annotated_frame)

    frame = _read_stream_frame(service)

    assert frame[8, 8, 1] > 200
    assert frame[8, 8, 0] < 50
    assert frame[8, 8, 2] < 50


def test_mjpeg_stream_uses_raw_frame_until_annotation_is_available():
    service = CameraService()
    raw_frame = np.zeros((16, 16, 3), dtype=np.uint8)
    raw_frame[:, :, 2] = 255
    service.current_frame = raw_frame

    frame = _read_stream_frame(service)

    assert frame[8, 8, 2] > 200
    assert frame[8, 8, 0] < 50
    assert frame[8, 8, 1] < 50


def test_phone_link_prefers_active_non_dark_camera(monkeypatch):
    captured = {}

    class FakeCap:
        def __init__(self, idx, api=None):
            self.idx = idx
            self.api = api
        def isOpened(self):
            return self.idx == 0
        def release(self):
            pass

    monkeypatch.setattr(CameraService, "_resolve_phone_link_msmf_index", lambda self: 0)
    monkeypatch.setattr(cv2, "VideoCapture", lambda idx, api=None: captured.setdefault("cap", FakeCap(idx, api)))
    service = CameraService()
    service.source_value = "phone_link"
    service._open_capture()

    assert service.is_synthetic is False
    assert service.source_type == "webcam"
    assert service.cap is not None
    assert service.cap.idx == 0
