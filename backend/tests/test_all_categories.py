"""Comprehensive backend tests covering all 5 visual categories, custom data, uploads, verification, evaluation, and exports."""
from __future__ import annotations

import io
from pathlib import Path
import sys
import pytest
from PIL import Image
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app  # noqa: E402


def test_all_five_categories_end_to_end():
    client = TestClient(app)

    categories = ["bar_chart", "pie_chart", "line_graph", "data_table", "flowchart"]
    generated_ids = []

    for cat in categories:
        res = client.post(
            "/api/generate-images",
            json={"category": cat, "count": 1, "difficulty": "medium", "randomize": True},
        )
        assert res.status_code == 200, f"{cat}: {res.text}"
        img = res.json()[0]
        generated_ids.append(img["id"])
        assert img["category"] == cat

        q_res = client.post(
            "/api/generate-questions",
            json={"image_id": img["id"], "count": 5, "include_all_reasoning_types": True},
        )
        assert q_res.status_code == 200, f"{cat} questions: {q_res.text}"
        qs = q_res.json()
        assert len(qs) >= 4

        v_res = client.post("/api/verify-answers", json={"image_id": img["id"]})
        assert v_res.status_code == 200, f"{cat} verify: {v_res.text}"
        for q in v_res.json():
            assert q["ground_truth"]["is_verified"] is True
            assert q["latest_verification"]["validation_status"] == "verified"

        # Evaluate with demo_mock simulator (clearly labelled simulated mode)
        eval_res = client.post(
            "/api/evaluate-model",
            json={"image_id": img["id"], "provider": "demo_mock"},
        )
        assert eval_res.status_code == 200, f"{cat} eval: {eval_res.text}"
        summary = eval_res.json()
        assert "SIMULATED" in summary["model_name"] or summary["provider"] == "demo_mock"
        assert summary["total_questions"] == len(qs)

    # Check dashboard stats & analytics
    stats_res = client.get("/api/dashboard-stats")
    assert stats_res.status_code == 200
    stats = stats_res.json()
    assert stats["total_images"] == 5
    assert stats["evaluated_models_count"] >= 1
    assert stats["completed_evaluations"] >= 20
    assert len(stats["model_comparison"]) >= 1

    # Check CSV & PDF exports
    csv_res = client.get("/api/export-report?format=csv")
    assert csv_res.status_code == 200
    assert "demo_mock" in csv_res.text

    pdf_res = client.get("/api/export-report?format=pdf")
    assert pdf_res.status_code == 200
    assert pdf_res.content.startswith(b"%PDF")


def test_custom_chart_data_and_answer_checker():
    client = TestClient(app)

    res = client.post(
        "/api/generate-images",
        json={
            "category": "bar_chart",
            "count": 1,
            "difficulty": "medium",
            "subtype": "grouped",
            "custom_data": {
                "title": "Custom Hackathon Benchmark",
                "x_label": "Quarter",
                "y_label": "Score",
                "unit": "pts",
                "categories": ["Q1", "Q2", "Q3"],
                "series": [
                    {"name": "Model A", "values": [80, 95, 90]},
                    {"name": "Model B", "values": [70, 85, 92]},
                ],
            },
        },
    )
    assert res.status_code == 200, res.text
    img = res.json()[0]
    assert img["title"] == "Custom Hackathon Benchmark"

    q_res = client.post(
        "/api/generate-questions",
        json={"image_id": img["id"], "count": 5, "auto_verify": True},
    )
    assert q_res.status_code == 200
    qs = q_res.json()
    val_q = next(q for q in qs if q["reasoning_type"] == "value_extraction")
    ref = val_q["ground_truth"]["reference_answer"]

    # Check exact answer via /api/check-answer
    chk_ok = client.post(
        "/api/check-answer",
        json={"question_id": val_q["id"], "submitted_answer": ref},
    )
    assert chk_ok.status_code == 200
    assert chk_ok.json()["is_correct"] is True

    # Check wrong answer gives explanation
    chk_bad = client.post(
        "/api/check-answer",
        json={"question_id": val_q["id"], "submitted_answer": "99999"},
    )
    assert chk_bad.status_code == 200
    assert chk_bad.json()["is_correct"] is False
    assert chk_bad.json()["error_analysis"] is not None


