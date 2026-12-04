"""Synthetic Line Graph Generator (single_line, multi_line with trends & intersections)."""
from __future__ import annotations

from typing import Any, Dict, List, Optional
import matplotlib.pyplot as plt

from app.generators.base import (
    BaseImageGenerator,
    GeneratedImageArtifact,
    ImageGeneratorRegistry,
    PALETTES,
    make_rng,
    new_image_id,
    save_figure_to_png,
)

LINE_TOPICS: List[Dict[str, Any]] = [
    {
        "title": "Monthly Subscription Growth",
        "x_label": "Month",
        "y_label": "Subscribers (K)",
        "unit": "K",
        "x_values": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug"],
        "series_names": ["Pro Plan", "Enterprise Plan", "Starter Plan"],
    },
    {
        "title": "API Latency Over Time",
        "x_label": "Hour",
        "y_label": "Latency (ms)",
        "unit": "ms",
        "x_values": ["08:00", "10:00", "12:00", "14:00", "16:00", "18:00", "20:00"],
        "series_names": ["Region US-East", "Region EU-West", "Region AP-South"],
    },
    {
        "title": "Quarterly Product Revenue Trend",
        "x_label": "Quarter",
        "y_label": "Revenue ($M)",
        "unit": "$M",
        "x_values": ["Q1 '24", "Q2 '24", "Q3 '24", "Q4 '24", "Q1 '25", "Q2 '25"],
        "series_names": ["Cloud Suite", "AI Platform", "Analytics"],
    },
    {
        "title": "Annual Energy Efficiency Index",
        "x_label": "Year",
        "y_label": "Index Score",
        "unit": "pts",
        "x_values": ["2020", "2021", "2022", "2023", "2024", "2025", "2026"],
        "series_names": ["Facility A", "Facility B", "Facility C"],
    },
]


