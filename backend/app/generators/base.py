"""Base abstractions, palettes, and shared Matplotlib rendering helpers."""
from __future__ import annotations

import os
import random
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

from app.config import settings


PALETTES: List[List[str]] = [
    ["#2563EB", "#10B981", "#F59E0B", "#EF4444", "#8B5CF6", "#06B6D4"],
    ["#0F766E", "#0284C7", "#7C3AED", "#DB2777", "#EA580C", "#65A30D"],
    ["#1D4ED8", "#3B82F6", "#60A5FA", "#F97316", "#14B8A6", "#A855F7"],
    ["#334155", "#0EA5E9", "#22C55E", "#EAB308", "#F43F5E", "#6366F1"],
    ["#4F46E5", "#EC4899", "#10B981", "#F59E0B", "#06B6D4", "#84CC16"],
]

DOMAIN_TOPICS: List[Dict[str, Any]] = [
    {
        "title_prefix": "Quarterly Regional Revenue",
        "x_label": "Quarter",
        "y_label": "Revenue ($K)",
        "unit": "$K",
        "labels": ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6"],
        "series_names": ["North America", "Europe", "Asia Pacific", "Latin America"],
    },
    {
        "title_prefix": "Product Line Units Sold",
        "x_label": "Product",
        "y_label": "Units Sold",
        "unit": "units",
        "labels": ["Alpha", "Beta", "Gamma", "Delta", "Epsilon", "Zeta", "Omega"],
        "series_names": ["Online Store", "Retail", "Enterprise", "Partner Channel"],
    },
    {
        "title_prefix": "Department Budget Allocation",
        "x_label": "Department",
        "y_label": "Budget ($K)",
        "unit": "$K",
        "labels": ["Engineering", "Marketing", "Sales", "Operations", "Support", "Research"],
        "series_names": ["FY 2024", "FY 2025", "FY 2026"],
    },
    {
        "title_prefix": "Monthly Active Users by Platform",
        "x_label": "Month",
        "y_label": "Users (Thousands)",
        "unit": "K users",
        "labels": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul"],
        "series_names": ["Web App", "iOS", "Android", "Desktop"],
    },
    {
        "title_prefix": "Cloud Compute Utilization",
        "x_label": "Cluster",
        "y_label": "Compute Hours",
        "unit": "hrs",
        "labels": ["US-East", "US-West", "EU-Central", "AP-South", "AP-East", "SA-East"],
        "series_names": ["GPU Nodes", "CPU Nodes", "TPU Pods"],
    },
    {
        "title_prefix": "Store Category Performance",
        "x_label": "Category",
        "y_label": "Sales ($K)",
        "unit": "$K",
        "labels": ["Electronics", "Apparel", "Home", "Books", "Sports", "Grocery"],
        "series_names": ["Store A", "Store B", "Store C"],
    },
]


@dataclass
class GeneratedImageArtifact:
    image_id: str
    filename: str
    file_path: str
    category: str
    subtype: str
    difficulty: str
    title: str
    width: int
    height: int
    file_size_bytes: int
    structured_data: Dict[str, Any]
    metadata_json: Dict[str, Any]


def new_image_id() -> str:
    return f"img_{uuid.uuid4().hex[:12]}"


def make_rng(randomize: bool = True, seed: Optional[int] = None) -> Tuple[random.Random, int]:
    if seed is not None:
        return random.Random(seed), seed
    actual_seed = random.randint(1000, 999999) if randomize else 42
    return random.Random(actual_seed), actual_seed


def save_figure_to_png(fig: plt.Figure, image_id: str, output_dir: Optional[Path] = None) -> Tuple[str, str, int, int, int]:
    target_dir = output_dir or settings.generated_dir
    target_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{image_id}.png"
    file_path = target_dir / filename
    fig.savefig(file_path, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)

    with Image.open(file_path) as im:
        width, height = im.size
    file_size = os.path.getsize(file_path)
    return filename, str(file_path), width, height, file_size


class BaseImageGenerator(ABC):
    category: str = ""
    subtypes: List[str] = []

    @abstractmethod
    def generate(
        self,
        difficulty: str = "medium",
        subtype: Optional[str] = None,
        randomize: bool = True,
        seed: Optional[int] = None,
        custom_data: Optional[Dict[str, Any]] = None,
    ) -> GeneratedImageArtifact:
        """Generate a synthetic visual artifact and its structured source dataset."""


class ImageGeneratorRegistry:
    _generators: Dict[str, BaseImageGenerator] = {}

    @classmethod
    def register(cls, generator: BaseImageGenerator) -> None:
        cls._generators[generator.category] = generator

    @classmethod
    def get(cls, category: str) -> BaseImageGenerator:
        if category not in cls._generators:
            raise ValueError(f"Unsupported image category: {category}")
        return cls._generators[category]

    @classmethod
    def list_categories(cls) -> List[str]:
        return list(cls._generators.keys())
