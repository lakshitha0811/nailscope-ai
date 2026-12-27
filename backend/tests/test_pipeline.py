"""End-to-end tests for CV biomarker extraction, clinical screening, and ASGI routes."""

from starlette.testclient import TestClient

from app.main import app
from app.sample_generator import get_sample_image

client = TestClient(app)


def test_health_and_atlas():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    r_atlas = client.get("/api/conditions")
    assert r_atlas.status_code == 200
    assert len(r_atlas.json()["conditions"]) >= 6


def test_sample_variants_and_clinical_differentiation():
    # Healthy sample should have low yellowing
    healthy_bytes = get_sample_image("healthy")
    res_h = client.post(
        "/api/analyze",
        files={"file": ("healthy.png", healthy_bytes, "image/png")},
        data={"intake_json": "{}", "save_to_history": "false"},
    )
    assert res_h.status_code == 200
    data_h = res_h.json()
    assert data_h["quality"]["overall_score"] >= 50
    assert data_h["biomarkers"]["yellowing_index"] < 25

    # Yellow fungal sample should show elevated yellowing
    yellow_bytes = get_sample_image("yellow_fungal")
    res_y = client.post(
        "/api/analyze",
        files={"file": ("yellow.png", yellow_bytes, "image/png")},
        data={"intake_json": '{"duration": "months"}', "save_to_history": "false"},
    )
    assert res_y.status_code == 200
    data_y = res_y.json()
    assert data_y["biomarkers"]["yellowing_index"] > data_h["biomarkers"]["yellowing_index"]
    assert any(p["id"] == "onychomycosis" for p in data_y["patterns"][:2])

    # Melanonychia dark vertical band should trigger dark streak & urgent triage
    mel_bytes = get_sample_image("melanonychia")
    res_m = client.post(
        "/api/analyze",
        files={"file": ("mel.png", mel_bytes, "image/png")},
        data={"intake_json": '{"affected_nails": "single", "recent_trauma": false}', "save_to_history": "false"},
    )
    assert res_m.status_code == 200
    data_m = res_m.json()
    assert data_m["biomarkers"]["dark_streak_score"] >= 35
    assert data_m["triage"]["level"] == "urgent"

    # Cyanosis sample + shortness of breath should trigger urgent triage
    cyan_bytes = get_sample_image("cyanosis")
    res_c = client.post(
        "/api/analyze",
        files={"file": ("cyan.png", cyan_bytes, "image/png")},
        data={"intake_json": '{"shortness_of_breath": true}', "save_to_history": "false"},
    )
    assert res_c.status_code == 200
    data_c = res_c.json()
    assert data_c["biomarkers"]["cyanosis_index"] > 30
    assert data_c["triage"]["level"] == "urgent"


def test_quality_check_and_history_lifecycle():
    pale_bytes = get_sample_image("pale")
    q_res = client.post(
        "/api/quality-check",
        files={"file": ("pale.png", pale_bytes, "image/png")},
    )
    assert q_res.status_code == 200
    assert "quality" in q_res.json()
    assert q_res.json()["annotated_image"].startswith("data:image/png;base64,")

    a_res = client.post(
        "/api/analyze",
        files={"file": ("pale.png", pale_bytes, "image/png")},
        data={
            "intake_json": '{"fatigue_or_dizziness": true}',
            "save_to_history": "true",
            "scan_label": "Test Pale Check",
        },
    )
    assert a_res.status_code == 200
    scan_id = a_res.json()["scan_id"]
    assert scan_id is not None

    h_res = client.get("/api/history")
    assert h_res.status_code == 200
    assert any(item["id"] == scan_id for item in h_res.json()["scans"])

    d_res = client.delete(f"/api/history/{scan_id}")
    assert d_res.status_code == 200
    assert d_res.json()["deleted"] is True