class LineGraphGenerator(BaseImageGenerator):
    category = "line_graph"
    subtypes = ["single_line", "multi_line"]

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

        if subtype and subtype in self.subtypes:
            chosen_subtype = subtype
        else:
            chosen_subtype = "single_line" if difficulty == "easy" else rng.choice(["single_line", "multi_line"])

        topic = rng.choice(LINE_TOPICS)
        palette = rng.choice(PALETTES)
        trend_type = "custom"

        if custom_data and custom_data.get("x_values") and custom_data.get("series"):
            x_values = [str(x) for x in custom_data["x_values"]]
            n_points = len(x_values)
            series_data = [
                {
                    "name": str(s.get("name", f"Series {idx + 1}")),
                    "values": [float(v) for v in s["values"]],
                }
                for idx, s in enumerate(custom_data["series"])
            ]
            if any(len(s["values"]) != n_points for s in series_data):
                raise ValueError("Each line series must have the same number of values as x_values.")
            series_names = [s["name"] for s in series_data]
            if len(series_data) > 1:
                chosen_subtype = "multi_line"
            title = str(custom_data.get("title") or "Custom Line Graph")
            x_label_txt = str(custom_data.get("x_label") or "X")
            y_label_txt = str(custom_data.get("y_label") or "Value")
            unit_txt = str(custom_data.get("unit") or "")
        else:
            n_points = 5 if difficulty == "easy" else (6 if difficulty == "medium" else min(7, len(topic["x_values"])))
            x_values = list(topic["x_values"][:n_points])
            n_series = 1 if chosen_subtype == "single_line" else (2 if difficulty != "hard" else 3)
            series_names = list(topic["series_names"][:n_series])

            series_data = []
            trend_type = rng.choice(["increasing", "decreasing", "peak_and_trough"])

            for s_idx, s_name in enumerate(series_names):
                vals: List[int] = []
                if s_idx == 0:
                    base = rng.randint(30, 80)
                    for p in range(n_points):
                        if trend_type == "increasing":
                            base += rng.randint(5, 22)
                        elif trend_type == "decreasing":
                            base = max(10, base - rng.randint(4, 15))
                            if p == 0:
                                base = rng.randint(110, 160)
                        else:
                            delta = rng.randint(10, 28) if p < n_points // 2 else -rng.randint(8, 22)
                            base = max(15, base + delta)
                        vals.append(int(base))
                else:
                    s0 = series_data[0]["values"]
                    cross_idx = rng.randint(1, n_points - 2)
                    for p in range(n_points):
                        if p == cross_idx and s_idx == 1:
                            vals.append(int(s0[p]))
                        elif p < cross_idx:
                            vals.append(int(s0[p] + (rng.randint(12, 30) if s_idx == 1 else -rng.randint(10, 25))))
                        else:
                            vals.append(int(max(10, s0[p] + (-rng.randint(12, 30) if s_idx == 1 else rng.randint(10, 25)))))
                series_data.append({"name": s_name, "values": vals})

            title = f"{topic['title']} ({chosen_subtype.replace('_', ' ').title()})"
            x_label_txt = topic["x_label"]
            y_label_txt = topic["y_label"]
            unit_txt = topic["unit"]

        intersections: List[Dict[str, Any]] = []
        if len(series_data) >= 2:
            v0 = series_data[0]["values"]
            v1 = series_data[1]["values"]
            for i in range(len(x_values)):
                if v0[i] == v1[i]:
                    intersections.append(
                        {"x_label": x_values[i], "value": v0[i], "series_a": series_names[0], "series_b": series_names[1]}
                    )
        fig, ax = plt.subplots(figsize=(9.5, 5.5))
        fig.patch.set_facecolor("#FFFFFF")
        ax.set_facecolor("#F8FAFC")

        x_pos = list(range(n_points))
        markers = ["o", "s", "^"]
        all_vals = [v for s in series_data for v in s["values"]]
        y_span = max(all_vals) - min(all_vals) if max(all_vals) != min(all_vals) else 20

        for idx, s in enumerate(series_data):
            color = palette[idx % len(palette)]
            ax.plot(
                x_pos,
                s["values"],
                marker=markers[idx % len(markers)],
                linewidth=2.6,
                markersize=7.5,
                color=color,
                label=s["name"],
            )
            for xi, yi in zip(x_pos, s["values"]):
                y_offset = y_span * (0.045 if idx % 2 == 0 else -0.075)
                ax.text(
                    xi,
                    yi + y_offset,
                    str(yi),
                    ha="center",
                    va="center",
                    fontsize=8.5,
                    fontweight="bold",
                    color=color,
                )

        ax.set_xticks(x_pos)
        ax.set_xticklabels(x_values, fontsize=10, color="#1E293B")
        ax.set_xlabel(x_label_txt, fontsize=10.5, fontweight="bold", color="#334155")
        ax.set_ylabel(y_label_txt, fontsize=10.5, fontweight="bold", color="#334155")
        ax.set_ylim(max(0, min(all_vals) - y_span * 0.2), max(all_vals) + y_span * 0.22)
        ax.grid(True, linestyle="--", alpha=0.45, color="#CBD5E1")
        ax.set_axisbelow(True)
        ax.set_title(title, fontsize=13, fontweight="bold", color="#0F172A", pad=14)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.legend(frameon=True, facecolor="#FFFFFF", edgecolor="#E2E8F0", fontsize=9)

        filename, file_path, width_px, height_px, file_size = save_figure_to_png(fig, image_id)

        structured_data: Dict[str, Any] = {
            "chart_type": "line_graph",
            "subtype": chosen_subtype,
            "title": title,
            "x_label": x_label_txt,
            "y_label": y_label_txt,
            "unit": unit_txt,
            "x_values": x_values,
            "series": series_data,
            "intersections": intersections,
        }
        metadata_json: Dict[str, Any] = {
            "seed": actual_seed,
            "trend_type": trend_type,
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


ImageGeneratorRegistry.register(LineGraphGenerator())
