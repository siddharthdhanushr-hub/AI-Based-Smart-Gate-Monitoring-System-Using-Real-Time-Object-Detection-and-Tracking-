"""
Unit tests for ModelLoader and common model loading interface.
"""

import pytest
from backend.app.detection.model_loader import ModelLoader
from ai.src.inference import ModelLoader as AIModelLoader, GateObjectDetector


def test_resolve_device():
    # When explicit device provided
    assert AIModelLoader.resolve_device("cpu") == "cpu"
    assert AIModelLoader.resolve_device("cuda:0") == "cuda:0"


def test_model_loader_fallback_handling():
    # Loading non-existent weights returns a safe detector instance with fallback
    detector = AIModelLoader.load_model(
        model_path="non_existent_weights_path.pt",
        confidence=0.5,
        iou=0.45,
        device="cpu"
    )
    assert isinstance(detector, GateObjectDetector)
    assert detector.conf == 0.5
    assert detector.iou == 0.45
    assert detector.device == "cpu"


def test_backend_model_loader_defaults():
    detector = ModelLoader.get_detector()
    assert isinstance(detector, GateObjectDetector)
    assert detector.conf >= 0.0
    assert detector.iou >= 0.0


def test_custom_6_class_mapping_distinguishes_truck_and_bus():
    import numpy as np

    class _FakeTensor:
        def __init__(self, vals):
            self._vals = vals
        def item(self):
            return self._vals[0]
        def tolist(self):
            return list(self._vals)

    class _FakeBox:
        def __init__(self, cls_id, conf, xyxy):
            self.cls = [_FakeTensor([cls_id])]
            self.conf = [_FakeTensor([conf])]
            self.xyxy = [_FakeTensor(xyxy)]

    class _FakeResult:
        def __init__(self, boxes):
            self.boxes = boxes

    class _FakeCustomYolo:
        names = {0: "person", 1: "bicycle", 2: "car", 3: "motorcycle", 4: "bus", 5: "truck"}
        def predict(self, **kwargs):
            # Class 5 in 6-class model MUST resolve to truck (5), NOT COCO bus (4)
            return [_FakeResult([_FakeBox(5, 0.88, [100, 100, 300, 220])])]

    detector = GateObjectDetector(yolo_model=_FakeCustomYolo(), confidence_threshold=0.4)
    assert detector.is_custom_gate_model is True
    frame = np.zeros((360, 640, 3), dtype=np.uint8)
    detections = detector.detect(frame)
    assert len(detections) == 1
    assert detections[0]["class_id"] == 5
    assert detections[0]["class_name"] == "truck"
