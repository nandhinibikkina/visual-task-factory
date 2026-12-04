"""End-to-end test for Stage 1: Bar Chart -> Questions -> Independent Verification -> Stats/Export."""
from __future__ import annotations

from pathlib import Path
import sys
import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app  # noqa: E402
from app.database import Base, engine, SessionLocal  # noqa: E402
from app.models import Question  # noqa: E402


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


def test_bar_chart_end_to_end_workflow():
    client = TestClient(app)

    # 1. Generate bar charts across all 5 subtypes
    for subtype in ["simple", "multiple", "horizontal", "grouped", "stacked"]:
        res = client.post(
            "/api/generate-images",
            json={
                "category": "bar_chart",
                "count": 1,
                "difficulty": "medium",
                "subtype": subtype,
                "randomize": True,
            },
        )
        assert res.status_code == 200, res.text
        imgs = res.json()
        assert len(imgs) == 1
        img = imgs[0]
        assert img["category"] == "bar_chart"
        assert img["subtype"] == subtype
        assert img["width"] > 100
        assert img["height"] > 100

        # Check static file serving
        static_res = client.get(img["image_url"])
        assert static_res.status_code == 200
        assert static_res.headers["content-type"].startswith("image/png")

        # 2. Generate questions for this bar chart
        q_res = client.post(
            "/api/generate-questions",
            json={"image_id": img["id"], "count": 6, "include_all_reasoning_types": True},
        )
        assert q_res.status_code == 200, q_res.text
        questions = q_res.json()
        assert len(questions) >= 5

        # 3. Verify answers independently
        v_res = client.post("/api/verify-answers", json={"image_id": img["id"]})
        assert v_res.status_code == 200, v_res.text
        verified = v_res.json()
        for q in verified:
            assert q["ground_truth"]["is_verified"] is True
            assert q["latest_verification"]["validation_status"] == "verified"
            assert q["latest_verification"]["verification_result"] is True
            assert len(q["latest_verification"]["explanation"]) > 10

    # 4. Verify independent engine catches tampered expected_answer
    all_q_res = client.get("/api/questions/all")
    assert all_q_res.status_code == 200
    first_q = all_q_res.json()[0]

    db = SessionLocal()
    try:
        q_row = db.query(Question).filter(Question.id == first_q["id"]).first()
        q_row.expected_answer = "TAMPERED_WRONG_VALUE"
        db.commit()
    finally:
        db.close()

    reverify_res = client.post("/api/verify-answers", json={"question_ids": [first_q["id"]]})
    assert reverify_res.status_code == 200
    reverified = reverify_res.json()[0]
    assert reverified["latest_verification"]["validation_status"] == "corrected"
    assert reverified["latest_verification"]["verification_result"] is False
    assert reverified["ground_truth"]["reference_answer"] == first_q["ground_truth"]["reference_answer"]

    # 5. Check missing API key returns clear 400 error (never fake results)
    eval_res = client.post(
        "/api/evaluate-model",
        json={"image_id": first_q["image_id"], "provider": "gemini"},
    )
    assert eval_res.status_code == 400
    assert "GEMINI_API_KEY" in eval_res.json()["detail"]

    # 6. Check dashboard stats reflect real counts
    stats_res = client.get("/api/dashboard-stats")
    assert stats_res.status_code == 200
    stats = stats_res.json()
    assert stats["total_images"] == 5
    assert stats["total_questions"] >= 25
    assert stats["verified_answers"] == stats["total_questions"]

    # 7. Check CSV and PDF export endpoints
    csv_res = client.get("/api/export-report?format=csv")
    assert csv_res.status_code == 200
    assert "evaluation_run_id" in csv_res.text

    pdf_res = client.get("/api/export-report?format=pdf")
    assert pdf_res.status_code == 200
    assert pdf_res.content.startswith(b"%PDF")