def test_image_upload_validation_and_manual_review():
    client = TestClient(app)

    # Reject unsupported file extension
    bad_res = client.post(
        "/api/upload-image",
        files={"file": ("notes.txt", b"hello", "text/plain")},
        data={"category": "bar_chart"},
    )
    assert bad_res.status_code == 400

    # Reject empty file
    empty_res = client.post(
        "/api/upload-image",
        files={"file": ("empty.png", b"", "image/png")},
        data={"category": "bar_chart"},
    )
    assert empty_res.status_code == 400

    # Valid PNG upload
    buf = io.BytesIO()
    Image.new("RGB", (320, 200), color=(37, 99, 235)).save(buf, format="PNG")
    buf.seek(0)
    up_res = client.post(
        "/api/upload-image",
        files={"file": ("sample_chart.png", buf.read(), "image/png")},
        data={"category": "bar_chart", "title": "Uploaded Sample Chart", "difficulty": "easy"},
    )
    assert up_res.status_code == 200, up_res.text
    uploaded_img = up_res.json()["image"]
    assert uploaded_img["source_mode"] == "uploaded"

    # Add manual question & verify it manually
    mq_res = client.post(
        "/api/questions/manual",
        json={
            "image_id": uploaded_img["id"],
            "question_text": "What color dominates the uploaded visual?",
            "expected_answer": "Blue",
            "difficulty": "easy",
            "reasoning_type": "object_identification",
            "verify_immediately": False,
        },
    )
    assert mq_res.status_code == 200
    mq = mq_res.json()
    assert mq["ground_truth"]["is_verified"] is False

    # Cannot evaluate until manually verified
    blocked_eval = client.post(
        "/api/evaluate-model",
        json={"image_id": uploaded_img["id"], "provider": "demo_mock"},
    )
    assert blocked_eval.status_code == 400

    # Manually approve ground truth
    rev_res = client.post(
        "/api/manual-verify-answer",
        json={"question_id": mq["id"], "reference_answer": "Blue", "approve": True},
    )
    assert rev_res.status_code == 200
    assert rev_res.json()["ground_truth"]["is_verified"] is True

    # Now evaluation works
    ok_eval = client.post(
        "/api/evaluate-model",
        json={"image_id": uploaded_img["id"], "provider": "demo_mock"},
    )
    assert ok_eval.status_code == 200


def test_providers_settings_custom_variants_and_delete():
    client = TestClient(app)

    assert client.get("/api/health").status_code == 200
    provs = client.get("/api/providers").json()
    names = [p["provider"] for p in provs]
    assert "gemini" in names
    assert "demo_mock" in names

    # Settings update tolerance & model (without exposing secret)
    st_res = client.post(
        "/api/settings/provider",
        json={"default_gemini_model": "gemini-2.5-flash", "numerical_tolerance_pct": 3.5},
    )
    assert st_res.status_code == 200
    assert st_res.json()["numerical_tolerance_pct"] == 3.5

    # Custom pie chart, line graph, data table
    custom_payloads = [
        {
            "category": "pie_chart",
            "custom_data": {"title": "Custom Pie", "unit": "%", "categories": ["A", "B", "C"], "values": [50, 30, 20]},
            "auto_generate_questions": True,
        },
        {
            "category": "line_graph",
            "custom_data": {
                "title": "Custom Line",
                "x_label": "Day",
                "y_label": "Users",
                "unit": "users",
                "x_values": ["Mon", "Tue", "Wed"],
                "series": [{"name": "Active", "values": [10, 25, 40]}],
            },
            "auto_generate_questions": True,
        },
        {
            "category": "data_table",
            "custom_data": {
                "title": "Custom Table",
                "headers": ["Team", "Score", "Bugs"],
                "rows": [["Red", 95, 2], ["Blue", 88, 5]],
            },
            "auto_generate_questions": True,
        },
    ]

    for body in custom_payloads:
        r = client.post("/api/generate-images", json=body)
        assert r.status_code == 200, r.text
        created = r.json()[0]
        assert created["question_count"] >= 4
        assert created["verified_count"] == created["question_count"]
        del_r = client.delete(f"/api/images/{created['id']}")
        assert del_r.status_code == 200
        assert client.get(f"/api/images/{created['id']}").status_code == 404

