"""Synthetic Data Table Generator (numerical, comparison, sales, student_performance, missing_values)."""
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


class DataTableGenerator(BaseImageGenerator):
    category = "data_table"
    subtypes = ["numerical", "comparison", "sales", "student_performance", "missing_values"]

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
            chosen_subtype = rng.choice(self.subtypes)

        palette = rng.choice(PALETTES)
        header_bg = palette[0]

        if custom_data and custom_data.get("headers") and custom_data.get("rows"):
            headers = [str(h) for h in custom_data["headers"]]
            rows = []
            for raw_r in custom_data["rows"]:
                parsed_r = [raw_r[0]]
                for cell in raw_r[1:]:
                    if cell in (None, "", "N/A", "NA"):
                        parsed_r.append(None)
                    else:
                        try:
                            num = float(cell)
                            parsed_r.append(int(num) if num.is_integer() else num)
                        except (ValueError, TypeError):
                            parsed_r.append(str(cell))
                rows.append(parsed_r)
            n_rows = len(rows)
            numeric_cols = [
                headers[c_i]
                for c_i in range(1, len(headers))
                if any(isinstance(r[c_i], (int, float)) for r in rows if c_i < len(r))
            ]
            title = str(custom_data.get("title") or "Custom Data Table")
            unit = str(custom_data.get("unit") or "")
        else:
            n_rows = 4 if difficulty == "easy" else (5 if difficulty == "medium" else 6)

            if chosen_subtype == "student_performance":
                title = "Student Exam Performance Table"
                headers = ["Student", "Math", "Physics", "CS", "Attendance %"]
                row_names = ["Alice", "Brian", "Clara", "David", "Elena", "Farah"][:n_rows]
                rows = []
                for name in row_names:
                    rows.append([
                        name,
                        rng.randint(62, 99),
                        rng.randint(58, 98),
                        rng.randint(65, 100),
                        rng.randint(78, 100),
                    ])
                numeric_cols = ["Math", "Physics", "CS", "Attendance %"]
                unit = "pts"

            elif chosen_subtype == "sales":
                title = "Regional Quarterly Sales Table ($K)"
                headers = ["Region", "Q1 ($K)", "Q2 ($K)", "Q3 ($K)", "Q4 ($K)"]
                row_names = ["North", "South", "East", "West", "Central", "Intl"][:n_rows]
                rows = []
                for name in row_names:
                    rows.append([
                        name,
                        rng.randint(120, 480),
                        rng.randint(140, 520),
                        rng.randint(110, 490),
                        rng.randint(160, 580),
                    ])
                numeric_cols = ["Q1 ($K)", "Q2 ($K)", "Q3 ($K)", "Q4 ($K)"]
                unit = "$K"

            elif chosen_subtype == "comparison":
                title = "AI Model Benchmark Comparison Table"
                headers = ["Model", "Accuracy %", "Latency (ms)", "Throughput (rps)", "Cost ($/1M)"]
                row_names = ["Model-Alpha", "Model-Beta", "Model-Gamma", "Model-Delta", "Model-Epsilon", "Model-Zeta"][:n_rows]
                rows = []
                for name in row_names:
                    rows.append([
                        name,
                        round(rng.uniform(74.0, 96.5), 1),
                        rng.randint(85, 420),
                        rng.randint(40, 260),
                        round(rng.uniform(0.4, 4.8), 2),
                    ])
                numeric_cols = ["Accuracy %", "Latency (ms)", "Throughput (rps)", "Cost ($/1M)"]
                unit = ""

            elif chosen_subtype == "missing_values":
                title = "Quarterly Sensor & Inventory Audit Table"
                headers = ["Facility", "Units", "Defect Rate %", "Uptime %", "Energy (kWh)"]
                row_names = ["Plant A", "Plant B", "Plant C", "Plant D", "Plant E", "Plant F"][:n_rows]
                rows = []
                for name in row_names:
                    rows.append([
                        name,
                        rng.randint(400, 1200),
                        round(rng.uniform(0.5, 5.5), 1),
                        round(rng.uniform(91.0, 99.9), 1),
                        rng.randint(1200, 4500),
                    ])
                missing_positions = []
                num_missing = 2 if difficulty != "hard" else 3
                used_rows = set()
                while len(missing_positions) < num_missing:
                    r_i = rng.randrange(n_rows)
                    c_i = rng.randint(1, len(headers) - 1)
                    if r_i not in used_rows:
                        used_rows.add(r_i)
                        rows[r_i][c_i] = None
                        missing_positions.append({"row": rows[r_i][0], "column": headers[c_i]})
                numeric_cols = ["Units", "Defect Rate %", "Uptime %", "Energy (kWh)"]
                unit = ""

            else:
                title = "Monthly Operations Metrics Table"
                headers = ["Department", "Tickets", "Resolved", "Avg Hours", "CSAT %"]
                row_names = ["Support", "Infra", "Security", "Data Eng", "Platform", "Billing"][:n_rows]
                rows = []
                for name in row_names:
                    tickets = rng.randint(120, 450)
                    resolved = rng.randint(int(tickets * 0.72), tickets)
                    rows.append([
                        name,
                        tickets,
                        resolved,
                        round(rng.uniform(1.5, 14.0), 1),
                        rng.randint(78, 99),
                    ])
                numeric_cols = ["Tickets", "Resolved", "Avg Hours", "CSAT %"]
                unit = ""

        # Prepare display strings (None -> "N/A")
        display_rows: List[List[str]] = []
        for row in rows:
            display_rows.append(["N/A" if cell is None else str(cell) for cell in row])

        fig_height = max(3.6, 1.3 + n_rows * 0.62)
        fig, ax = plt.subplots(figsize=(9.6, fig_height))
        fig.patch.set_facecolor("#FFFFFF")
        ax.axis("off")

        table = ax.table(
            cellText=display_rows,
            colLabels=headers,
            cellLoc="center",
            loc="center",
        )
        table.auto_set_font_size(False)
        table.set_fontsize(10)
        table.scale(1.0, 1.9)

        for (r_idx, c_idx), cell in table.get_celld().items():
            cell.set_edgecolor("#CBD5E1")
            cell.set_linewidth(0.8)
            if r_idx == 0:
                cell.set_facecolor(header_bg)
                cell.set_text_props(color="#FFFFFF", fontweight="bold", fontsize=10.5)
            else:
                if display_rows[r_idx - 1][c_idx] == "N/A":
                    cell.set_facecolor("#FEF3C7")
                    cell.set_text_props(color="#92400E", fontweight="bold")
                else:
                    cell.set_facecolor("#F8FAFC" if r_idx % 2 == 1 else "#FFFFFF")
                    cell.set_text_props(
                        color="#0F172A",
                        fontweight="bold" if c_idx == 0 else "normal",
                    )

        ax.set_title(title, fontsize=13, fontweight="bold", color="#0F172A", pad=12)

        filename, file_path, width_px, height_px, file_size = save_figure_to_png(fig, image_id)

        structured_data: Dict[str, Any] = {
            "chart_type": "data_table",
            "subtype": chosen_subtype,
            "title": title,
            "headers": headers,
            "numeric_columns": numeric_cols,
            "rows": rows,
            "display_rows": display_rows,
            "unit": unit,
        }
        metadata_json: Dict[str, Any] = {
            "seed": actual_seed,
            "difficulty": difficulty,
            "header_color": header_bg,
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


ImageGeneratorRegistry.register(DataTableGenerator())
