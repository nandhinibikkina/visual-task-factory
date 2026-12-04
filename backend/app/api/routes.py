"""All REST API endpoints for Visual Task Factory."""
from __future__ import annotations

import os
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile
from PIL import Image
from sqlalchemy import desc, func
from sqlalchemy.orm import Session

from app.ai.base import ProviderNotConfiguredError
from app.ai.registry import ProviderRegistry
from app.config import settings
from app.database import get_db
from app.evaluation.evaluator import ModelEvaluator, compare_answers
from app.export.reporter import generate_csv_report, generate_pdf_report
from app.generators.base import ImageGeneratorRegistry
import app.generators  # noqa: F401 - ensure generators register themselves
from app.models import (
    AIModelResponse,
    EvaluationResult,
    GroundTruthAnswer,
    ImageRecord,
    ImageSourceDataset,
    Question,
    VerificationRecord,
)
from app.questions.generator import QuestionGenerator, new_question_id
from app.schemas import (
    CheckAnswerRequest,
    DashboardStatsOut,
    EvaluateModelRequest,
    EvaluationMetricsSummary,
    EvaluationResultOut,
    GenerateImagesRequest,
    GenerateQuestionsRequest,
    GroundTruthOut,
    ImageDetailOut,
    ImageRecordOut,
    ManualQuestionRequest,
    ManualReviewRequest,
    ProviderStatusOut,
    QuestionOut,
    SettingsUpdateRequest,
    VerificationRecordOut,
    VerifyAnswersRequest,
)
from app.verification.engine import VerificationEngine

router = APIRouter(prefix="/api", tags=["Visual Task Factory"])

question_generator = QuestionGenerator()
verification_engine = VerificationEngine()


def _image_url_for(record: ImageRecord) -> str:
    folder = "generated" if record.source_mode == "synthetic" else "uploaded"
    return f"/static/{folder}/{record.filename}"


def _serialize_image(record: ImageRecord, db: Session) -> ImageRecordOut:
    q_count = db.query(func.count(Question.id)).filter(Question.image_id == record.id).scalar() or 0
    v_count = (
        db.query(func.count(GroundTruthAnswer.id))
        .join(Question, GroundTruthAnswer.question_id == Question.id)
        .filter(Question.image_id == record.id, GroundTruthAnswer.is_verified.is_(True))
        .scalar()
        or 0
    )
    return ImageRecordOut(
        id=record.id,
        filename=record.filename,
        image_url=_image_url_for(record),
        category=record.category,
        subtype=record.subtype,
        source_mode=record.source_mode,
        difficulty=record.difficulty,
        title=record.title,
        width=record.width,
        height=record.height,
        file_size_bytes=record.file_size_bytes,
        ai_summary=record.ai_summary,
        question_count=q_count,
        verified_count=v_count,
        created_at=record.created_at,
    )


def _serialize_question(q: Question, db: Session) -> QuestionOut:
    gt = q.ground_truth
    latest_ver = (
        db.query(VerificationRecord)
        .filter(VerificationRecord.question_id == q.id)
        .order_by(desc(VerificationRecord.created_at), desc(VerificationRecord.id))
        .first()
    )
    return QuestionOut(
        id=q.id,
        image_id=q.image_id,
        category=q.category,
        question_text=q.question_text,
        expected_answer=q.expected_answer,
        difficulty=q.difficulty,
        reasoning_type=q.reasoning_type,
        source_type=q.source_type,
        verification_spec=q.verification_spec,
        ground_truth=GroundTruthOut.model_validate(gt) if gt else None,
        latest_verification=VerificationRecordOut.model_validate(latest_ver) if latest_ver else None,
        created_at=q.created_at,
    )


def _verify_single_question(q: Question, image: ImageRecord, db: Session) -> VerificationRecord:
    dataset = image.source_dataset
    structured_data = dataset.structured_data if dataset else None
    outcome = verification_engine.verify_question(
        question_expected=q.expected_answer,
        source_mode=image.source_mode,
        structured_data=structured_data,
        verification_spec=q.verification_spec,
    )

    gt = db.query(GroundTruthAnswer).filter(GroundTruthAnswer.question_id == q.id).first()
    if gt is None:
        gt = GroundTruthAnswer(
            question_id=q.id,
            reference_answer=outcome.reference_answer,
            answer_type=outcome.answer_type,
            unit=outcome.unit,
            is_verified=outcome.is_ground_truth_verified,
            verification_source=outcome.verification_source,
        )
        db.add(gt)
        db.flush()
    else:
        gt.reference_answer = outcome.reference_answer
        gt.answer_type = outcome.answer_type
        gt.unit = outcome.unit
        gt.is_verified = outcome.is_ground_truth_verified
        gt.verification_source = outcome.verification_source

    ver_record = VerificationRecord(
        question_id=q.id,
        ground_truth_id=gt.id,
        reference_answer=outcome.reference_answer,
        verification_result=outcome.verification_result,
        validation_status=outcome.validation_status,
        explanation=outcome.explanation,
        error_details=outcome.error_details,
        verified_by=outcome.verified_by,
    )
    db.add(ver_record)
    db.flush()
    return ver_record


