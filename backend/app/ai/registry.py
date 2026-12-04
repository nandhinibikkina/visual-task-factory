"""Registry for AI Vision providers."""
from __future__ import annotations

from typing import Dict, List

from app.ai.base import VisionModelProvider
from app.ai.demo_provider import DemoMockVisionProvider
from app.ai.gemini_provider import GeminiVisionProvider
from app.config import settings


class ProviderRegistry:
    _providers: Dict[str, VisionModelProvider] = {
        "gemini": GeminiVisionProvider(
            api_key=settings.gemini_api_key,
            default_model=settings.default_gemini_model,
        ),
        "demo_mock": DemoMockVisionProvider(),
    }

    @classmethod
    def get(cls, provider_name: str = "gemini") -> VisionModelProvider:
        key = provider_name.lower().strip()
        if key not in cls._providers:
            raise ValueError(
                f"AI provider '{provider_name}' is not registered. Available: {list(cls._providers.keys())}"
            )
        return cls._providers[key]

    @classmethod
    def register(cls, provider: VisionModelProvider) -> None:
        cls._providers[provider.provider_name.lower()] = provider

    @classmethod
    def list_providers(cls) -> List[str]:
        return list(cls._providers.keys())
