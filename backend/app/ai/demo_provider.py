"""Clearly labelled local Demo/Mock Vision Simulator for offline testing without an API key."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from PIL import Image

from app.ai.base import VisionModelProvider, VisionQueryResult


class DemoMockVisionProvider(VisionModelProvider):
    """Deterministic local simulator explicitly flagged as simulated (never impersonates Gemini)."""

    provider_name = "demo_mock"
    is_simulated = True
    available_models: List[str] = ["demo-simulator-v1"]

    def is_configured(self) -> bool:
        return True

    def configuration_message(self) -> str:
        return (
            "Local Demo Simulator is active (SIMULATED RESPONSES ONLY — NOT A REAL AI MODEL). "
            "Use this mode only for offline pipeline verification."
        )

    def answer_visual_question(
        self,
        image_path: str,
        question_text: str,
        model_name: Optional[str] = None,
        reference_hint: Optional[str] = None,
    ) -> VisionQueryResult:
        chosen_model = model_name or "demo-simulator-v1"
        if not Path(image_path).exists():
            raise FileNotFoundError(f"Image file not found: {image_path}")

        # Deterministic simulation: ~75% accurate, ~25% realistic numeric/text perturbation
        digest = int(hashlib.sha256(f"{image_path}:{question_text}".encode()).hexdigest()[:8], 16)
        should_be_correct = (digest % 4) != 0

        if reference_hint:
            if should_be_correct:
                ans = reference_hint
                raw = f"[DEMO SIMULATOR - SIMULATED] Inspected visual task.\nAnswer: {ans}"
            else:
                num_match = re.search(r"-?\d+(?:\.\d+)?", reference_hint)
                if num_match:
                    val = float(num_match.group(0))
                    perturbed = round(val * 1.15 + 3, 2)
                    perturbed_str = str(int(perturbed)) if perturbed.is_integer() else f"{perturbed:.2f}"
                    ans = reference_hint.replace(num_match.group(0), perturbed_str, 1)
                else:
                    ans = f"Incorrect_{reference_hint[:12]}"
                raw = f"[DEMO SIMULATOR - SIMULATED] Simulated misreading error.\nAnswer: {ans}"
        else:
            ans = "Simulated Visual Observation"
            raw = f"[DEMO SIMULATOR - SIMULATED] No reference hint provided.\nAnswer: {ans}"

        return VisionQueryResult(
            provider=self.provider_name,
            model_name=f"{chosen_model} (SIMULATED)",
            raw_response=raw,
            extracted_answer=ans,
            latency_ms=12.5,
            status="success",
        )

    def analyze_uploaded_image(
        self,
        image_path: str,
        category_hint: str,
        num_questions: int = 4,
        model_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        with Image.open(image_path) as im:
            w, h = im.size
        return {
            "detected_category": category_hint,
            "title_or_topic": f"[SIMULATED ANALYSIS] Uploaded {category_hint.replace('_', ' ')} ({w}x{h}px)",
            "key_elements": ["Simulated visual region A", "Simulated visual region B"],
            "summary": (
                f"Local Demo Simulator placeholder inspection for uploaded {w}x{h}px image. "
                "Please review and edit candidate questions and reference answers manually."
            ),
            "candidate_questions": [
                {
                    "question_text": f"What is the primary title or subject shown in this {category_hint.replace('_', ' ')}?",
                    "proposed_answer": "NEEDS_HUMAN_REVIEW",
                    "difficulty": "easy",
                    "reasoning_type": "object_identification",
                },
                {
                    "question_text": "What is the largest or most prominent value/element displayed in the image?",
                    "proposed_answer": "NEEDS_HUMAN_REVIEW",
                    "difficulty": "medium",
                    "reasoning_type": "value_extraction",
                },
            ][:num_questions],
        }
