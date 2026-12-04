"""Pydantic schemas for request validation and API responses."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field

CategoryType = Literal["bar_chart", "pie_chart", "line_graph", "data_table", "flowchart"]
DifficultyType = Literal["easy", "medium", "hard"]
ReasoningType = Literal[
    "object_identification",
    "value_extraction",
    "comparison",
    "counting",
    "mathematical_reasoning",
    "relationship_understanding",
    "trend_analysis",
    "multi_step_reasoning",
]


class GenerateImagesRequest(BaseModel):
    category: CategoryType = "bar_chart"
    count: int = Field(default=1, ge=1, le=20)
    difficulty: DifficultyType = "medium"
    subtype: Optional[str] = None
    randomize: bool = True
    seed: Optional[int] = None
    auto_generate_questions: bool = False
    custom_data: Optional[Dict[str, Any]] = None


class ImageSourceDatasetOut(BaseModel):
    category: str
    subtype: str
    structured_data: Dict[str, Any]
    metadata_json: Optional[Dict[str, Any]] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ImageRecordOut(BaseModel):
    id: str
    filename: str
    image_url: str
    category: str
    subtype: str
    source_mode: str
    difficulty: str
    title: str
    width: int
    height: int
    file_size_bytes: int
    ai_summary: Optional[Dict[str, Any]] = None
    question_count: int = 0
    verified_count: int = 0
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ImageDetailOut(ImageRecordOut):
    source_dataset: Optional[ImageSourceDatasetOut] = None


class GenerateQuestionsRequest(BaseModel):
    image_id: str
    count: int = Field(default=5, ge=1, le=15)
    difficulty: Optional[DifficultyType] = None
    include_all_reasoning_types: bool = True
    auto_verify: bool = False


class GroundTruthOut(BaseModel):
    reference_answer: str
    answer_type: str
    unit: Optional[str] = None
    is_verified: bool
    verification_source: str
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class VerificationRecordOut(BaseModel):
    id: int
    question_id: str
    reference_answer: str
    verification_result: bool
    validation_status: str
    explanation: str
    error_details: Optional[str] = None
    verified_by: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class QuestionOut(BaseModel):
    id: str
    image_id: str
    category: str
    question_text: str
    expected_answer: str
    difficulty: str
    reasoning_type: str
    source_type: str
    verification_spec: Optional[Dict[str, Any]] = None
    ground_truth: Optional[GroundTruthOut] = None
    latest_verification: Optional[VerificationRecordOut] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class VerifyAnswersRequest(BaseModel):
    image_id: Optional[str] = None
    question_ids: Optional[List[str]] = None
    manual_reviews: Optional[Dict[str, str]] = None  # {question_id: reviewed_reference_answer}


class ManualReviewRequest(BaseModel):
    question_id: str
    reference_answer: str
    approve: bool = True
    notes: Optional[str] = None


class EvaluateModelRequest(BaseModel):
    image_id: str
    question_ids: Optional[List[str]] = None
    provider: str = "gemini"
    model_name: Optional[str] = None
    allow_unverified: bool = False


class EvaluationResultOut(BaseModel):
    id: int
    evaluation_run_id: str
    image_id: str
    image_url: Optional[str] = None
    image_title: Optional[str] = None
    category: Optional[str] = None
    difficulty: Optional[str] = None
    reasoning_type: Optional[str] = None
    question_id: str
    question_text: Optional[str] = None
    provider: str
    model_name: str
    reference_answer: str
    model_answer: str
    is_exact_match: bool
    is_numerical_match: Optional[bool] = None
    is_correct: bool
    accuracy_score: float
    explanation: str
    error_analysis: Optional[str] = None
    latency_ms: Optional[float] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class EvaluationMetricsSummary(BaseModel):
    evaluation_run_id: str
    provider: str
    model_name: str
    total_questions: int
    correct_count: int
    exact_match_accuracy: float
    numerical_accuracy: Optional[float] = None
    overall_accuracy: float
    category_accuracy: Dict[str, float]
    difficulty_accuracy: Dict[str, float]
    reasoning_accuracy: Dict[str, float]
    results: List[EvaluationResultOut]


class ManualQuestionRequest(BaseModel):
    image_id: str
    question_text: str = Field(min_length=3)
    expected_answer: str = Field(min_length=1)
    difficulty: DifficultyType = "medium"
    reasoning_type: ReasoningType = "value_extraction"
    verify_immediately: bool = False


class CheckAnswerRequest(BaseModel):
    question_id: str
    submitted_answer: str


class DashboardStatsOut(BaseModel):
    total_images: int
    synthetic_images: int
    uploaded_images: int
    total_questions: int
    verified_answers: int
    pending_verification: int
    completed_evaluations: int
    evaluated_models_count: int = 0
    overall_model_accuracy: Optional[float] = None
    exact_match_accuracy: Optional[float] = None
    numerical_accuracy: Optional[float] = None
    category_distribution: List[Dict[str, Any]]
    difficulty_distribution: List[Dict[str, Any]]
    reasoning_distribution: List[Dict[str, Any]]
    accuracy_by_category: List[Dict[str, Any]]
    accuracy_by_difficulty: List[Dict[str, Any]]
    accuracy_by_reasoning: List[Dict[str, Any]] = []
    model_comparison: List[Dict[str, Any]] = []
    strengths_weaknesses: Dict[str, Any] = {}
    recent_activities: List[Dict[str, Any]]


class SettingsUpdateRequest(BaseModel):
    gemini_api_key: Optional[str] = None
    default_gemini_model: Optional[str] = None
    numerical_tolerance_pct: Optional[float] = None


class ProviderStatusOut(BaseModel):
    provider: str
    configured: bool
    is_simulated: bool = False
    default_model: str
    available_models: List[str]
    message: str
    numerical_tolerance_pct: float
