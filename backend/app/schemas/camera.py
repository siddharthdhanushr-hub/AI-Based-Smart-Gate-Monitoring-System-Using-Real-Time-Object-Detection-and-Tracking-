"""
Pydantic schemas for camera requests and responses.
"""

from typing import Literal, Optional, Tuple
from pydantic import BaseModel, Field


class GateLinePoints(BaseModel):
    p1: Tuple[int, int] = Field(..., description="Start point [x1, y1]")
    p2: Tuple[int, int] = Field(..., description="End point [x2, y2]")


class CameraStartRequest(BaseModel):
    source: Optional[str] = Field("0", description="Webcam device index or video file path")
    gate_line: Optional[GateLinePoints] = None


class CameraStartResponse(BaseModel):
    status: str
    message: str
    active_source: str
    is_running: bool
    started_at: str


class CameraStopResponse(BaseModel):
    status: str
    message: str
    is_running: bool
    stopped_at: str


class CameraSourceSwitchRequest(BaseModel):
    source_type: str = Field(..., description="webcam or file")
    source_value: str = Field(..., description="Device index or filepath")


class CameraSourceResponse(BaseModel):
    status: str
    source_type: str
    source_value: str
    message: str


class GateLineConfigRequest(BaseModel):
    orientation: Literal["horizontal", "vertical"] = "horizontal"
    position_pct: float = Field(50.0, ge=5.0, le=95.0, description="Line position percentage (Y for horizontal, X for vertical)")
    span_start_pct: float = Field(5.0, ge=0.0, le=90.0, description="Start span percentage along the line axis")
    span_end_pct: float = Field(95.0, ge=10.0, le=100.0, description="End span percentage along the line axis")
    flip_direction: bool = Field(False, description="Reverse ENTRY and EXIT direction")


class GateLineConfigResponse(BaseModel):
    status: str
    orientation: Literal["horizontal", "vertical"]
    position_pct: float
    span_start_pct: float
    span_end_pct: float
    flip_direction: bool
    p1: Tuple[int, int]
    p2: Tuple[int, int]
    frame_width: int
    frame_height: int