@router.get("/health")
def health_check():
    return {"status": "ok", "app": settings.app_name, "version": settings.app_version}


@router.post("/generate-images", response_model=List[ImageRecordOut])
def generate_images(payload: GenerateImagesRequest, db: Session = Depends(get_db)):
    try:
        generator = ImageGeneratorRegistry.get(payload.category)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    created_records: List[ImageRecordOut] = []
    for i in range(payload.count):
        item_seed = (payload.seed + i) if payload.seed is not None else None
        try:
            artifact = generator.generate(
                difficulty=payload.difficulty,
                subtype=payload.subtype,
                randomize=payload.randomize,
                seed=item_seed,
                custom_data=payload.custom_data,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
        img_record = ImageRecord(
            id=artifact.image_id,
            filename=artifact.filename,
            file_path=artifact.file_path,
            category=artifact.category,
            subtype=artifact.subtype,
            source_mode="synthetic",
            difficulty=artifact.difficulty,
            title=artifact.title,
            width=artifact.width,
            height=artifact.height,
            file_size_bytes=artifact.file_size_bytes,
        )
        db.add(img_record)
        db.flush()

        dataset_record = ImageSourceDataset(
            image_id=artifact.image_id,
            category=artifact.category,
            subtype=artifact.subtype,
            structured_data=artifact.structured_data,
            metadata_json=artifact.metadata_json,
        )
        db.add(dataset_record)
        db.flush()

        if payload.auto_generate_questions:
            q_dicts = question_generator.generate_for_image(
                image=img_record,
                dataset=dataset_record,
                count=5,
                difficulty=payload.difficulty,
                include_all_reasoning_types=True,
            )
            for qd in q_dicts:
                q_obj = Question(**qd, source_type="structured_synthetic")
                db.add(q_obj)
                db.flush()
                _verify_single_question(q_obj, img_record, db)

        db.commit()
        db.refresh(img_record)
        created_records.append(_serialize_image(img_record, db))

    return created_records


@router.get("/images", response_model=List[ImageRecordOut])
def list_images(
    category: Optional[str] = None,
    source_mode: Optional[str] = None,
    difficulty: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(ImageRecord)
    if category and category != "all":
        query = query.filter(ImageRecord.category == category)
    if source_mode and source_mode != "all":
        query = query.filter(ImageRecord.source_mode == source_mode)
    if difficulty and difficulty != "all":
        query = query.filter(ImageRecord.difficulty == difficulty)

    records = query.order_by(desc(ImageRecord.created_at)).all()
    return [_serialize_image(rec, db) for rec in records]


@router.get("/images/{image_id}", response_model=ImageDetailOut)
def get_image_detail(image_id: str, db: Session = Depends(get_db)):
    record = db.query(ImageRecord).filter(ImageRecord.id == image_id).first()
    if not record:
        raise HTTPException(status_code=404, detail=f"Image '{image_id}' not found.")
    base = _serialize_image(record, db)
    return ImageDetailOut(
        **base.model_dump(),
        source_dataset=record.source_dataset,
    )


@router.delete("/images/{image_id}")
def delete_image(image_id: str, db: Session = Depends(get_db)):
    record = db.query(ImageRecord).filter(ImageRecord.id == image_id).first()
    if not record:
        raise HTTPException(status_code=404, detail=f"Image '{image_id}' not found.")
    file_path = Path(record.file_path)
    db.delete(record)
    db.commit()
    if file_path.exists():
        try:
            file_path.unlink()
        except OSError:
            pass
    return {"deleted": True, "image_id": image_id}


@router.post("/upload-image")
def upload_image(
    file: UploadFile = File(...),
    category: str = Form("bar_chart"),
    title: Optional[str] = Form(None),
    difficulty: str = Form("medium"),
    run_ai_analysis: bool = Form(False),
    num_questions: int = Form(4),
    db: Session = Depends(get_db),
):
    allowed_exts = {".png", ".jpg", ".jpeg"}
    orig_name = file.filename or "upload.png"
    ext = Path(orig_name).suffix.lower()
    if ext not in allowed_exts:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed formats: PNG, JPG, JPEG.",
        )

    image_id = f"upl_{uuid.uuid4().hex[:12]}"
    saved_filename = f"{image_id}{ext}"
    settings.uploaded_dir.mkdir(parents=True, exist_ok=True)
    dest_path = settings.uploaded_dir / saved_filename

    with open(dest_path, "wb") as out_f:
        shutil.copyfileobj(file.file, out_f)

    file_size = os.path.getsize(dest_path)
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if file_size == 0:
        dest_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if file_size > max_bytes:
        dest_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=400,
            detail=f"File exceeds maximum allowed size of {settings.max_upload_size_mb} MB.",
        )

    # Validate actual image bytes using Pillow
    try:
        with Image.open(dest_path) as im:
            im.verify()
        with Image.open(dest_path) as im:
            width, height = im.size
    except Exception as exc:
        if dest_path.exists():
            dest_path.unlink()
        raise HTTPException(status_code=400, detail=f"Invalid or corrupted image file: {exc}")
    img_record = ImageRecord(
        id=image_id,
        filename=saved_filename,
        file_path=str(dest_path),
        category=category,
        subtype="uploaded",
        source_mode="uploaded",
        difficulty=difficulty,
        title=title.strip() if title and title.strip() else Path(orig_name).stem,
        width=width,
        height=height,
        file_size_bytes=file_size,
    )
    db.add(img_record)
    db.commit()
    db.refresh(img_record)

    ai_status = "skipped"
    ai_message = None
    generated_questions: List[QuestionOut] = []

    if run_ai_analysis:
        provider = ProviderRegistry.get("gemini")
        if not provider.is_configured():
            ai_status = "not_configured"
            ai_message = provider.configuration_message()
        else:
            try:
                analysis = provider.analyze_uploaded_image(
                    image_path=str(dest_path),
                    category_hint=category,
                    num_questions=num_questions,
                )
                img_record.ai_summary = analysis
                if analysis.get("detected_category") in (
                    "bar_chart",
                    "pie_chart",
                    "line_graph",
                    "data_table",
                    "flowchart",
                ):
                    img_record.category = analysis["detected_category"]

                for cq in analysis.get("candidate_questions", []):
                    q = Question(
                        id=new_question_id(),
                        image_id=img_record.id,
                        category=img_record.category,
                        question_text=cq.get("question_text", ""),
                        expected_answer=str(cq.get("proposed_answer", "")),
                        difficulty=cq.get("difficulty", difficulty)
                        if cq.get("difficulty") in ("easy", "medium", "hard")
                        else difficulty,
                        reasoning_type=cq.get("reasoning_type", "value_extraction"),
                        verification_spec=None,
                        source_type="ai_uploaded",
                    )
                    db.add(q)
                    db.flush()
                    _verify_single_question(q, img_record, db)
                    generated_questions.append(_serialize_question(q, db))

                db.commit()
                db.refresh(img_record)
                ai_status = "completed"
            except Exception as exc:
                ai_status = "error"
                ai_message = str(exc)

    return {
        "image": _serialize_image(img_record, db),
        "ai_analysis_status": ai_status,
        "ai_message": ai_message,
        "generated_questions": generated_questions,
    }


