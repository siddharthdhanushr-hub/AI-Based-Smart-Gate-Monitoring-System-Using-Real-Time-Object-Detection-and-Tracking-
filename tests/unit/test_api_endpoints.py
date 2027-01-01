"""
Unit tests for FastAPI REST API endpoints using TestClient.
"""

from fastapi.testclient import TestClient
from backend.app.services.event_processor import monitoring_processor


def test_root_status(client: TestClient):
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "online"
    assert "endpoints" in data


def test_camera_start_and_stop(client: TestClient):
    # Test camera start
    start_resp = client.post("/api/camera/start", json={"source": "0"})
    assert start_resp.status_code == 200
    start_data = start_resp.json()
    assert start_data["status"] == "success"
    assert start_data["is_running"] is True

    # Test camera stop
    stop_resp = client.post("/api/camera/stop")
    assert stop_resp.status_code == 200
    stop_data = stop_resp.json()
    assert stop_data["status"] == "success"
    assert stop_data["is_running"] is False


def test_camera_source_switch(client: TestClient):
    resp = client.post("/api/camera/source", json={
        "source_type": "file",
        "source_value": "sample_video.mp4"
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "success"
    assert data["source_value"] == "sample_video.mp4"


def test_camera_video_upload_endpoint(client: TestClient, tmp_path, monkeypatch):
    import backend.app.api.camera as camera_api

    monkeypatch.setattr(camera_api, "UPLOAD_DIR", str(tmp_path))

    # Reject invalid extension
    bad_resp = client.post(
        "/api/camera/upload",
        files={"file": ("notes.txt", b"not a video", "text/plain")},
    )
    assert bad_resp.status_code == 400

    # Accept valid mp4 upload and start monitoring
    ok_resp = client.post(
        "/api/camera/upload",
        files={"file": ("gate test.mp4", b"fake-mp4-bytes", "video/mp4")},
    )
    assert ok_resp.status_code == 200
    data = ok_resp.json()
    assert data["status"] == "success"
    assert data["source_type"] == "file"
    assert data["source_value"].endswith("gate_test.mp4")

    client.post("/api/camera/stop")


def test_monitoring_stats_endpoint(client: TestClient, monkeypatch):
    monkeypatch.setattr(monitoring_processor, "is_running", False)
    response = client.get("/api/monitoring/stats")
    assert response.status_code == 200
    data = response.json()
    assert "total_entries" in data
    assert "total_exits" in data
    assert "today" in data
    assert "by_class" in data
    assert data["is_active"] is False

    monkeypatch.setattr(monitoring_processor, "is_running", True)
    response = client.get("/api/monitoring/stats")
    assert response.json()["is_active"] is True


def test_monitoring_events_endpoint(client: TestClient):
    response = client.get("/api/monitoring/events?limit=10&offset=0")
    assert response.status_code == 200
    data = response.json()
    assert "total_count" in data
    assert "events" in data
    assert isinstance(data["events"], list)


def test_analytics_endpoints(client: TestClient):
    # Test daily analytics
    resp_daily = client.get("/api/analytics/daily?days=7")
    assert resp_daily.status_code == 200
    daily_data = resp_daily.json()
    assert "data" in daily_data

    # Test hourly analytics
    resp_hourly = client.get("/api/analytics/hourly")
    assert resp_hourly.status_code == 200
    hourly_data = resp_hourly.json()
    assert "hourly_distribution" in hourly_data


def test_alerts_endpoint(client: TestClient):
    response = client.get("/api/alerts?limit=10")
    assert response.status_code == 200
    data = response.json()
    assert "total" in data
    assert "alerts" in data


def test_dynamic_gate_line_config_endpoint(client: TestClient):
    get_resp = client.get("/api/camera/gate-line")
    assert get_resp.status_code == 200
    assert get_resp.json()["orientation"] in ("horizontal", "vertical")

    post_resp = client.post("/api/camera/gate-line", json={
        "orientation": "vertical",
        "position_pct": 40.0,
        "span_start_pct": 10.0,
        "span_end_pct": 90.0,
        "flip_direction": True,
    })
    assert post_resp.status_code == 200
    data = post_resp.json()
    assert data["status"] == "success"
    assert data["orientation"] == "vertical"
    assert data["position_pct"] == 40.0
    assert data["flip_direction"] is True
    assert data["p1"][0] == data["p2"][0]
    assert data["p1"][1] > data["p2"][1]  # flipped vertical line

    # Reset back to centered horizontal default
    client.post("/api/camera/gate-line", json={
        "orientation": "horizontal",
        "position_pct": 50.0,
        "span_start_pct": 5.0,
        "span_end_pct": 95.0,
        "flip_direction": False,
    })
