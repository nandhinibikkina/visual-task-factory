"""Synthetic Flowchart Generator (process and decision flowcharts with conditional paths)."""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon

from app.generators.base import (
    BaseImageGenerator,
    GeneratedImageArtifact,
    ImageGeneratorRegistry,
    make_rng,
    new_image_id,
    save_figure_to_png,
)


FLOWCHART_TEMPLATES: List[Dict[str, Any]] = [
    {
        "title": "Automated Order Fulfillment Workflow",
        "subtype": "decision",
        "nodes": [
            {"id": "N1", "label": "Start:\nReceive Order", "type": "terminal", "pos": (5.0, 9.0)},
            {"id": "N2", "label": "Validate Payment\n& Fraud Check", "type": "process", "pos": (5.0, 7.2)},
            {"id": "N3", "label": "Payment\nApproved?", "type": "decision", "pos": (5.0, 5.2)},
            {"id": "N4", "label": "In Stock?", "type": "decision", "pos": (2.5, 3.2)},
            {"id": "N5", "label": "Send Payment\nFailure Alert", "type": "process", "pos": (8.0, 5.2)},
            {"id": "N6", "label": "Pack & Dispatch\nShipment", "type": "process", "pos": (1.5, 1.3)},
            {"id": "N7", "label": "Trigger Supplier\nBackorder", "type": "process", "pos": (4.2, 1.3)},
            {"id": "N8", "label": "End:\nClose Ticket", "type": "terminal", "pos": (8.0, 1.3)},
        ],
        "edges": [
            {"from": "N1", "to": "N2", "condition": ""},
            {"from": "N2", "to": "N3", "condition": ""},
            {"from": "N3", "to": "N4", "condition": "Yes"},
            {"from": "N3", "to": "N5", "condition": "No"},
            {"from": "N4", "to": "N6", "condition": "Yes"},
            {"from": "N4", "to": "N7", "condition": "No"},
            {"from": "N5", "to": "N8", "condition": ""},
            {"from": "N6", "to": "N8", "condition": ""},
            {"from": "N7", "to": "N8", "condition": ""},
        ],
        "scenarios": [
            {
                "description": "Payment Approved = Yes, In Stock = Yes",
                "decisions": {"N3": "Yes", "N4": "Yes"},
                "expected_path": ["N1", "N2", "N3", "N4", "N6", "N8"],
                "expected_outcome": "Pack & Dispatch Shipment",
            },
            {
                "description": "Payment Approved = No",
                "decisions": {"N3": "No"},
                "expected_path": ["N1", "N2", "N3", "N5", "N8"],
                "expected_outcome": "Send Payment Failure Alert",
            },
            {
                "description": "Payment Approved = Yes, In Stock = No",
                "decisions": {"N3": "Yes", "N4": "No"},
                "expected_path": ["N1", "N2", "N3", "N4", "N7", "N8"],
                "expected_outcome": "Trigger Supplier Backorder",
            },
        ],
    },
    {
        "title": "CI/CD Model Deployment Pipeline",
        "subtype": "process",
        "nodes": [
            {"id": "N1", "label": "Start:\nPush Code", "type": "terminal", "pos": (1.6, 5.5)},
            {"id": "N2", "label": "Run Unit &\nLint Tests", "type": "process", "pos": (4.0, 5.5)},
            {"id": "N3", "label": "Tests\nPassed?", "type": "decision", "pos": (6.4, 5.5)},
            {"id": "N4", "label": "Build Docker\nImage", "type": "process", "pos": (6.4, 3.0)},
            {"id": "N5", "label": "Notify Dev\nTeam", "type": "process", "pos": (8.8, 5.5)},
            {"id": "N6", "label": "Deploy to\nStaging", "type": "process", "pos": (4.0, 3.0)},
            {"id": "N7", "label": "End:\nRelease Live", "type": "terminal", "pos": (1.6, 3.0)},
        ],
        "edges": [
            {"from": "N1", "to": "N2", "condition": ""},
            {"from": "N2", "to": "N3", "condition": ""},
            {"from": "N3", "to": "N4", "condition": "Yes"},
            {"from": "N3", "to": "N5", "condition": "No"},
            {"from": "N4", "to": "N6", "condition": ""},
            {"from": "N6", "to": "N7", "condition": ""},
        ],
        "scenarios": [
            {
                "description": "Tests Passed = Yes",
                "decisions": {"N3": "Yes"},
                "expected_path": ["N1", "N2", "N3", "N4", "N6", "N7"],
                "expected_outcome": "Deploy to Staging",
            },
            {
                "description": "Tests Passed = No",
                "decisions": {"N3": "No"},
                "expected_path": ["N1", "N2", "N3", "N5"],
                "expected_outcome": "Notify Dev Team",
            },
        ],
    },
    {
        "title": "Customer Support Escalation Routing",
        "subtype": "decision",
        "nodes": [
            {"id": "N1", "label": "Start:\nNew Ticket", "type": "terminal", "pos": (5.0, 9.0)},
            {"id": "N2", "label": "Classify Issue\nSeverity", "type": "process", "pos": (5.0, 7.2)},
            {"id": "N3", "label": "Critical\nOutage?", "type": "decision", "pos": (5.0, 5.2)},
            {"id": "N4", "label": "Page On-Call\nEngineer", "type": "process", "pos": (2.2, 5.2)},
            {"id": "N5", "label": "AI Bot Can\nResolve?", "type": "decision", "pos": (7.6, 5.2)},
            {"id": "N6", "label": "Auto-Reply\nSolution", "type": "process", "pos": (6.2, 2.5)},
            {"id": "N7", "label": "Assign Tier-2\nAgent", "type": "process", "pos": (9.0, 2.5)},
            {"id": "N8", "label": "End:\nLog Resolution", "type": "terminal", "pos": (5.0, 1.0)},
        ],
        "edges": [
            {"from": "N1", "to": "N2", "condition": ""},
            {"from": "N2", "to": "N3", "condition": ""},
            {"from": "N3", "to": "N4", "condition": "Yes"},
            {"from": "N3", "to": "N5", "condition": "No"},
            {"from": "N5", "to": "N6", "condition": "Yes"},
            {"from": "N5", "to": "N7", "condition": "No"},
            {"from": "N4", "to": "N8", "condition": ""},
            {"from": "N6", "to": "N8", "condition": ""},
            {"from": "N7", "to": "N8", "condition": ""},
        ],
        "scenarios": [
            {
                "description": "Critical Outage = Yes",
                "decisions": {"N3": "Yes"},
                "expected_path": ["N1", "N2", "N3", "N4", "N8"],
                "expected_outcome": "Page On-Call Engineer",
            },
            {
                "description": "Critical Outage = No, AI Bot Can Resolve = Yes",
                "decisions": {"N3": "No", "N5": "Yes"},
                "expected_path": ["N1", "N2", "N3", "N5", "N6", "N8"],
                "expected_outcome": "Auto-Reply Solution",
            },
            {
                "description": "Critical Outage = No, AI Bot Can Resolve = No",
                "decisions": {"N3": "No", "N5": "No"},
                "expected_path": ["N1", "N2", "N3", "N5", "N7", "N8"],
                "expected_outcome": "Assign Tier-2 Agent",
            },
        ],
    },
]