@router.post("/images/{image_id}/analyze")
def analyze_uploaded_image(
    image_id: str,
    num_questions: int = Query(default=4, ge=1, le=10),
    provider_name: str = Query(default="gemini"),
    model_name: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    img_record = db.query(ImageRecord).filter(ImageRecord.id == image_id).first()
    if not img_record:
        raise HTTPException(status_code=404, detail=f"Image '{image_id}' not found.")

    provider = ProviderRegistry.get(provider_name)
    if not provider.is_configured():
        raise HTTPException(status_code=400, detail=provider.configuration_message())

    try:
        analysis = provider.analyze_uploaded_image(
            image_path=img_record.file_path,
            category_hint=img_record.category,
            num_questions=num_questions,
            model_name=model_name,
        )
    except ProviderNotConfiguredError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"AI image analysis failed: {exc}")

    img_record.ai_summary = analysis
    created_qs: List[QuestionOut] = []
    for cq in analysis.get("candidate_questions", []):
        q = Question(
            id=new_question_id(),
            image_id=img_record.id,
            category=img_record.category,
            question_text=cq.get("question_text", ""),
            expected_answer=str(cq.get("proposed_answer", "")),
            difficulty=cq.get("difficulty", img_record.difficulty)
            if cq.get("difficulty") in ("easy", "medium", "hard")
            else img_record.difficulty,
            reasoning_type=cq.get("reasoning_type", "value_extraction"),
            verification_spec=None,
            source_type="ai_uploaded",
        )
        db.add(q)
        db.flush()
        _verify_single_question(q, img_record, db)
        created_qs.append(_serialize_question(q, db))

    db.commit()
    db.refresh(img_record)
    return {
        "image": _serialize_image(img_record, db),
        "analysis": analysis,
        "questions": created_qs,
        "note": "Uploaded image candidate answers are marked pending manual review until verified by a human.",
    }


