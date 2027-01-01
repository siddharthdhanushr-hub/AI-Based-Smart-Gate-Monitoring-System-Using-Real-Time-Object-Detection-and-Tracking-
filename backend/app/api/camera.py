"""
Camera control API routes: Start, Stop, Switch Source, and Video Upload.
"""

from datetime import datetime, timezone
import os
import re
import shutil
from fastapi import APIRouter, HTTPException, UploadFile, File
from backend.app.schemas.camera import (
    CameraStartRequest,
    CameraStartResponse,
    CameraStopResponse,
    CameraSourceSwitchRequest,
    CameraSourceResponse,
    GateLineConfigRequest,
    GateLineConfigResponse,
)
from backend.app.services.event_processor import monitoring_processor
from backend.app.services.camera_service import camera_service

router = APIRouter(prefix="/camera", tags=["Camera Controls"])

UPLOAD_DIR = os.path.join("uploads", "videos")
ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".webm"}


@router.post("/start", response_model=CameraStartResponse)
async def start_camera(request: CameraStartRequest = CameraStartRequest()):
    """Starts video ingestion and the monitoring processing loop."""
    try:
        if request.gate_line:
            monitoring_processor.set_gate_line(request.gate_line.p1, request.gate_line.p2, is_custom=True)
        else:
            monitoring_processor.reset_auto_gate_line()

        if request.source:
            camera_service.source_value = request.source

        await monitoring_processor.start()
        return CameraStartResponse(
            status="success",
            message="Camera monitoring loop started",
            active_source=camera_service.source_value,
            is_running=True,
            started_at=datetime.now(timezone.utc).isoformat()
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start camera: {str(e)}")


@router.post("/stop", response_model=CameraStopResponse)
async def stop_camera():
    """Stops video ingestion and monitoring loop."""
    try:
        await monitoring_processor.stop()
        return CameraStopResponse(
            status="success",
            message="Camera monitoring loop stopped",
            is_running=False,
            stopped_at=datetime.now(timezone.utc).isoformat()
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to stop camera: {str(e)}")


@router.post("/source", response_model=CameraSourceResponse)
async def switch_camera_source(request: CameraSourceSwitchRequest):
    """Dynamically switches active video stream source."""
    try:
        success = camera_service.switch_source(request.source_type, request.source_value)
        if not success:
            raise HTTPException(status_code=400, detail="Could not initialize requested video source")
        monitoring_processor.reset_auto_gate_line()

        return CameraSourceResponse(
            status="success",
            source_type=request.source_type,
            source_value=request.source_value,
            message="Camera source switched successfully"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to switch camera source: {str(e)}")


@router.post("/upload", response_model=CameraSourceResponse)
async def upload_camera_video(file: UploadFile = File(...)):
    """Uploads a video file and switches active monitoring to it."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="A video filename is required.")

    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_VIDEO_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported video format '{ext}'. Allowed: {', '.join(sorted(ALLOWED_VIDEO_EXTENSIONS))}"
        )

    os.makedirs(UPLOAD_DIR, exist_ok=True)
    safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", os.path.basename(file.filename))
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    saved_path = os.path.join(UPLOAD_DIR, f"{stamp}_{safe_name}").replace("\\", "/")

    try:
        with open(saved_path, "wb") as out_f:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                out_f.write(chunk)
    finally:
        await file.close()

    try:
        camera_service.switch_source("file", saved_path)
        monitoring_processor.reset_auto_gate_line()
        await monitoring_processor.start()
        return CameraSourceResponse(
            status="success",
            source_type="file",
            source_value=saved_path,
            message=f"Uploaded and monitoring {safe_name}"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start monitoring uploaded video: {str(e)}")


@router.get("/gate-line", response_model=GateLineConfigResponse)
async def get_gate_line():
    """Returns current virtual gate-line configuration and pixel endpoints."""
    cfg = monitoring_processor.get_gate_line_config()
    return GateLineConfigResponse(status="success", **cfg)


@router.post("/gate-line", response_model=GateLineConfigResponse)
async def update_gate_line(request: GateLineConfigRequest):
    """Dynamically updates gate line orientation, position, span, and direction."""
    cfg = monitoring_processor.configure_gate_line(
        orientation=request.orientation,
        position_pct=request.position_pct,
        span_start_pct=request.span_start_pct,
        span_end_pct=request.span_end_pct,
        flip_direction=request.flip_direction,
    )
    return GateLineConfigResponse(status="success", **cfg)