def _draw_node(ax: plt.Axes, node: Dict[str, Any]) -> None:
    x, y = node["pos"]
    ntype = node["type"]
    label = node["label"]

    if ntype == "decision":
        w, h = 1.9, 1.3
        pts = [(x, y + h / 2), (x + w / 2, y), (x, y - h / 2), (x - w / 2, y)]
        diamond = Polygon(pts, closed=True, facecolor="#FEF3C7", edgecolor="#D97706", linewidth=2.0, zorder=3)
        ax.add_patch(diamond)
        ax.text(x, y, label, ha="center", va="center", fontsize=8.5, fontweight="bold", color="#78350F", zorder=4)
    elif ntype == "terminal":
        w, h = 1.9, 0.9
        box = FancyBboxPatch(
            (x - w / 2, y - h / 2),
            w,
            h,
            boxstyle="round,pad=0.06,rounding_size=0.4",
            facecolor="#DCFCE7",
            edgecolor="#16A34A",
            linewidth=2.0,
            zorder=3,
        )
        ax.add_patch(box)
        ax.text(x, y, label, ha="center", va="center", fontsize=8.5, fontweight="bold", color="#14532D", zorder=4)
    else:
        w, h = 2.0, 0.95
        box = FancyBboxPatch(
            (x - w / 2, y - h / 2),
            w,
            h,
            boxstyle="round,pad=0.04,rounding_size=0.14",
            facecolor="#DBEAFE",
            edgecolor="#2563EB",
            linewidth=2.0,
            zorder=3,
        )
        ax.add_patch(box)
        ax.text(x, y, label, ha="center", va="center", fontsize=8.5, fontweight="bold", color="#1E3A8A", zorder=4)