@router.post("/generate-questions", response_model=List[QuestionOut])
def generate_questions(payload: GenerateQuestionsRequest, db: Session = Depends(get_db)):
    img_record = db.query(ImageRecord).filter(ImageRecord.id == payload.image_id).first()
    if not img_record:
        raise HTTPException(status_code=404, detail=f"Image '{payload.image_id}' not found.")

    if img_record.source_mode == "uploaded":
        # Delegate to AI analysis if user requests question generation for an uploaded image
        provider = ProviderRegistry.get("gemini")
        if not provider.is_configured():
            raise HTTPException(status_code=400, detail=provider.configuration_message())
        try:
            analysis = provider.analyze_uploaded_image(
                image_path=img_record.file_path,
                category_hint=img_record.category,
                num_questions=payload.count,
            )
            img_record.ai_summary = analysis
            out: List[QuestionOut] = []
            for cq in analysis.get("candidate_questions", []):
                q = Question(
                    id=new_question_id(),
                    image_id=img_record.id,
                    category=img_record.category,
                    question_text=cq.get("question_text", ""),
                    expected_answer=str(cq.get("proposed_answer", "")),
                    difficulty=cq.get("difficulty", payload.difficulty or img_record.difficulty)
                    if cq.get("difficulty") in ("easy", "medium", "hard")
                    else (payload.difficulty or img_record.difficulty),
                    reasoning_type=cq.get("reasoning_type", "value_extraction"),
                    verification_spec=None,
                    source_type="ai_uploaded",
                )
                db.add(q)
                db.flush()
                _verify_single_question(q, img_record, db)
                out.append(_serialize_question(q, db))
            db.commit()
            return out
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"AI question generation failed: {exc}")

    try:
        q_dicts = question_generator.generate_for_image(
            image=img_record,
            dataset=img_record.source_dataset,
            count=payload.count,
            difficulty=payload.difficulty,
            include_all_reasoning_types=payload.include_all_reasoning_types,
        )
    except NotImplementedError as exc:
        raise HTTPException(status_code=501, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    created: List[Question] = []
    for qd in q_dicts:
        q_obj = Question(**qd, source_type="structured_synthetic")
        db.add(q_obj)
        db.flush()
        if payload.auto_verify:
            _verify_single_question(q_obj, img_record, db)
        created.append(q_obj)

    db.commit()
    return [_serialize_question(q, db) for q in created]


@router.get("/questions/{image_id}", response_model=List[QuestionOut])
def get_questions_for_image(image_id: str, db: Session = Depends(get_db)):
    if image_id == "all":
        questions = db.query(Question).order_by(desc(Question.created_at)).all()
    else:
        img = db.query(ImageRecord).filter(ImageRecord.id == image_id).first()
        if not img:
            raise HTTPException(status_code=404, detail=f"Image '{image_id}' not found.")
        questions = (
            db.query(Question)
            .filter(Question.image_id == image_id)
            .order_by(Question.created_at)
            .all()
        )
    return [_serialize_question(q, db) for q in questions]


@router.post("/questions/manual", response_model=QuestionOut)
def create_manual_question(payload: ManualQuestionRequest, db: Session = Depends(get_db)):
    img = db.query(ImageRecord).filter(ImageRecord.id == payload.image_id).first()
    if not img:
        raise HTTPException(status_code=404, detail=f"Image '{payload.image_id}' not found.")

    q_obj = Question(
        id=new_question_id(),
        image_id=img.id,
        category=img.category,
        question_text=payload.question_text.strip(),
        expected_answer=payload.expected_answer.strip(),
        difficulty=payload.difficulty,
        reasoning_type=payload.reasoning_type,
        verification_spec=None,
        source_type="manual_user",
    )
    db.add(q_obj)
    db.flush()

    gt = GroundTruthAnswer(
        question_id=q_obj.id,
        reference_answer=payload.expected_answer.strip(),
        answer_type="text",
        is_verified=payload.verify_immediately,
        verification_source="manual_review" if payload.verify_immediately else "unverified",
    )
    db.add(gt)
    db.flush()

    ver = VerificationRecord(
        question_id=q_obj.id,
        ground_truth_id=gt.id,
        reference_answer=payload.expected_answer.strip(),
        verification_result=payload.verify_immediately,
        validation_status="manually_verified" if payload.verify_immediately else "pending_manual_review",
        explanation=(
            "Created manually by user and marked verified."
            if payload.verify_immediately
            else "Created manually by user; pending human verification review."
        ),
        verified_by="manual_reviewer" if payload.verify_immediately else "pending_human_review",
    )
    db.add(ver)
    db.commit()
    db.refresh(q_obj)
    return _serialize_question(q_obj, db)


@router.post("/check-answer")
def check_submitted_answer(payload: CheckAnswerRequest, db: Session = Depends(get_db)):
    q = db.query(Question).filter(Question.id == payload.question_id).first()
    if not q:
        raise HTTPException(status_code=404, detail=f"Question '{payload.question_id}' not found.")
    gt = q.ground_truth
    ref_ans = gt.reference_answer if gt else q.expected_answer
    ans_type = gt.answer_type if gt else "text"
    comp = compare_answers(
        reference_answer=ref_ans,
        model_answer=payload.submitted_answer,
        answer_type=ans_type,
    )
    return {
        "question_id": q.id,
        "reference_answer": ref_ans,
        "is_ground_truth_verified": bool(gt and gt.is_verified),
        "submitted_answer": payload.submitted_answer,
        "is_exact_match": comp.is_exact_match,
        "is_numerical_match": comp.is_numerical_match,
        "is_correct": comp.is_correct,
        "accuracy_score": comp.accuracy_score,
        "explanation": comp.explanation,
        "error_analysis": comp.error_analysis,
    }


@router.post("/verify-answers", response_model=List[QuestionOut])
def verify_answers(payload: VerifyAnswersRequest, db: Session = Depends(get_db)):
    query = db.query(Question)
    if payload.question_ids:
        query = query.filter(Question.id.in_(payload.question_ids))
    elif payload.image_id:
        query = query.filter(Question.image_id == payload.image_id)
    else:
        raise HTTPException(status_code=400, detail="Provide either image_id or question_ids.")

    questions = query.all()
    if not questions:
        raise HTTPException(status_code=404, detail="No matching questions found to verify.")

    manual_reviews = payload.manual_reviews or {}
    for q in questions:
        if q.id in manual_reviews:
            reviewed_ans = str(manual_reviews[q.id]).strip()
            gt = db.query(GroundTruthAnswer).filter(GroundTruthAnswer.question_id == q.id).first()
            if gt is None:
                gt = GroundTruthAnswer(
                    question_id=q.id,
                    reference_answer=reviewed_ans,
                    answer_type="text",
                    is_verified=True,
                    verification_source="manual_review",
                )
                db.add(gt)
                db.flush()
            else:
                gt.reference_answer = reviewed_ans
                gt.is_verified = True
                gt.verification_source = "manual_review"

            ver = VerificationRecord(
                question_id=q.id,
                ground_truth_id=gt.id,
                reference_answer=reviewed_ans,
                verification_result=True,
                validation_status="manually_verified",
                explanation="Reference answer reviewed and approved by human reviewer.",
                verified_by="manual_reviewer",
            )
            db.add(ver)
        else:
            _verify_single_question(q, q.image, db)

    db.commit()
    return [_serialize_question(q, db) for q in questions]


@router.post("/manual-verify-answer", response_model=QuestionOut)
def manual_verify_answer(payload: ManualReviewRequest, db: Session = Depends(get_db)):
    q = db.query(Question).filter(Question.id == payload.question_id).first()
    if not q:
        raise HTTPException(status_code=404, detail=f"Question '{payload.question_id}' not found.")

    ref_ans = payload.reference_answer.strip()
    gt = db.query(GroundTruthAnswer).filter(GroundTruthAnswer.question_id == q.id).first()
    if gt is None:
        gt = GroundTruthAnswer(
            question_id=q.id,
            reference_answer=ref_ans,
            answer_type="text",
            is_verified=payload.approve,
            verification_source="manual_review" if payload.approve else "unverified",
        )
        db.add(gt)
        db.flush()
    else:
        gt.reference_answer = ref_ans
        gt.is_verified = payload.approve
        gt.verification_source = "manual_review" if payload.approve else "unverified"

    ver = VerificationRecord(
        question_id=q.id,
        ground_truth_id=gt.id,
        reference_answer=ref_ans,
        verification_result=payload.approve,
        validation_status="manually_verified" if payload.approve else "pending_manual_review",
        explanation=payload.notes or "Reference answer updated via manual verification review.",
        verified_by="manual_reviewer",
    )
    db.add(ver)
    db.commit()
    db.refresh(q)
    return _serialize_question(q, db)


@router.post("/evaluate-model", response_model=EvaluationMetricsSummary)
def evaluate_model(payload: EvaluateModelRequest, db: Session = Depends(get_db)):
    img = db.query(ImageRecord).filter(ImageRecord.id == payload.image_id).first()
    if not img:
        raise HTTPException(status_code=404, detail=f"Image '{payload.image_id}' not found.")

    try:
        provider = ProviderRegistry.get(payload.provider)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if not provider.is_configured():
        raise HTTPException(status_code=400, detail=provider.configuration_message())

    q_query = db.query(Question).filter(Question.image_id == payload.image_id)
    if payload.question_ids:
        q_query = q_query.filter(Question.id.in_(payload.question_ids))
    questions = q_query.order_by(Question.created_at).all()

    if not questions:
        raise HTTPException(status_code=404, detail="No questions found for this image.")

    run_id = ModelEvaluator.new_run_id()
    default_model_for_prov = (
        provider.available_models[0]
        if getattr(provider, "is_simulated", False) and provider.available_models
        else settings.default_gemini_model
    )
    chosen_model = payload.model_name or default_model_for_prov
    eval_outputs: List[EvaluationResultOut] = []
    metric_rows: List[Dict[str, Any]] = []

    for q in questions:
        gt = q.ground_truth
        if gt is None or (not gt.is_verified and not payload.allow_unverified):
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Question '{q.id}' does not have a verified ground-truth answer yet. "
                    "Please run Answer Verification (or manual review for uploaded images) first."
                ),
            )

        if getattr(provider, "is_simulated", False):
            query_res = provider.answer_visual_question(
                image_path=img.file_path,
                question_text=q.question_text,
                model_name=chosen_model,
                reference_hint=gt.reference_answer,
            )
        else:
            query_res = provider.answer_visual_question(
                image_path=img.file_path,
                question_text=q.question_text,
                model_name=chosen_model,
            )

        resp_record = AIModelResponse(
            question_id=q.id,
            image_id=img.id,
            provider=query_res.provider,
            model_name=query_res.model_name,
            raw_response=query_res.raw_response,
            extracted_answer=query_res.extracted_answer,
            latency_ms=query_res.latency_ms,
            status=query_res.status,
            error_message=query_res.error_message,
        )
        db.add(resp_record)
        db.flush()

        comp = compare_answers(
            reference_answer=gt.reference_answer,
            model_answer=query_res.extracted_answer,
            answer_type=gt.answer_type,
            inference_error=query_res.error_message if query_res.status == "error" else None,
        )

        eval_record = EvaluationResult(
            evaluation_run_id=run_id,
            image_id=img.id,
            question_id=q.id,
            model_response_id=resp_record.id,
            provider=query_res.provider,
            model_name=query_res.model_name,
            reference_answer=gt.reference_answer,
            model_answer=query_res.extracted_answer or (query_res.error_message or ""),
            is_exact_match=comp.is_exact_match,
            is_numerical_match=comp.is_numerical_match,
            is_correct=comp.is_correct,
            accuracy_score=comp.accuracy_score,
            explanation=comp.explanation,
            error_analysis=comp.error_analysis,
        )
        db.add(eval_record)
        db.flush()

        out_item = EvaluationResultOut(
            id=eval_record.id,
            evaluation_run_id=run_id,
            image_id=img.id,
            image_url=_image_url_for(img),
            image_title=img.title,
            category=img.category,
            difficulty=q.difficulty,
            reasoning_type=q.reasoning_type,
            question_id=q.id,
            question_text=q.question_text,
            provider=eval_record.provider,
            model_name=eval_record.model_name,
            reference_answer=eval_record.reference_answer,
            model_answer=eval_record.model_answer,
            is_exact_match=eval_record.is_exact_match,
            is_numerical_match=eval_record.is_numerical_match,
            is_correct=eval_record.is_correct,
            accuracy_score=eval_record.accuracy_score,
            explanation=eval_record.explanation,
            error_analysis=eval_record.error_analysis,
            latency_ms=resp_record.latency_ms,
            created_at=eval_record.created_at or datetime.now(timezone.utc),
        )
        eval_outputs.append(out_item)
        metric_rows.append(out_item.model_dump())

    db.commit()
    agg = ModelEvaluator.aggregate_metrics(metric_rows)
    return EvaluationMetricsSummary(
        evaluation_run_id=run_id,
        provider=payload.provider,
        model_name=chosen_model,
        results=eval_outputs,
        **agg,
    )


