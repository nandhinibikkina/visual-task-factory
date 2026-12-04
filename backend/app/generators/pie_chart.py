"""Synthetic Pie Chart Generator (basic, multi_category, percentage)."""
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

PIE_TOPICS: List[Dict[str, Any]] = [
    {
        "title": "Global Cloud Market Share",
        "unit": "%",
        "categories": ["Provider A", "Provider B", "Provider C", "Provider D", "Provider E", "Others"],
    },
    {
        "title": "Annual Household Expense Breakdown",
        "unit": "$",
        "categories": ["Housing", "Food", "Transport", "Utilities", "Healthcare", "Savings", "Leisure"],
    },
    {
        "title": "Website Traffic Sources",
        "unit": "K visits",
        "categories": ["Organic Search", "Direct", "Social Media", "Referral", "Email", "Paid Ads"],
    },
    {
        "title": "Renewable Energy Generation Mix",
        "unit": "GWh",
        "categories": ["Solar", "Wind", "Hydro", "Geothermal", "Biomass", "Nuclear"],
    },
    {
        "title": "R&D Investment Allocation",
        "unit": "$M",
        "categories": ["AI Models", "Data Infra", "Security", "UI/UX", "Hardware", "QA & Testing"],
    },
]


class PieChartGenerator(BaseImageGenerator):
    category = "pie_chart"
    subtypes = ["basic", "multi_category", "percentage"]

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
                chosen_subtype = rng.choice(["basic", "percentage"])
            elif difficulty == "medium":
                chosen_subtype = rng.choice(["basic", "multi_category", "percentage"])
            else:
                chosen_subtype = rng.choice(["multi_category", "percentage"])

        topic = rng.choice(PIE_TOPICS)
        palette = rng.choice(PALETTES)

        if custom_data and custom_data.get("categories") and custom_data.get("values"):
            categories = [str(c) for c in custom_data["categories"]]
            values = [float(v) for v in custom_data["values"]]
            if len(categories) != len(values) or len(categories) < 2:
                raise ValueError("Pie chart requires at least 2 categories and matching values.")
            if any(v <= 0 for v in values):
                raise ValueError("All pie chart values must be positive.")
            n_slices = len(categories)
            unit = str(custom_data.get("unit") or "units")
            title = str(custom_data.get("title") or "Custom Pie Chart")
        else:
            if difficulty == "easy":
                n_slices = rng.randint(3, 4)
            elif difficulty == "medium":
                n_slices = rng.randint(4, 5)
            else:
                n_slices = rng.randint(5, 6)

            if chosen_subtype == "multi_category" and n_slices < 5:
                n_slices = min(5, len(topic["categories"]))

            categories = list(topic["categories"][:n_slices])

            if chosen_subtype == "percentage":
                weights = [rng.randint(8, 40) for _ in range(n_slices)]
                total_w = sum(weights)
                pcts = [round(w * 100 / total_w) for w in weights]
                diff = 100 - sum(pcts)
                pcts[0] += diff
                values = [float(p) for p in pcts]
                unit = "%"
            else:
                values = [float(rng.randint(15, 120) * 5) for _ in range(n_slices)]
                unit = topic["unit"] if topic["unit"] != "%" else "units"

            if len(set(values)) < len(values):
                for idx in range(len(values)):
                    values[idx] += idx * (1.0 if chosen_subtype == "percentage" else 5.0)
                if chosen_subtype == "percentage":
                    total_cur = sum(values)
                    values = [round(v * 100 / total_cur, 1) for v in values]
                    values[0] = round(values[0] + (100.0 - sum(values)), 1)

            title = f"{topic['title']} ({chosen_subtype.replace('_', ' ').title()})"

        total_val = sum(values)
        percentages = [round((v / total_val) * 100.0, 2) for v in values]
        fig, ax = plt.subplots(figsize=(9.2, 5.8))
        fig.patch.set_facecolor("#FFFFFF")

        slice_colors = [palette[i % len(palette)] for i in range(n_slices)]
        explode = [0.03 if i == max(range(n_slices), key=lambda k: values[k]) else 0.0 for i in range(n_slices)]

        def _autopct(pct):
            return f"{pct:.1f}%"

        wedges, texts, autotexts = ax.pie(
            values,
            explode=explode,
            labels=categories,
            colors=slice_colors,
            autopct=_autopct,
            pctdistance=0.72,
            startangle=135,
            wedgeprops={"edgecolor": "#FFFFFF", "linewidth": 1.6},
            textprops={"fontsize": 9.5, "color": "#1E293B"},
        )
        for autotext in autotexts:
            autotext.set_color("#FFFFFF")
            autotext.set_fontweight("bold")
            autotext.set_fontsize(9)

        legend_labels = [
            f"{cat}: {int(val) if float(val).is_integer() else val} {unit} ({pct:.1f}%)"
            if unit != "%"
            else f"{cat}: {pct:.1f}%"
            for cat, val, pct in zip(categories, values, percentages)
        ]
        ax.legend(
            wedges,
            legend_labels,
            title="Categories",
            loc="center left",
            bbox_to_anchor=(1.02, 0.5),
            frameon=True,
            facecolor="#F8FAFC",
            edgecolor="#E2E8F0",
            fontsize=9,
        )
        ax.set_title(title, fontsize=13, fontweight="bold", color="#0F172A", pad=16)

        filename, file_path, width_px, height_px, file_size = save_figure_to_png(fig, image_id)

        structured_data: Dict[str, Any] = {
            "chart_type": "pie_chart",
            "subtype": chosen_subtype,
            "title": title,
            "unit": unit,
            "categories": categories,
            "values": [int(v) if float(v).is_integer() else round(v, 2) for v in values],
            "percentages": percentages,
            "total": int(total_val) if float(total_val).is_integer() else round(total_val, 2),
        }
        metadata_json: Dict[str, Any] = {
            "seed": actual_seed,
            "palette": slice_colors,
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


ImageGeneratorRegistry.register(PieChartGenerator())
