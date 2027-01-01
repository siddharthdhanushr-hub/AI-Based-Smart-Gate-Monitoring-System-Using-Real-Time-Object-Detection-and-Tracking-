"""
Camera capture service with support for webcams, recorded video files,
and synthetic frame generation for headless/testing environments.
"""

from typing import Optional, Tuple, Generator
import cv2
import numpy as np
import os
import time
import threading
import logging
from backend.app.core.config import settings

logger = logging.getLogger("gate_monitoring.camera")


class CameraService:
    """Manages video frame ingestion and thread-safe frame access."""

    def __init__(self):
        self.source_type = "webcam"
        self.source_value = settings.DEFAULT_CAMERA_SOURCE
        self.cap: Optional[cv2.VideoCapture] = None
        self.is_running = False
        self.current_frame: Optional[np.ndarray] = None
        self.annotated_frame: Optional[np.ndarray] = None
        self.lock = threading.Lock()
        self.worker_thread: Optional[threading.Thread] = None
        self.fps = 0.0
        self.frame_count = 0
        self.is_synthetic = False
        self.source_epoch = 0
        self.pace_to_consumer = False
        self._frame_consumed = threading.Event()
        self._frame_consumed.set()

    def mark_frame_consumed(self) -> None:
        """Signals capture loop that the latest video frame has been processed."""
        self._frame_consumed.set()

    def get_source_epoch(self) -> int:
        return self.source_epoch

    def start(self, source: Optional[str] = None) -> bool:
        """Starts video ingestion thread."""
        with self.lock:
            if self.is_running:
                return True

            self.current_frame = None
            self.annotated_frame = None
            self.source_epoch += 1
            self._frame_consumed.set()
            if source is not None:
                self.source_value = str(source)
                val_lower = self.source_value.strip().lower()
                is_cam = val_lower.isdigit() or val_lower in ("phone_link", "phone", "link_to_windows")
                self.source_type = "webcam" if is_cam else "file"

            self._open_capture()
            self.is_running = True
            self.worker_thread = threading.Thread(target=self._capture_loop, daemon=True)
            self.worker_thread.start()
            logger.info(f"Camera service started with source: {self.source_value} (synthetic={self.is_synthetic})")
            return True

    def stop(self) -> bool:
        """Stops video ingestion."""
        with self.lock:
            self.is_running = False
        self._frame_consumed.set()

        if self.worker_thread and self.worker_thread.is_alive():
            self.worker_thread.join(timeout=1.5)

        with self.lock:
            if self.cap is not None:
                self.cap.release()
                self.cap = None
            self.current_frame = None
            self.annotated_frame = None
            logger.info("Camera service stopped.")
            return True

    def switch_source(self, source_type: str, source_value: str) -> bool:
        """Dynamically switches camera source."""
        was_running = self.is_running
        self.stop()
        self.source_type = source_type
        self.source_value = source_value
        if was_running:
            return self.start(source_value)
        return True

    def _resolve_phone_link_msmf_index(self) -> int:
        """
        Finds the Windows Media Foundation VideoCapture index matching
        Link to Windows / Phone Link Virtual Camera (avoiding DirectShow OBS).
        """
        if os.name != "nt":
            return 0
        try:
            import subprocess
            ps_script = (
                "Add-Type -AssemblyName System.Runtime.WindowsRuntime; "
                "$asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | "
                "Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 "
                "-and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]; "
                "$devClass = [Windows.Devices.Enumeration.DeviceClass, Windows.Devices.Enumeration, ContentType=WindowsRuntime]::VideoCapture; "
                "$op = [Windows.Devices.Enumeration.DeviceInformation, Windows.Devices.Enumeration, ContentType=WindowsRuntime]::FindAllAsync($devClass); "
                "$task = $asTask.MakeGenericMethod([Windows.Devices.Enumeration.DeviceInformationCollection]).Invoke($null, @($op)); "
                "$task.Wait(); "
                "$i=0; foreach ($d in $task.Result) { Write-Output \"$i|$($d.Name)\"; $i++ }"
            )
            proc = subprocess.run(
                ["powershell", "-NoProfile", "-Command", ps_script],
                capture_output=True, text=True, timeout=4
            )
            if proc.returncode == 0:
                for line in proc.stdout.splitlines():
                    if "|" not in line:
                        continue
                    idx_str, name = line.split("|", 1)
                    lname = name.lower()
                    if any(k in lname for k in ("virtual camera", "phone", "oneplus", "iphone", "samsung", "pixel")):
                        if "obs" not in lname:
                            return int(idx_str.strip())
        except Exception as e:
            logger.debug(f"Could not enumerate Windows VideoCapture devices: {e}")
        return 0

    def _open_phone_link_capture(self) -> Optional[cv2.VideoCapture]:
        """Opens Windows Media Foundation Phone Link Virtual Camera directly and keeps it open for phone approval."""
        idx = self._resolve_phone_link_msmf_index()
        logger.info(f"Opening Phone Link / Windows Virtual Camera on MSMF index {idx}")
        cap: Optional[cv2.VideoCapture] = None
        if hasattr(cv2, "CAP_MSMF") and os.name == "nt":
            try:
                cap = cv2.VideoCapture(idx, cv2.CAP_MSMF)
            except TypeError:
                cap = cv2.VideoCapture(idx)
        if cap is None or not cap.isOpened():
            if cap is not None:
                cap.release()
            cap = cv2.VideoCapture(idx)
        return cap

    def _open_capture(self) -> None:
        """Attempts to open physical/Phone Link/file source or falls back to synthetic frames."""
        self.is_synthetic = False
        try:
            val_str = str(self.source_value).strip().lower()
            if val_str in ("synthetic", "simulation", "sim"):
                self.is_synthetic = True
                self.cap = None
                return

            if val_str in ("phone_link", "phone", "link_to_windows"):
                self.source_type = "webcam"
                self.cap = self._open_phone_link_capture()
            elif val_str.isdigit():
                idx = int(val_str)
                self.source_type = "webcam"
                self.cap = cv2.VideoCapture(idx)
            else:
                self.source_type = "file"
                video_path = self.source_value
                if not os.path.isabs(video_path) and not os.path.exists(video_path):
                    candidate = os.path.join(os.getcwd(), video_path)
                    if os.path.exists(candidate):
                        video_path = candidate
                self.cap = cv2.VideoCapture(video_path)

            if self.cap is None or not self.cap.isOpened():
                logger.warning(f"Unable to open video source {self.source_value}. Falling back to synthetic stream.")
                self.is_synthetic = True
                self.cap = None
        except Exception as e:
            logger.warning(f"Error opening capture: {e}. Falling back to synthetic stream.")
            self.is_synthetic = True
            self.cap = None

    def _generate_synthetic_frame(self, frame_idx: int) -> np.ndarray:
        """Generates a realistic test gate frame with moving entities for verification."""
        w, h = settings.FRAME_WIDTH, settings.FRAME_HEIGHT
        frame = np.full((h, w, 3), 40, dtype=np.uint8)  # Dark asphalt background

        # Draw road / gate lane boundaries
        cv2.line(frame, (200, 0), (200, h), (100, 100, 100), 2)
        cv2.line(frame, (w - 200, 0), (w - 200, h), (100, 100, 100), 2)
        cv2.putText(frame, "GATE ACCESS LANE", (w // 2 - 120, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 200), 2)

        # Draw synthetic moving car
        y_pos = int((frame_idx * 4) % (h + 100)) - 50
        x_pos = w // 2 - 60
        if 0 <= y_pos <= h:
            cv2.rectangle(frame, (x_pos, y_pos), (x_pos + 120, y_pos + 80), (180, 80, 50), -1)
            cv2.putText(frame, "TEST VEHICLE", (x_pos, y_pos - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)

        # Status text
        cv2.putText(
            frame, f"FEED: SYNTHETIC (NO CAMERA ATTACHED) | FRAME: {frame_idx}",
            (20, h - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 200, 255), 1
        )
        return frame

    def _capture_loop(self) -> None:
        """Continuous background capture loop."""
        prev_time = time.time()
        webcam_miss_count = 0
        while self.is_running:
            frame = None
            if not self.is_synthetic and self.cap is not None:
                ret, raw = self.cap.read()
                if ret:
                    webcam_miss_count = 0
                    frame = raw
                    # Check for dark frame / awaiting Phone Link approval
                    if self.source_type == "webcam" and np.mean(raw) < 5.0:
                        is_phone = str(self.source_value).strip().lower() in ("phone_link", "phone", "link_to_windows")
                        title_msg = (
                            "[!] WAITING FOR PHONE LINK CAMERA APPROVAL"
                            if is_phone
                            else "[!] CAMERA SHUTTER CLOSED / STREAM IDLE"
                        )
                        sub_msg = (
                            "Tap the Link to Windows prompt on your phone to allow camera"
                            if is_phone
                            else "Open Phone Link or select Gate Video / Upload Video"
                        )
                        cv2.rectangle(frame, (10, 10), (frame.shape[1] - 10, 75), (25, 25, 25), -1)
                        cv2.rectangle(frame, (10, 10), (frame.shape[1] - 10, 75), (0, 140, 255), 2)
                        cv2.putText(
                            frame, title_msg,
                            (25, 38), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 200, 255), 2
                        )
                        cv2.putText(
                            frame, sub_msg,
                            (25, 62), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (220, 220, 220), 1
                        )
                else:
                    # If recorded video reached end, loop it cleanly and signal a new epoch
                    if self.source_type == "file":
                        self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                        self.source_epoch += 1
                        ret, raw = self.cap.read()
                        if ret:
                            frame = raw
                    else:
                        webcam_miss_count += 1
                        if webcam_miss_count < 30:
                            time.sleep(0.05)
                            continue
                        logger.warning("Webcam/Phone Link stream lost after retries. Switching to synthetic fallback.")
                        self.is_synthetic = True

            if frame is None or self.is_synthetic:
                frame = self._generate_synthetic_frame(self.frame_count)
                time.sleep(0.033)  # Emulate ~30 FPS

            # Calculate FPS
            now = time.time()
            dt = now - prev_time
            if dt > 0:
                self.fps = 0.9 * self.fps + 0.1 * (1.0 / dt)
            prev_time = now
            self.frame_count += 1

            with self.lock:
                self.current_frame = frame

            # Pace recorded video files so CPU inference does not skip fast vehicles past the gate line
            if self.source_type == "file" and not self.is_synthetic and self.cap is not None:
                if self.pace_to_consumer:
                    self._frame_consumed.clear()
                    self._frame_consumed.wait(timeout=0.35)
                else:
                    native_fps = self.cap.get(cv2.CAP_PROP_FPS) or 25.0
                    if native_fps <= 1 or native_fps > 120:
                        native_fps = 25.0
                    time.sleep(1.0 / native_fps)

    def get_latest_frame(self) -> Optional[np.ndarray]:
        """Thread-safe retrieval of latest frame."""
        with self.lock:
            if self.current_frame is not None:
                return self.current_frame.copy()
            return None

    def set_annotated_frame(self, frame: np.ndarray) -> None:
        """Publishes an inference-annotated frame for the MJPEG stream."""
        with self.lock:
            self.annotated_frame = frame.copy()

    def get_latest_stream_frame(self) -> Optional[np.ndarray]:
        """Returns the newest annotated frame, or the raw frame before inference starts."""
        with self.lock:
            frame = self.annotated_frame if self.annotated_frame is not None else self.current_frame
            return frame.copy() if frame is not None else None

    def get_mjpeg_stream(self) -> Generator[bytes, None, None]:
        """Generator yielding MJPEG multipart byte frames."""
        while self.is_running:
            frame = self.get_latest_stream_frame()
            if frame is None:
                time.sleep(0.03)
                continue

            success, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 75])
            if not success:
                continue

            frame_bytes = buffer.tobytes()
            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n" + frame_bytes + b"\r\n"
            )
            time.sleep(0.03)


camera_service = CameraService()
