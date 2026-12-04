"""Synthetic visual image generators for all 5 benchmark categories."""
from app.generators.base import GeneratedImageArtifact, ImageGeneratorRegistry
from app.generators.bar_chart import BarChartGenerator
from app.generators.pie_chart import PieChartGenerator
from app.generators.line_graph import LineGraphGenerator
from app.generators.data_table import DataTableGenerator
from app.generators.flowchart import FlowchartGenerator

__all__ = [
    "GeneratedImageArtifact",
    "ImageGeneratorRegistry",
    "BarChartGenerator",
    "PieChartGenerator",
    "LineGraphGenerator",
    "DataTableGenerator",
    "FlowchartGenerator",
]