def _fetch_evaluation_rows(
    db: Session,
    image_id: Optional[str] = None,
    category: Optional[str] = None,
    model_name: Optional[str] = None,
    run_id: Optional[str] = None,
) -> List[EvaluationResultOut]:
    rows = db.query(EvaluationResult).order_by(desc(EvaluationResult.created_at), desc(EvaluationResult.id)).all()
    results: List[EvaluationResultOut] = []
    for er in rows:
        if image_id and er.image_id != image_id:
            continue
        if model_name and er.model_name != model_name:
            continue
        if run_id and er.evaluation_run_id != run_id:
            continue
        img = er.image
        q = er.question
        if category and category != "all" and (not img or img.category != category):
            continue
        resp = er.model_response
        results.append(
            EvaluationResultOut(
                id=er.id,
                evaluation_run_id=er.evaluation_run_id,
                image_id=er.image_id,
                image_url=_image_url_for(img) if img else None,
                image_title=img.title if img else None,
                category=img.category if img else None,
                difficulty=q.difficulty if q else None,
                reasoning_type=q.reasoning_type if q else None,
                question_id=er.question_id,
                question_text=q.question_text if q else None,
                provider=er.provider,
                model_name=er.model_name,
                reference_answer=er.reference_answer,
                model_answer=er.model_answer,
                is_exact_match=er.is_exact_match,
                is_numerical_match=er.is_numerical_match,
                is_correct=er.is_correct,
                accuracy_score=er.accuracy_score,
                explanation=er.explanation,
                error_analysis=er.error_analysis,
                latency_ms=resp.latency_ms if resp else None,
                created_at=er.created_at,
            )
        )
    return results


