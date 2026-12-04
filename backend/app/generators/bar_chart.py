"""Synthetic Bar Chart Generator (simple, multiple, horizontal, grouped, stacked)."""
from __future__ import annotations

from typing import Any, Dict, List, Optional
import matplotlib.pyplot as plt
import numpy as np

from app.generators.base import (
    BaseImageGenerator,
    DOMAIN_TOPICS,
    GeneratedImageArtifact,
    ImageGeneratorRegistry,
    PALETTES,
    make_rng,
    new_image_id,
    save_figure_to_png,
)


class BarChartGenerator(BaseImageGenerator):
    category = "bar_chart"
    subtypes = ["simple", "multiple", "horizontal", "grouped", "stacked"]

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
            if difficulty == "easy":
                chosen_subtype = rng.choice(["simple", "horizontal"])
            elif difficulty == "medium":
                chosen_subtype = rng.choice(["simple", "multiple", "horizontal", "grouped"])
            else:
                chosen_subtype = rng.choice(["grouped", "stacked", "multiple", "horizontal"])

        topic = rng.choice(DOMAIN_TOPICS)
        palette = rng.choice(PALETTES)

        if custom_data and custom_data.get("categories") and custom_data.get("series"):
            categories = [str(c) for c in custom_data["categories"]]
            series_data = [
                {
                    "name": str(s.get("name", f"Series {idx + 1}")),
                    "values": [float(v) for v in s["values"]],
                }
                for idx, s in enumerate(custom_data["series"])
            ]
            if any(len(s["values"]) != len(categories) for s in series_data):
                raise ValueError("Each bar chart series must have the same number of values as categories.")
            n_series = len(series_data)
            if n_series > 1 and chosen_subtype == "simple":
                chosen_subtype = "grouped"
            title = str(custom_data.get("title") or f"Custom Bar Chart ({chosen_subtype.replace('_', ' ').title()})")
            x_label = str(custom_data.get("x_label") or "Category")
            y_label = str(custom_data.get("y_label") or "Value")
            unit = str(custom_data.get("unit") or "")
        else:
            if difficulty == "easy":
                n_cats = rng.randint(4, 5)
                n_series = 1 if chosen_subtype in ("simple", "horizontal") else 2
                scale_step = rng.choice([5, 10])
                val_min, val_max = 10, 100
            elif difficulty == "medium":
                n_cats = rng.randint(4, 6)
                n_series = 1 if chosen_subtype == "simple" else rng.randint(2, 3)
                scale_step = rng.choice([1, 5, 10])
                val_min, val_max = 20, 300
            else:
                n_cats = rng.randint(5, 6)
                n_series = 2 if chosen_subtype == "simple" else rng.randint(2, 3)
                if chosen_subtype == "simple":
                    n_series = 1
                scale_step = rng.choice([1, 5])
                val_min, val_max = 25, 500

            if chosen_subtype == "simple":
                n_series = 1
            elif chosen_subtype in ("multiple", "grouped", "stacked") and n_series < 2:
                n_series = 2

            categories = list(topic["labels"][:n_cats])
            series_names = list(topic["series_names"][:n_series])

            series_data = []
            for s_name in series_names:
                vals = []
                for _ in categories:
                    raw = rng.randint(val_min // scale_step, val_max // scale_step) * scale_step
                    vals.append(int(raw))
                series_data.append({"name": s_name, "values": vals})

            if len(set(series_data[0]["values"])) == 1:
                series_data[0]["values"][-1] += scale_step * 2

            title = f"{topic['title_prefix']} ({chosen_subtype.replace('_', ' ').title()})"
            x_label = topic["x_label"]
            y_label = topic["y_label"]
            unit = topic["unit"]

        orientation = "horizontal" if chosen_subtype == "horizontal" else "vertical"
        stacked = chosen_subtype == "stacked"

        fig, ax = plt.subplots(figsize=(9.5, 5.6))
        fig.patch.set_facecolor("#FFFFFF")
        ax.set_facecolor("#F8FAFC")

        x = np.arange(len(categories))

        if chosen_subtype == "horizontal":
            height = 0.72 / n_series
            for idx, s in enumerate(series_data):
                offset = (idx - (n_series - 1) / 2) * height
                bars = ax.barh(
                    x + offset,
                    s["values"],
                    height=height * 0.9,
                    label=s["name"] if n_series > 1 else None,
                    color=palette[idx % len(palette)],
                    edgecolor="#FFFFFF",
                    linewidth=0.8,
                )
                for bar in bars:
                    w = bar.get_width()
                    ax.text(
                        w + max(s["values"]) * 0.015,
                        bar.get_y() + bar.get_height() / 2,
                        f"{int(w)}",
                        va="center",
                        ha="left",
                        fontsize=9,
                        fontweight="bold",
                        color="#1E293B",
                    )
            ax.set_yticks(x)
            ax.set_yticklabels(categories, fontsize=10, color="#1E293B")
            ax.set_xlabel(y_label, fontsize=10.5, fontweight="bold", color="#334155")
            ax.set_ylabel(x_label, fontsize=10.5, fontweight="bold", color="#334155")
            max_v = max(max(s["values"]) for s in series_data)
            ax.set_xlim(0, max_v * 1.16)
            ax.grid(axis="x", linestyle="--", alpha=0.45, color="#CBD5E1")
            ax.set_axisbelow(True)
            if n_series > 1:
                ax.legend(frameon=True, facecolor="#FFFFFF", edgecolor="#E2E8F0", fontsize=9)

        elif chosen_subtype == "stacked":
            bottom = np.zeros(len(categories))
            for idx, s in enumerate(series_data):
                vals = np.array(s["values"])
                bars = ax.bar(
                    x,
                    vals,
                    width=0.56,
                    bottom=bottom,
                    label=s["name"],
                    color=palette[idx % len(palette)],
                    edgecolor="#FFFFFF",
                    linewidth=1.0,
                )
                for b_idx, bar in enumerate(bars):
                    h = bar.get_height()
                    if h > 0:
                        ax.text(
                            bar.get_x() + bar.get_width() / 2,
                            bottom[b_idx] + h / 2,
                            f"{int(h)}",
                            ha="center",
                            va="center",
                            fontsize=8.5,
                            fontweight="bold",
                            color="#FFFFFF",
                        )
                bottom += vals
            for c_idx, total_val in enumerate(bottom):
                ax.text(
                    x[c_idx],
                    total_val + max(bottom) * 0.02,
                    f"Total: {int(total_val)}",
                    ha="center",
                    va="bottom",
                    fontsize=8.5,
                    fontweight="bold",
                    color="#0F172A",
                )
            ax.set_xticks(x)
            ax.set_xticklabels(categories, fontsize=10, color="#1E293B")
            ax.set_xlabel(x_label, fontsize=10.5, fontweight="bold", color="#334155")
            ax.set_ylabel(y_label, fontsize=10.5, fontweight="bold", color="#334155")
            ax.set_ylim(0, max(bottom) * 1.18)
            ax.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1")
            ax.set_axisbelow(True)
            ax.legend(frameon=True, facecolor="#FFFFFF", edgecolor="#E2E8F0", fontsize=9)

        else:
            # simple, multiple, or grouped vertical bars
            width = 0.62 if n_series == 1 else (0.76 / n_series)
            for idx, s in enumerate(series_data):
                offset = 0 if n_series == 1 else (idx - (n_series - 1) / 2) * width
                colors = (
                    [palette[i % len(palette)] for i in range(len(categories))]
                    if n_series == 1
                    else palette[idx % len(palette)]
                )
                bars = ax.bar(
                    x + offset,
                    s["values"],
                    width=width * 0.92,
                    label=s["name"] if n_series > 1 else None,
                    color=colors,
                    edgecolor="#FFFFFF",
                    linewidth=0.9,
                )
                for bar in bars:
                    h = bar.get_height()
                    ax.text(
                        bar.get_x() + bar.get_width() / 2,
                        h + max(max(sd["values"]) for sd in series_data) * 0.015,
                        f"{int(h)}",
                        ha="center",
                        va="bottom",
                        fontsize=8.8 if n_series <= 2 else 7.8,
                        fontweight="bold",
                        color="#1E293B",
                    )
            ax.set_xticks(x)
            ax.set_xticklabels(categories, fontsize=10, color="#1E293B")
            ax.set_xlabel(x_label, fontsize=10.5, fontweight="bold", color="#334155")
            ax.set_ylabel(y_label, fontsize=10.5, fontweight="bold", color="#334155")
            max_v = max(max(s["values"]) for s in series_data)
            ax.set_ylim(0, max_v * 1.18)
            ax.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E1")
            ax.set_axisbelow(True)
            if n_series > 1:
                ax.legend(frameon=True, facecolor="#FFFFFF", edgecolor="#E2E8F0", fontsize=9)

        ax.set_title(title, fontsize=13, fontweight="bold", color="#0F172A", pad=14)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color("#94A3B8")
        ax.spines["bottom"].set_color("#94A3B8")

        filename, file_path, width_px, height_px, file_size = save_figure_to_png(fig, image_id)

        structured_data: Dict[str, Any] = {
            "chart_type": "bar_chart",
            "subtype": chosen_subtype,
            "title": title,
            "x_label": x_label,
            "y_label": y_label,
            "unit": unit,
            "orientation": orientation,
            "stacked": stacked,
            "categories": categories,
            "series": series_data,
        }
        metadata_json: Dict[str, Any] = {
            "seed": actual_seed,
            "palette": palette,
            "difficulty": difficulty,
            "has_value_labels": True,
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


ImageGeneratorRegistry.register(BarChartGenerator())
