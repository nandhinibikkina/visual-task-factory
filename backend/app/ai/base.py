"""Abstract base class for pluggable AI Vision Model providers."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, List, Optional


class ProviderNotConfiguredError(RuntimeError):
    """Raised when an AI provider lacks required credentials or configuration."""


@dataclass
class VisionQueryResult:
    provider: str
    model_name: str
    raw_response: str
    extracted_answer: str
    latency_ms: float
    status: str = "success"
    error_message: Optional[str] = None


class VisionModelProvider(ABC):
    provider_name: str = ""
    available_models: List[str] = []
    is_simulated: bool = False

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True if API credentials are configured."""

    @abstractmethod
    def configuration_message(self) -> str:
        """Human-readable configuration status or instructions."""

    @abstractmethod
    def answer_visual_question(
        self,
        image_path: str,
        question_text: str,
        model_name: Optional[str] = None,
    ) -> VisionQueryResult:
        """Run VQA inference on an image and question."""

    @abstractmethod
    def analyze_uploaded_image(
        self,
        image_path: str,
        category_hint: str,
        num_questions: int = 4,
        model_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Analyze a user-uploaded image and propose summary + candidate questions."""