@router.get("/evaluation-results")
def get_evaluation_results(
    image_id: Optional[str] = None,
    category: Optional[str] = None,
    model_name: Optional[str] = None,
    run_id: Optional[str] = None,
    db: Session = Depends(get_db),
):
    items = _fetch_evaluation_rows(db, image_id=image_id, category=category, model_name=model_name, run_id=run_id)
    agg = ModelEvaluator.aggregate_metrics([item.model_dump() for item in items])
    return {
        "summary": agg,
        "results": items,
    }


@router.get("/dashboard-stats", response_model=DashboardStatsOut)
def get_dashboard_stats(db: Session = Depends(get_db)):
    total_images = db.query(func.count(ImageRecord.id)).scalar() or 0
    synthetic_images = (
        db.query(func.count(ImageRecord.id))
        .filter(ImageRecord.source_mode == "synthetic")
        .scalar()
        or 0
    )
    uploaded_images = total_images - synthetic_images
    total_questions = db.query(func.count(Question.id)).scalar() or 0
    verified_answers = (
        db.query(func.count(GroundTruthAnswer.id))
        .filter(GroundTruthAnswer.is_verified.is_(True))
        .scalar()
        or 0
    )
    pending_verification = max(total_questions - verified_answers, 0)
    completed_evaluations = db.query(func.count(EvaluationResult.id)).scalar() or 0

    eval_items = _fetch_evaluation_rows(db)
    agg = ModelEvaluator.aggregate_metrics([e.model_dump() for e in eval_items])
    overall_acc = agg["overall_accuracy"] if completed_evaluations > 0 else None
    exact_acc = agg["exact_match_accuracy"] if completed_evaluations > 0 else None
    num_acc = agg["numerical_accuracy"] if completed_evaluations > 0 else None

    cat_rows = (
        db.query(ImageRecord.category, func.count(ImageRecord.id))
        .group_by(ImageRecord.category)
        .all()
    )
    category_distribution = [{"category": c, "count": cnt} for c, cnt in cat_rows]

    diff_rows = (
        db.query(Question.difficulty, func.count(Question.id))
        .group_by(Question.difficulty)
        .all()
    )
    difficulty_distribution = [{"difficulty": d, "count": cnt} for d, cnt in diff_rows]

    reason_rows = (
        db.query(Question.reasoning_type, func.count(Question.id))
        .group_by(Question.reasoning_type)
        .all()
    )
    reasoning_distribution = [{"reasoning_type": r, "count": cnt} for r, cnt in reason_rows]

    accuracy_by_category = [
        {"category": k, "accuracy": v} for k, v in agg["category_accuracy"].items()
    ]
    accuracy_by_difficulty = [
        {"difficulty": k, "accuracy": v} for k, v in agg["difficulty_accuracy"].items()
    ]
    accuracy_by_reasoning = [
        {"reasoning_type": k, "accuracy": v} for k, v in agg["reasoning_accuracy"].items()
    ]

    model_buckets: Dict[str, List[EvaluationResultOut]] = {}
    for item in eval_items:
        model_buckets.setdefault(item.model_name, []).append(item)
    model_comparison = []
    for m_name, m_items in model_buckets.items():
        m_correct = sum(1 for x in m_items if x.is_correct)
        m_exact = sum(1 for x in m_items if x.is_exact_match)
        model_comparison.append(
            {
                "model_name": m_name,
                "provider": m_items[0].provider,
                "total": len(m_items),
                "correct": m_correct,
                "incorrect": len(m_items) - m_correct,
                "accuracy": round(m_correct / len(m_items) * 100.0, 2),
                "exact_match_accuracy": round(m_exact / len(m_items) * 100.0, 2),
            }
        )

    strengths_weaknesses: Dict[str, Any] = {"strengths": [], "weaknesses": []}
    if accuracy_by_category or accuracy_by_reasoning:
        sorted_cats = sorted(accuracy_by_category, key=lambda x: x["accuracy"], reverse=True)
        sorted_reas = sorted(accuracy_by_reasoning, key=lambda x: x["accuracy"], reverse=True)
        strengths_weaknesses = {
            "best_category": sorted_cats[0] if sorted_cats else None,
            "weakest_category": sorted_cats[-1] if sorted_cats else None,
            "best_reasoning": sorted_reas[0] if sorted_reas else None,
            "weakest_reasoning": sorted_reas[-1] if sorted_reas else None,
            "strengths": [
                f"{c['category'].replace('_', ' ').title()}: {c['accuracy']}%"
                for c in sorted_cats
                if c["accuracy"] >= 75.0
            ]
            + [
                f"{r['reasoning_type'].replace('_', ' ').title()}: {r['accuracy']}%"
                for r in sorted_reas
                if r["accuracy"] >= 75.0
            ],
            "weaknesses": [
                f"{c['category'].replace('_', ' ').title()}: {c['accuracy']}%"
                for c in sorted_cats
                if c["accuracy"] < 75.0
            ]
            + [
                f"{r['reasoning_type'].replace('_', ' ').title()}: {r['accuracy']}%"
                for r in sorted_reas
                if r["accuracy"] < 75.0
            ],
        }

    # Recent activities built from real DB records
    activities: List[Dict[str, Any]] = []
    for img in db.query(ImageRecord).order_by(desc(ImageRecord.created_at)).limit(5).all():
        activities.append(
            {
                "type": "image_upload" if img.source_mode == "uploaded" else "image_generated",
                "title": f"{'Uploaded' if img.source_mode == 'uploaded' else 'Generated'} {img.category.replace('_', ' ')}: {img.title}",
                "entity_id": img.id,
                "timestamp": img.created_at.isoformat(),
            }
        )
    for ev in db.query(EvaluationResult).order_by(desc(EvaluationResult.created_at)).limit(5).all():
        activities.append(
            {
                "type": "evaluation",
                "title": f"Evaluated {ev.model_name} on {ev.question_id} ({'PASS' if ev.is_correct else 'FAIL'})",
                "entity_id": ev.evaluation_run_id,
                "timestamp": ev.created_at.isoformat(),
            }
        )
    activities.sort(key=lambda x: x["timestamp"], reverse=True)

    return DashboardStatsOut(
        total_images=total_images,
        synthetic_images=synthetic_images,
        uploaded_images=uploaded_images,
        total_questions=total_questions,
        verified_answers=verified_answers,
        pending_verification=pending_verification,
        completed_evaluations=completed_evaluations,
        evaluated_models_count=len(model_buckets),
        overall_model_accuracy=overall_acc,
        exact_match_accuracy=exact_acc,
        numerical_accuracy=num_acc,
        category_distribution=category_distribution,
        difficulty_distribution=difficulty_distribution,
        reasoning_distribution=reasoning_distribution,
        accuracy_by_category=accuracy_by_category,
        accuracy_by_difficulty=accuracy_by_difficulty,
        accuracy_by_reasoning=accuracy_by_reasoning,
        model_comparison=model_comparison,
        strengths_weaknesses=strengths_weaknesses,
        recent_activities=activities[:10],
    )


