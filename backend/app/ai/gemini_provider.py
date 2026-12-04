"""Google Gemini Vision provider using google-genai SDK with timeout and error classification."""
from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from PIL import Image

from app.ai.base import ProviderNotConfiguredError, VisionModelProvider, VisionQueryResult
from app.config import settings


def _extract_concise_answer(raw_text: str) -> str:
    text = raw_text.strip()
    match = re.search(r"(?:^|\n)\s*(?:final\s+)?answer\s*:\s*(.+)", text, flags=re.IGNORECASE)
    if match:
        candidate = match.group(1).strip()
        return candidate.splitlines()[0].strip().rstrip(".")
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if len(lines) == 1:
        return lines[0].rstrip(".")
    return lines[-1].rstrip(".") if lines else ""


def _classify_gemini_error(exc: Exception) -> str:
    msg = str(exc)
    lower = msg.lower()
    if "api_key_invalid" in lower or "api key not valid" in lower or "401" in lower or "403" in lower:
        return (
            "Invalid or unauthorized Google Gemini API key. "
            "Verify your GEMINI_API_KEY in Settings or .env."
        )
    if "timeout" in lower or "timed out" in lower or "deadline" in lower:
        return f"Gemini API request timed out after {settings.ai_timeout_seconds:.0f}s."
    if "429" in lower or "quota" in lower or "rate limit" in lower:
        return "Gemini API rate limit or quota exceeded. Please retry shortly."
    return msg


class GeminiVisionProvider(VisionModelProvider):
    provider_name = "gemini"
    is_simulated = False
    available_models: List[str] = [
        "gemini-2.5-flash",
        "gemini-2.5-pro",
        "gemini-2.0-flash",
    ]

    def __init__(self, api_key: Optional[str] = None, default_model: Optional[str] = None):
        self._api_key = (api_key if api_key is not None else settings.gemini_api_key).strip()
        self._default_model = default_model or settings.default_gemini_model

    def update_config(self, api_key: Optional[str] = None, default_model: Optional[str] = None) -> None:
        if api_key is not None:
            self._api_key = api_key.strip()
        if default_model is not None and default_model.strip():
            self._default_model = default_model.strip()

    def is_configured(self) -> bool:
        return bool(self._api_key and self._api_key != "your_gemini_api_key_here")

    def configuration_message(self) -> str:
        if self.is_configured():
            return f"Gemini API is configured (default model: {self._default_model}, timeout: {settings.ai_timeout_seconds:.0f}s)."
        return (
            "Google Gemini API key is not configured. Please set GEMINI_API_KEY in your .env file "
            "or configure it on the Settings page before running live AI model evaluations. "
            "(For local testing without an API key, you may explicitly select the Demo Simulator provider.)"
        )

    def _get_client(self):
        if not self.is_configured():
            raise ProviderNotConfiguredError(self.configuration_message())
        from google import genai
        try:
            from google.genai import types
            return genai.Client(
                api_key=self._api_key,
                http_options=types.HttpOptions(timeout=int(settings.ai_timeout_seconds * 1000)),
            )
        except Exception:
            return genai.Client(api_key=self._api_key)

    def answer_visual_question(
        self,
        image_path: str,
        question_text: str,
        model_name: Optional[str] = None,
    ) -> VisionQueryResult:
        chosen_model = model_name or self._default_model
        if not self.is_configured():
            raise ProviderNotConfiguredError(self.configuration_message())

        path = Path(image_path)
        if not path.exists():
            raise FileNotFoundError(f"Image file not found: {image_path}")

        prompt = (
            "You are being evaluated on a visual reasoning benchmark.\n"
            "Inspect the provided image carefully and answer the question accurately.\n"
            "Respond concisely. End your response with a line in the exact format:\n"
            "Answer: <exact concise answer>\n\n"
            f"Question: {question_text}"
        )

        start = time.perf_counter()
        try:
            client = self._get_client()
            with Image.open(path) as img:
                response = client.models.generate_content(
                    model=chosen_model,
                    contents=[img, prompt],
                )
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            raw_text = (getattr(response, "text", None) or "").strip()
            extracted = _extract_concise_answer(raw_text)
            return VisionQueryResult(
                provider=self.provider_name,
                model_name=chosen_model,
                raw_response=raw_text,
                extracted_answer=extracted,
                latency_ms=elapsed_ms,
                status="success",
            )
        except ProviderNotConfiguredError:
            raise
        except Exception as exc:
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            return VisionQueryResult(
                provider=self.provider_name,
                model_name=chosen_model,
                raw_response="",
                extracted_answer="",
                latency_ms=elapsed_ms,
                status="error",
                error_message=_classify_gemini_error(exc),
            )

    def analyze_uploaded_image(
        self,
        image_path: str,
        category_hint: str,
        num_questions: int = 4,
        model_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        chosen_model = model_name or self._default_model
        if not self.is_configured():
            raise ProviderNotConfiguredError(self.configuration_message())

        path = Path(image_path)
        if not path.exists():
            raise FileNotFoundError(f"Image file not found: {image_path}")

        prompt = (
            f"Analyze this user-uploaded visual image (category hint: {category_hint}).\n"
            f"Return ONLY valid JSON with the following structure:\n"
            "{\n"
            '  "detected_category": "bar_chart|pie_chart|line_graph|data_table|flowchart|other",\n'
            '  "title_or_topic": "concise description",\n'
            '  "key_elements": ["element 1", "element 2"],\n'
            '  "summary": "2-3 sentence summary of the visual content",\n'
            '  "candidate_questions": [\n'
            '    {\n'
            '      "question_text": "...",\n'
            '      "proposed_answer": "...",\n'
            '      "difficulty": "easy|medium|hard",\n'
            '      "reasoning_type": "object_identification|value_extraction|comparison|counting|mathematical_reasoning|relationship_understanding|trend_analysis|multi_step_reasoning"\n'
            '    }\n'
            "  ]\n"
            "}\n"
            f"Generate {num_questions} candidate questions grounded strictly in visible elements."
        )

        try:
            client = self._get_client()
            with Image.open(path) as img:
                response = client.models.generate_content(
                    model=chosen_model,
                    contents=[img, prompt],
                )
        except ProviderNotConfiguredError:
            raise
        except Exception as exc:
            raise RuntimeError(_classify_gemini_error(exc)) from exc

        raw_text = (getattr(response, "text", None) or "").strip()
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_text, flags=re.IGNORECASE | re.DOTALL).strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
            if match:
                return json.loads(match.group(0))
            raise ValueError(f"AI image analysis returned non-JSON response: {raw_text[:300]}")