class FlowchartGenerator(BaseImageGenerator):
    category = "flowchart"
    subtypes = ["process", "decision"]

    def generate(
        self,
        difficulty: str = "medium",
        subtype: Optional[str] = None,
        randomize: bool = True,
        seed: Optional[int] = None,
        custom_data: Optional[Dict[str, Any]] = None,
    ) -> GeneratedImageArtifact:
        rng, actual_seed = make_rng(randomize=randomize, seed=seed)
        image_id = new_image_id()

        matching = [t for t in FLOWCHART_TEMPLATES if subtype is None or t["subtype"] == subtype]
        template = rng.choice(matching if matching else FLOWCHART_TEMPLATES)
        chosen_subtype = subtype if subtype in self.subtypes else template["subtype"]

        nodes = template["nodes"]
        edges = template["edges"]
        node_map = {n["id"]: n for n in nodes}

        fig, ax = plt.subplots(figsize=(10.0, 7.2))
        fig.patch.set_facecolor("#FFFFFF")
        ax.set_facecolor("#F8FAFC")
        ax.set_xlim(0.2, 10.2)
        ax.set_ylim(0.2, 10.0)
        ax.axis("off")

        for edge in edges:
            src = node_map[edge["from"]]
            dst = node_map[edge["to"]]
            sx, sy = src["pos"]
            dx, dy = dst["pos"]
            # Draw crisp arrow shrunk slightly so it stops near node border
            ax.annotate(
                "",
                xy=(dx, dy),
                xytext=(sx, sy),
                arrowprops=dict(
                    arrowstyle="-|>,head_length=0.65,head_width=0.38",
                    color="#475569",
                    lw=1.8,
                    shrinkA=26,
                    shrinkB=26,
                ),
                zorder=2,
            )
            if edge.get("condition"):
                mx, my = (sx + dx) / 2, (sy + dy) / 2
                ax.text(
                    mx,
                    my,
                    edge["condition"],
                    ha="center",
                    va="center",
                    fontsize=8.5,
                    fontweight="bold",
                    color="#0F172A",
                    bbox=dict(boxstyle="round,pad=0.2", facecolor="#FFFFFF", edgecolor="#94A3B8", lw=0.8),
                    zorder=5,
                )

        for node in nodes:
            _draw_node(ax, node)

        title = str((custom_data or {}).get("title") or template["title"])
        ax.set_title(title, fontsize=13.5, fontweight="bold", color="#0F172A", pad=12)

        filename, file_path, width_px, height_px, file_size = save_figure_to_png(fig, image_id)

        clean_nodes = [
            {
                "id": n["id"],
                "label": n["label"].replace("\n", " "),
                "type": n["type"],
            }
            for n in nodes
        ]
        structured_data: Dict[str, Any] = {
            "chart_type": "flowchart",
            "subtype": chosen_subtype,
            "title": title,
            "nodes": clean_nodes,
            "edges": edges,
            "scenarios": template["scenarios"],
        }
        metadata_json: Dict[str, Any] = {
            "seed": actual_seed,
            "difficulty": difficulty,
        }

        return GeneratedImageArtifact(
            image_id=image_id,
            filename=filename,
            file_path=file_path,
            category=self.category,
            subtype=chosen_subtype,
            difficulty=difficulty,
            title=title,
            width=width_px,
            height=height_px,
            file_size_bytes=file_size,
            structured_data=structured_data,
            metadata_json=metadata_json,
        )


ImageGeneratorRegistry.register(FlowchartGenerator())