@router.get("/export-report")
def export_report(
    format: str = Query(default="csv", pattern="^(csv|pdf)$"),
    image_id: Optional[str] = None,
    category: Optional[str] = None,
    model_name: Optional[str] = None,
    db: Session = Depends(get_db),
):
    items = _fetch_evaluation_rows(db, image_id=image_id, category=category, model_name=model_name)
    dict_rows = [item.model_dump() for item in items]
    for r in dict_rows:
        if isinstance(r.get("created_at"), datetime):
            r["created_at"] = r["created_at"].isoformat()

    if format == "csv":
        csv_content = generate_csv_report(dict_rows)
        return Response(
            content=csv_content,
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=visual_task_factory_report.csv"},
        )

    agg = ModelEvaluator.aggregate_metrics(dict_rows)
    pdf_bytes = generate_pdf_report(dict_rows, agg)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=visual_task_factory_report.pdf"},
    )


@router.get("/providers", response_model=List[ProviderStatusOut])
def list_providers():
    out: List[ProviderStatusOut] = []
    for name in ProviderRegistry.list_providers():
        prov = ProviderRegistry.get(name)
        def_model = (
            settings.default_gemini_model
            if prov.provider_name == "gemini"
            else (prov.available_models[0] if prov.available_models else "")
        )
        out.append(
            ProviderStatusOut(
                provider=prov.provider_name,
                configured=prov.is_configured(),
                is_simulated=getattr(prov, "is_simulated", False),
                default_model=def_model,
                available_models=prov.available_models,
                message=prov.configuration_message(),
                numerical_tolerance_pct=settings.numerical_tolerance_pct,
            )
        )
    return out


