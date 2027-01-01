"""
Event Processor and Monitoring Orchestrator.
Coordinates camera ingestion, detection, tracking, line crossing logic,
database persistence, and WebSocket broadcasting.
"""

from typing import Optional, Tuple
import asyncio
import time
import logging
from datetime import datetime, timezone
from backend.app.core.config import settings
from backend.app.database.session import SessionLocal
from backend.app.database.crud import record_crossing_event, log_system_alert, get_realtime_stats
from backend.app.detection.model_loader import ModelLoader
from backend.app.detection.detector import DetectionPipeline
from backend.app.counting.line_counter import LineCounter
from backend.app.services.camera_service import camera_service
from backend.app.services.connection_manager import connection_manager

logger = logging.getLogger("gate_monitoring.processor")


class MonitoringProcessor:
    """Manages continuous detection, tracking, counting, and notification cycle."""

    def __init__(self):
        detector = ModelLoader.get_detector()
        self.pipeline = DetectionPipeline(detector)
        self.counter = LineCounter(
            gate_line=(settings.GATE_LINE_P1, settings.GATE_LINE_P2),
            debounce_seconds=settings.DEBOUNCE_SECONDS,
            min_distance_px=settings.MIN_CROSSING_DISTANCE_PX,
            max_age_frames=settings.TRACK_MAX_AGE_FRAMES
        )
        self.is_running = False
        self.task: Optional[asyncio.Task] = None
        self.frame_index = 0
        self.gate_line = (settings.GATE_LINE_P1, settings.GATE_LINE_P2)
        self._has_custom_gate_line = False
        self._frame_shape: Optional[Tuple[int, int]] = None
        self._last_source_epoch: int = -1
        self.gate_line_config = {
            "orientation": "horizontal",
            "position_pct": 50.0,
            "span_start_pct": 5.0,
            "span_end_pct": 95.0,
            "flip_direction": False,
        }

    def set_gate_line(self, p1: Tuple[int, int], p2: Tuple[int, int], is_custom: bool = True) -> None:
        self.gate_line = (p1, p2)
        self.counter.update_gate_line(p1, p2)
        self._has_custom_gate_line = is_custom

    def reset_auto_gate_line(self) -> None:
        """Clears cached frame shape so the next frame re-applies gate_line_config."""
        self._has_custom_gate_line = False
        self._frame_shape = None

    def _compute_points_for_size(self, w: int, h: int) -> Tuple[Tuple[int, int], Tuple[int, int]]:
        cfg = self.gate_line_config
        pos = float(cfg["position_pct"]) / 100.0
        s0 = float(cfg["span_start_pct"]) / 100.0
        s1 = float(cfg["span_end_pct"]) / 100.0
        if s1 <= s0:
            s0, s1 = 0.05, 0.95

        if cfg["orientation"] == "vertical":
            x = max(1, min(w - 2, int(round(w * pos))))
            y1 = max(0, min(h - 2, int(round(h * s0))))
            y2 = max(y1 + 1, min(h - 1, int(round(h * s1))))
            return ((x, y2), (x, y1)) if cfg["flip_direction"] else ((x, y1), (x, y2))

        y = max(1, min(h - 2, int(round(h * pos))))
        x1 = max(0, min(w - 2, int(round(w * s0))))
        x2 = max(x1 + 1, min(w - 1, int(round(w * s1))))
        return ((x2, y), (x1, y)) if cfg["flip_direction"] else ((x1, y), (x2, y))

    def _active_frame_size(self) -> Tuple[int, int]:
        if self._frame_shape is not None:
            return self._frame_shape[1], self._frame_shape[0]
        frame = getattr(camera_service, "current_frame", None)
        if frame is not None and hasattr(frame, "shape"):
            return int(frame.shape[1]), int(frame.shape[0])
        return settings.FRAME_WIDTH, settings.FRAME_HEIGHT

    def configure_gate_line(
        self,
        orientation: str = "horizontal",
        position_pct: float = 50.0,
        span_start_pct: float = 5.0,
        span_end_pct: float = 95.0,
        flip_direction: bool = False,
    ) -> dict:
        """Applies normalized admin gate-line settings and refreshes active geometry."""
        self.gate_line_config = {
            "orientation": orientation,
            "position_pct": float(position_pct),
            "span_start_pct": float(span_start_pct),
            "span_end_pct": float(span_end_pct),
            "flip_direction": bool(flip_direction),
        }
        self._has_custom_gate_line = False
        w, h = self._active_frame_size()
        p1, p2 = self._compute_points_for_size(w, h)
        self.gate_line = (p1, p2)
        self.counter.update_gate_line(p1, p2)
        return self.get_gate_line_config()

    def get_gate_line_config(self) -> dict:
        w, h = self._active_frame_size()
        return {
            **self.gate_line_config,
            "p1": self.gate_line[0],
            "p2": self.gate_line[1],
            "frame_width": w,
            "frame_height": h,
        }

    def _sync_gate_line_to_frame(self, frame) -> None:
        if self._has_custom_gate_line or frame is None or not hasattr(frame, "shape"):
            return
        h, w = frame.shape[:2]
        if h <= 0 or w <= 0:
            return
        if self._frame_shape != (h, w):
            self._frame_shape = (h, w)
            p1, p2 = self._compute_points_for_size(w, h)
            self.gate_line = (p1, p2)
            self.counter.update_gate_line(p1, p2)
            logger.info(f"Synced {self.gate_line_config['orientation']} gate line for {w}x{h} frame: {p1} -> {p2}")

    def _reset_tracks_on_source_change(self) -> None:
        epoch = getattr(camera_service, "source_epoch", 0)
        if self._last_source_epoch != epoch:
            self._last_source_epoch = epoch
            self.counter.tracks.clear()
            tracker = getattr(self.pipeline, "tracker", None)
            if tracker is not None:
                if hasattr(tracker, "tracks") and isinstance(tracker.tracks, list):
                    tracker.tracks.clear()
                if hasattr(tracker, "objects") and isinstance(tracker.objects, dict):
                    tracker.objects.clear()
                if hasattr(tracker, "disappeared") and isinstance(tracker.disappeared, dict):
                    tracker.disappeared.clear()

    async def start(self) -> None:
        """Starts monitoring pipeline background loop."""
        if self.is_running:
            return
        self.is_running = True
        camera_service.pace_to_consumer = True
        camera_service.start()
        self.task = asyncio.create_task(self._processing_loop())
        logger.info("MonitoringProcessor loop launched.")

    async def stop(self) -> None:
        """Stops monitoring pipeline."""
        self.is_running = False
        camera_service.pace_to_consumer = False
        camera_service.mark_frame_consumed()
        if self.task and not self.task.done():
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass
        camera_service.stop()
        logger.info("MonitoringProcessor loop stopped.")

    async def _processing_loop(self) -> None:
        """Main asynchronous processing loop."""
        last_heartbeat = time.time()

        while self.is_running:
            try:
                frame = camera_service.get_latest_frame()
                if frame is None:
                    await asyncio.sleep(0.02)
                    continue

                self._reset_tracks_on_source_change()
                self._sync_gate_line_to_frame(frame)

                # Run detection and tracking
                annotated_frame, tracked_objects = self.pipeline.process_frame(frame, self.gate_line)
                camera_service.set_annotated_frame(annotated_frame)
                if hasattr(camera_service, "mark_frame_consumed"):
                    camera_service.mark_frame_consumed()
                now_ts = time.time()

                # Process line crossing
                events = self.counter.process_tracks(tracked_objects, self.frame_index, now_ts)
                self.frame_index += 1

                # If crossing events occurred, persist and broadcast immediately
                if events:
                    db = SessionLocal()
                    try:
                        for ev in events:
                            db_event = record_crossing_event(
                                db=db,
                                track_id=ev["track_id"],
                                class_id=ev["class_id"],
                                class_name=ev["class_name"],
                                direction=ev["direction"],
                                confidence=ev["confidence"],
                                bbox=ev["bbox"],
                                centroid=ev["centroid"]
                            )

                            # Broadcast live event over WebSocket
                            ws_message = {
                                "type": "GATE_CROSSING",
                                "payload": {
                                    "event_id": db_event.event_id,
                                    "track_id": ev["track_id"],
                                    "class_name": ev["class_name"],
                                    "direction": ev["direction"],
                                    "confidence": ev["confidence"],
                                    "timestamp": datetime.now(timezone.utc).isoformat()
                                }
                            }
                            await connection_manager.broadcast(ws_message)
                    finally:
                        db.close()

                # Periodic stats update broadcast (every 1 second)
                if (now_ts - last_heartbeat) >= 1.0:
                    last_heartbeat = now_ts
                    db = SessionLocal()
                    try:
                        stats = get_realtime_stats(db)
                        ws_heartbeat = {
                            "type": "STATS_UPDATE",
                            "payload": {
                                "timestamp": datetime.now(timezone.utc).isoformat(),
                                "total_entries": stats["total_entries"],
                                "total_exits": stats["total_exits"],
                                "current_tracked_objects": len(tracked_objects),
                                "camera_fps": round(camera_service.fps, 1)
                            }
                        }
                        await connection_manager.broadcast(ws_heartbeat)
                    finally:
                        db.close()

                await asyncio.sleep(0.01)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}", exc_info=True)
                await asyncio.sleep(0.1)


monitoring_processor = MonitoringProcessor()
