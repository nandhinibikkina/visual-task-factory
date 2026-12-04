"""Evaluation comparison logic and metrics aggregator."""
from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from app.config import settings


def _normalize_text(text: str) -> str:
    cleaned = text.strip().lower()
    cleaned = re.sub(r"\s+", " ", cleaned)
    cleaned = cleaned.strip(".,;:!?'\"")
    return cleaned


def _extract_number(text: str) -> Optional[float]:
    cleaned = text.replace(",", "").strip()
    # Remove currency symbols and percentage signs for numeric comparison
    cleaned = re.sub(r"[$€£%]", "", cleaned).strip()
    match = re.search(r"-?\d+(?:\.\d+)?", cleaned)
    if not match:
        return None
    try:
        return float(match.group(0))
    except ValueError:
        return None


@dataclass
class ComparisonOutcome:
    is_exact_match: bool
    is_numerical_match: Optional[bool]
    is_correct: bool
    accuracy_score: float
    explanation: str
    error_analysis: Optional[str]


def compare_answers(
    reference_answer: str,
    model_answer: str,
    answer_type: str = "text",
    tolerance_pct: Optional[float] = None,
    inference_error: Optional[str] = None,
) -> ComparisonOutcome:
    tol = tolerance_pct if tolerance_pct is not None else settings.numerical_tolerance_pct

    if inference_error:
        return ComparisonOutcome(
            is_exact_match=False,
            is_numerical_match=False if answer_type in ("numeric", "percentage") else None,
            is_correct=False,
            accuracy_score=0.0,
            explanation="Model failed to return a valid response.",
            error_analysis=f"Inference Error: {inference_error}",
        )

    if not model_answer or not model_answer.strip():
        return ComparisonOutcome(
            is_exact_match=False,
            is_numerical_match=False if answer_type in ("numeric", "percentage") else None,
            is_correct=False,
            accuracy_score=0.0,
            explanation="Model returned an empty answer.",
            error_analysis="Empty Response: Model did not output an extractable answer.",
        )

    ref_norm = _normalize_text(reference_answer)
    mod_norm = _normalize_text(model_answer)
    exact_match = ref_norm == mod_norm

    ref_num = _extract_number(reference_answer)
    mod_num = _extract_number(model_answer)
    is_numeric_question = answer_type in ("numeric", "percentage") or (ref_num is not None and re.fullmatch(r"[\d\s.,$€£%+-]+", reference_answer.strip()) is not None)

    num_match: Optional[bool] = None
    if is_numeric_question and ref_num is not None:
        if mod_num is None:
            num_match = False
        else:
            if ref_num == 0:
                num_match = abs(mod_num) <= 1e-6
            else:
                rel_err_pct = abs(mod_num - ref_num) / abs(ref_num) * 100.0
                num_match = rel_err_pct <= tol

    if exact_match:
        return ComparisonOutcome(
            is_exact_match=True,
            is_numerical_match=True if is_numeric_question else None,
            is_correct=True,
            accuracy_score=100.0,
            explanation=f"Exact match: '{model_answer}' matches verified ground truth '{reference_answer}'.",
            error_analysis=None,
        )

    if num_match is True:
        return ComparisonOutcome(
            is_exact_match=False,
            is_numerical_match=True,
            is_correct=True,
            accuracy_score=100.0,
            explanation=(
                f"Numerical match within {tol:.1f}% tolerance: model answered '{model_answer}' "
                f"(parsed {mod_num}), verified reference is '{reference_answer}' (parsed {ref_num})."
            ),
            error_analysis=f"Formatting difference only (not exact string match): '{model_answer}' vs '{reference_answer}'.",
        )

    # Mismatch error analysis
    if is_numeric_question and ref_num is not None:
        if mod_num is None:
            err_msg = f"Extraction/Format Mismatch: Expected numeric value '{reference_answer}', got non-numeric '{model_answer}'."
        else:
            abs_diff = mod_num - ref_num
            rel_pct = (abs(abs_diff) / abs(ref_num) * 100.0) if ref_num != 0 else float("inf")
            err_msg = (
                f"Numerical Error: Model predicted {mod_num} vs verified {ref_num} "
                f"(delta={abs_diff:+.2f}, relative error={rel_pct:.2f}% > {tol:.1f}% tolerance)."
            )
    else:
        err_msg = f"Semantic/Label Mismatch: Expected '{reference_answer}', but model predicted '{model_answer}'."

    return ComparisonOutcome(
        is_exact_match=False,
        is_numerical_match=num_match,
        is_correct=False,
        accuracy_score=0.0,
        explanation=f"Incorrect answer compared against verified ground truth '{reference_answer}'.",
        error_analysis=err_msg,
    )


class ModelEvaluator:
    @staticmethod
    def new_run_id() -> str:
        return f"eval_{uuid.uuid4().hex[:10]}"

    @staticmethod
    def aggregate_metrics(records: List[Dict]) -> Dict:
        total = len(records)
        if total == 0:
            return {
                "total_questions": 0,
                "correct_count": 0,
                "exact_match_accuracy": 0.0,
                "numerical_accuracy": None,
                "overall_accuracy": 0.0,
                "category_accuracy": {},
                "difficulty_accuracy": {},
                "reasoning_accuracy": {},
            }

        correct_count = sum(1 for r in records if r["is_correct"])
        exact_count = sum(1 for r in records if r["is_exact_match"])
        numeric_items = [r for r in records if r["is_numerical_match"] is not None]
        num_acc = (
            round(sum(1 for r in numeric_items if r["is_numerical_match"]) / len(numeric_items) * 100.0, 2)
            if numeric_items
            else None
        )

        def _group_acc(key: str) -> Dict[str, float]:
            buckets: Dict[str, List[bool]] = {}
            for r in records:
                val = r.get(key) or "unknown"
                buckets.setdefault(val, []).append(bool(r["is_correct"]))
            return {
                k: round(sum(1 for x in v if x) / len(v) * 100.0, 2)
                for k, v in buckets.items()
            }

        return {
            "total_questions": total,
            "correct_count": correct_count,
            "exact_match_accuracy": round(exact_count / total * 100.0, 2),
            "numerical_accuracy": num_acc,
            "overall_accuracy": round(correct_count / total * 100.0, 2),
            "category_accuracy": _group_acc("category"),
            "difficulty_accuracy": _group_acc("difficulty"),
            "reasoning_accuracy": _group_acc("reasoning_type"),
        }