@router.get("/settings/provider", response_model=ProviderStatusOut)
def get_provider_status(provider: str = "gemini"):
    prov = ProviderRegistry.get(provider)
    def_model = (
        settings.default_gemini_model
        if prov.provider_name == "gemini"
        else (prov.available_models[0] if prov.available_models else "")
    )
    return ProviderStatusOut(
        provider=prov.provider_name,
        configured=prov.is_configured(),
        is_simulated=getattr(prov, "is_simulated", False),
        default_model=def_model,
        available_models=prov.available_models,
        message=prov.configuration_message(),
        numerical_tolerance_pct=settings.numerical_tolerance_pct,
    )


@router.post("/settings/provider", response_model=ProviderStatusOut)
def update_provider_settings(payload: SettingsUpdateRequest):
    prov = ProviderRegistry.get("gemini")
    if hasattr(prov, "update_config"):
        prov.update_config(
            api_key=payload.gemini_api_key,
            default_model=payload.default_gemini_model,
        )
    if payload.default_gemini_model:
        settings.default_gemini_model = payload.default_gemini_model
    if payload.numerical_tolerance_pct is not None:
        settings.numerical_tolerance_pct = payload.numerical_tolerance_pct

    return ProviderStatusOut(
        provider=prov.provider_name,
        configured=prov.is_configured(),
        is_simulated=getattr(prov, "is_simulated", False),
        default_model=settings.default_gemini_model,
        available_models=prov.available_models,
        message=prov.configuration_message(),
        numerical_tolerance_pct=settings.numerical_tolerance_pct,
    )
