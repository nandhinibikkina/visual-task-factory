"""SQLAlchemy ORM models for Visual Task Factory."""
from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ImageRecord(Base):
    __tablename__ = "images"

    id = Column(String(64), primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(512), nullable=False)
    category = Column(String(64), nullable=False, index=True)
    subtype = Column(String(64), nullable=False, default="standard")
    source_mode = Column(String(32), nullable=False, default="synthetic", index=True)
    difficulty = Column(String(32), nullable=False, default="medium", index=True)
    title = Column(String(255), nullable=False, default="")
    width = Column(Integer, nullable=False, default=0)
    height = Column(Integer, nullable=False, default=0)
    file_size_bytes = Column(Integer, nullable=False, default=0)
    ai_summary = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    source_dataset = relationship(
        "ImageSourceDataset",
        back_populates="image",
        uselist=False,
        cascade="all, delete-orphan",
    )
    questions = relationship(
        "Question",
        back_populates="image",
        cascade="all, delete-orphan",
    )
    model_responses = relationship(
        "AIModelResponse",
        back_populates="image",
        cascade="all, delete-orphan",
    )
    evaluation_results = relationship(
        "EvaluationResult",
        back_populates="image",
        cascade="all, delete-orphan",
    )


class ImageSourceDataset(Base):
    __tablename__ = "image_source_datasets"

    id = Column(Integer, primary_key=True, autoincrement=True)
    image_id = Column(String(64), ForeignKey("images.id", ondelete="CASCADE"), unique=True, nullable=False)
    category = Column(String(64), nullable=False)
    subtype = Column(String(64), nullable=False)
    structured_data = Column(JSON, nullable=False)
    metadata_json = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    image = relationship("ImageRecord", back_populates="source_dataset")


class Question(Base):
    __tablename__ = "questions"

    id = Column(String(64), primary_key=True, index=True)
    image_id = Column(String(64), ForeignKey("images.id", ondelete="CASCADE"), nullable=False, index=True)
    category = Column(String(64), nullable=False, index=True)
    question_text = Column(Text, nullable=False)
    expected_answer = Column(String(512), nullable=False)
    difficulty = Column(String(32), nullable=False, default="medium", index=True)
    reasoning_type = Column(String(64), nullable=False, index=True)
    verification_spec = Column(JSON, nullable=True)
    source_type = Column(String(32), nullable=False, default="structured_synthetic")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    image = relationship("ImageRecord", back_populates="questions")
    ground_truth = relationship(
        "GroundTruthAnswer",
        back_populates="question",
        uselist=False,
        cascade="all, delete-orphan",
    )
    verification_records = relationship(
        "VerificationRecord",
        back_populates="question",
        cascade="all, delete-orphan",
    )
    model_responses = relationship(
        "AIModelResponse",
        back_populates="question",
        cascade="all, delete-orphan",
    )
    evaluation_results = relationship(
        "EvaluationResult",
        back_populates="question",
        cascade="all, delete-orphan",
    )


class GroundTruthAnswer(Base):
    __tablename__ = "ground_truth_answers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    question_id = Column(String(64), ForeignKey("questions.id", ondelete="CASCADE"), unique=True, nullable=False)
    reference_answer = Column(String(512), nullable=False)
    answer_type = Column(String(32), nullable=False, default="text")
    unit = Column(String(64), nullable=True)
    is_verified = Column(Boolean, nullable=False, default=False, index=True)
    verification_source = Column(String(64), nullable=False, default="unverified")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    question = relationship("Question", back_populates="ground_truth")
    verification_records = relationship("VerificationRecord", back_populates="ground_truth")


class VerificationRecord(Base):
    __tablename__ = "verification_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    question_id = Column(String(64), ForeignKey("questions.id", ondelete="CASCADE"), nullable=False, index=True)
    ground_truth_id = Column(Integer, ForeignKey("ground_truth_answers.id", ondelete="SET NULL"), nullable=True)
    reference_answer = Column(String(512), nullable=False)
    verification_result = Column(Boolean, nullable=False, default=False)
    validation_status = Column(String(64), nullable=False, index=True)
    explanation = Column(Text, nullable=False)
    error_details = Column(Text, nullable=True)
    verified_by = Column(String(64), nullable=False, default="python_verification_engine_v1")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    question = relationship("Question", back_populates="verification_records")
    ground_truth = relationship("GroundTruthAnswer", back_populates="verification_records")


class AIModelResponse(Base):
    __tablename__ = "ai_model_responses"

    id = Column(Integer, primary_key=True, autoincrement=True)
    question_id = Column(String(64), ForeignKey("questions.id", ondelete="CASCADE"), nullable=False, index=True)
    image_id = Column(String(64), ForeignKey("images.id", ondelete="CASCADE"), nullable=False, index=True)
    provider = Column(String(64), nullable=False)
    model_name = Column(String(128), nullable=False)
    raw_response = Column(Text, nullable=False)
    extracted_answer = Column(String(512), nullable=False, default="")
    latency_ms = Column(Float, nullable=False, default=0.0)
    status = Column(String(32), nullable=False, default="success")
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    question = relationship("Question", back_populates="model_responses")
    image = relationship("ImageRecord", back_populates="model_responses")
    evaluation_result = relationship("EvaluationResult", back_populates="model_response", uselist=False)


class EvaluationResult(Base):
    __tablename__ = "evaluation_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    evaluation_run_id = Column(String(64), nullable=False, index=True)
    image_id = Column(String(64), ForeignKey("images.id", ondelete="CASCADE"), nullable=False, index=True)
    question_id = Column(String(64), ForeignKey("questions.id", ondelete="CASCADE"), nullable=False, index=True)
    model_response_id = Column(Integer, ForeignKey("ai_model_responses.id", ondelete="CASCADE"), nullable=False)
    provider = Column(String(64), nullable=False)
    model_name = Column(String(128), nullable=False)
    reference_answer = Column(String(512), nullable=False)
    model_answer = Column(String(512), nullable=False)
    is_exact_match = Column(Boolean, nullable=False, default=False)
    is_numerical_match = Column(Boolean, nullable=True)
    is_correct = Column(Boolean, nullable=False, default=False)
    accuracy_score = Column(Float, nullable=False, default=0.0)
    explanation = Column(Text, nullable=False, default="")
    error_analysis = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    image = relationship("ImageRecord", back_populates="evaluation_results")
    question = relationship("Question", back_populates="evaluation_results")
    model_response = relationship("AIModelResponse", back_populates="evaluation_result")
