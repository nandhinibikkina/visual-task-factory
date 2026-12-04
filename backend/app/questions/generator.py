"""Structured-data-driven visual reasoning question generator."""
from __future__ import annotations

import random
import uuid
from typing import Any, Dict, List, Optional

from app.models import ImageRecord, ImageSourceDataset


def new_question_id() -> str:
    return f"q_{uuid.uuid4().hex[:12]}"


class QuestionGenerator:
    """Generates category-specific visual reasoning questions grounded in ImageSourceDataset."""

    def generate_for_image(
        self,
        image: ImageRecord,
        dataset: Optional[ImageSourceDataset],
        count: int = 5,
        difficulty: Optional[str] = None,
        include_all_reasoning_types: bool = True,
    ) -> List[Dict[str, Any]]:
        if dataset is None or not dataset.structured_data:
            raise ValueError(
                f"Image {image.id} has no structured source dataset. "
                "Use the uploaded image question generation endpoint for user uploads."
            )

        data = dataset.structured_data
        category = image.category
        target_diff = difficulty or image.difficulty or "medium"

        dispatch = {
            "bar_chart": self._generate_bar_chart_questions,
            "pie_chart": self._generate_pie_chart_questions,
            "line_graph": self._generate_line_graph_questions,
            "data_table": self._generate_data_table_questions,
            "flowchart": self._generate_flowchart_questions,
        }
        if category not in dispatch:
            raise ValueError(f"Question generator does not support category: {category}")

        candidates = dispatch[category](image, data, target_diff)

        # Deduplicate by question_text
        seen = set()
        unique_candidates: List[Dict[str, Any]] = []
        for item in candidates:
            if item["question_text"] not in seen:
                seen.add(item["question_text"])
                unique_candidates.append(item)

        if difficulty:
            # Prefer questions matching requested difficulty first
            matching = [q for q in unique_candidates if q["difficulty"] == difficulty]
            others = [q for q in unique_candidates if q["difficulty"] != difficulty]
            ordered = matching + others
        else:
            ordered = unique_candidates

        if include_all_reasoning_types and len(ordered) > count:
            # Greedily select diverse reasoning types first
            selected: List[Dict[str, Any]] = []
            seen_types = set()
            for q in ordered:
                if q["reasoning_type"] not in seen_types:
                    selected.append(q)
                    seen_types.add(q["reasoning_type"])
                    if len(selected) == count:
                        return selected
            for q in ordered:
                if q not in selected:
                    selected.append(q)
                    if len(selected) == count:
                        break
            return selected

        return ordered[:count]

    def _generate_bar_chart_questions(
        self, image: ImageRecord, data: Dict[str, Any], target_diff: str
    ) -> List[Dict[str, Any]]:
        rng = random.Random(hash(image.id) & 0xFFFFFFFF)
        categories: List[str] = data["categories"]
        series_list: List[Dict[str, Any]] = data["series"]
        unit = data.get("unit", "")
        stacked = bool(data.get("stacked", False))
        x_label = data.get("x_label", "Category")
        multi_series = len(series_list) > 1

        primary_series = series_list[0]
        s_name = primary_series["name"]
        vals = primary_series["values"]
        questions: List[Dict[str, Any]] = []

        # 1. Object identification (Easy)
        max_idx = max(range(len(vals)), key=lambda i: vals[i])
        min_idx = min(range(len(vals)), key=lambda i: vals[i])
        series_clause = f" for '{s_name}'" if multi_series else ""
        questions.append(
            {
                "id": new_question_id(),
                "image_id": image.id,
                "category": "bar_chart",
                "question_text": f"Which {x_label.lower()} has the highest value{series_clause} in the bar chart?",
                "expected_answer": categories[max_idx],
                "difficulty": "easy",
                "reasoning_type": "object_identification",
                "verification_spec": {
                    "op": "bar_argmax",
                    "series": s_name,
                    "answer_type": "text",
                },
            }
        )

        # 2. Value extraction (Easy)
        pick_idx = rng.randrange(len(categories))
        pick_cat = categories[pick_idx]
        pick_val = vals[pick_idx]
        questions.append(
            {
                "id": new_question_id(),
                "image_id": image.id,
                "category": "bar_chart",
                "question_text": (
                    f"What is the exact value of '{pick_cat}'"
                    + (f" for '{s_name}'" if multi_series else "")
                    + f"? (Provide the numeric value{' in ' + unit if unit else ''})"
                ),
                "expected_answer": str(pick_val),
                "difficulty": "easy",
                "reasoning_type": "value_extraction",
                "verification_spec": {
                    "op": "bar_value",
                    "category": pick_cat,
                    "series": s_name,
                    "answer_type": "numeric",
                    "unit": unit,
                },
            }
        )

        # 3. Counting (Easy/Medium)
        sorted_vals = sorted(vals)
        threshold = sorted_vals[len(sorted_vals) // 2]
        above_count = sum(1 for v in vals if v > threshold)
        questions.append(
            {
                "id": new_question_id(),
                "image_id": image.id,
                "category": "bar_chart",
                "question_text": (
                    f"How many {x_label.lower()}s have a value strictly greater than {threshold}"
                    + (f" for '{s_name}'" if multi_series else "")
                    + "?"
                ),
                "expected_answer": str(above_count),
                "difficulty": "medium",
                "reasoning_type": "counting",
                "verification_spec": {
                    "op": "bar_count_above",
                    "series": s_name,
                    "threshold": threshold,
                    "answer_type": "numeric",
                },
            }
        )

        # 4. Comparison (Medium)
        if multi_series:
            s2 = series_list[1]
            c_idx = rng.randrange(len(categories))
            c_name = categories[c_idx]
            v1 = vals[c_idx]
            v2 = s2["values"][c_idx]
            diff_val = abs(v1 - v2)
            questions.append(
                {
                    "id": new_question_id(),
                    "image_id": image.id,
                    "category": "bar_chart",
                    "question_text": f"What is the absolute difference between '{s_name}' and '{s2['name']}' in '{c_name}'?",
                    "expected_answer": str(diff_val),
                    "difficulty": "medium",
                    "reasoning_type": "comparison",
                    "verification_spec": {
                        "op": "bar_abs_diff",
                        "cat_a": c_name,
                        "series_a": s_name,
                        "cat_b": c_name,
                        "series_b": s2["name"],
                        "answer_type": "numeric",
                        "unit": unit,
                    },
                }
            )
        else:
            diff_val = vals[max_idx] - vals[min_idx]
            questions.append(
                {
                    "id": new_question_id(),
                    "image_id": image.id,
                    "category": "bar_chart",
                    "question_text": f"What is the difference between the highest value ('{categories[max_idx]}') and the lowest value ('{categories[min_idx]}')?",
                    "expected_answer": str(diff_val),
                    "difficulty": "medium",
                    "reasoning_type": "comparison",
                    "verification_spec": {
                        "op": "bar_abs_diff",
                        "cat_a": categories[max_idx],
                        "series_a": s_name,
                        "cat_b": categories[min_idx],
                        "series_b": s_name,
                        "answer_type": "numeric",
                        "unit": unit,
                    },
                }
            )

        # 5. Mathematical reasoning (Medium/Hard)
        total_sum = sum(vals)
        questions.append(
            {
                "id": new_question_id(),
                "image_id": image.id,
                "category": "bar_chart",
                "question_text": (
                    f"What is the total sum of all values across all {x_label.lower()}s"
                    + (f" for '{s_name}'" if multi_series else "")
                    + "?"
                ),
                "expected_answer": str(total_sum),
                "difficulty": "medium",
                "reasoning_type": "mathematical_reasoning",
                "verification_spec": {
                    "op": "bar_sum_series",
                    "series": s_name,
                    "answer_type": "numeric",
                    "unit": unit,
                },
            }
        )

        # 6. Trend analysis (Medium)
        first_v, last_v = vals[0], vals[-1]
        pct_change = round(((last_v - first_v) / first_v) * 100, 2) if first_v != 0 else 0.0
        questions.append(
            {
                "id": new_question_id(),
                "image_id": image.id,
                "category": "bar_chart",
                "question_text": (
                    f"What is the percentage change from '{categories[0]}' to '{categories[-1]}'"
                    + (f" for '{s_name}'" if multi_series else "")
                    + "? (Round to 2 decimal places, include % sign)"
                ),
                "expected_answer": f"{pct_change:.2f}%",
                "difficulty": "hard",
                "reasoning_type": "trend_analysis",
                "verification_spec": {
                    "op": "bar_pct_change",
                    "cat_start": categories[0],
                    "cat_end": categories[-1],
                    "series": s_name,
                    "answer_type": "percentage",
                    "unit": "%",
                },
            }
        )

        # 7. Relationship understanding (Hard)
        if multi_series or stacked:
            cat_idx = rng.randrange(len(categories))
            cat_name = categories[cat_idx]
            cat_total = sum(s["values"][cat_idx] for s in series_list)
            share = round((series_list[0]["values"][cat_idx] / cat_total) * 100, 2) if cat_total else 0.0
            questions.append(
                {
                    "id": new_question_id(),
                    "image_id": image.id,
                    "category": "bar_chart",
                    "question_text": (
                        f"In '{cat_name}', what percentage of the combined total across all series does '{s_name}' represent? "
                        "(Round to 2 decimal places)"
                    ),
                    "expected_answer": f"{share:.2f}%",
                    "difficulty": "hard",
                    "reasoning_type": "relationship_understanding",
                    "verification_spec": {
                        "op": "bar_series_share_in_category",
                        "category": cat_name,
                        "series": s_name,
                        "answer_type": "percentage",
                        "unit": "%",
                    },
                }
            )
        else:
            avg_val = round(sum(vals) / len(vals), 2)
            above_avg = sum(1 for v in vals if v > avg_val)
            questions.append(
                {
                    "id": new_question_id(),
                    "image_id": image.id,
                    "category": "bar_chart",
                    "question_text": f"How many {x_label.lower()}s have values above the average across all {x_label.lower()}s?",
                    "expected_answer": str(above_avg),
                    "difficulty": "hard",
                    "reasoning_type": "relationship_understanding",
                    "verification_spec": {
                        "op": "bar_count_above_mean",
                        "series": s_name,
                        "answer_type": "numeric",
                    },
                }
            )

        # 8. Multi-step reasoning (Hard)
        if multi_series:
            totals_per_cat = [
                (categories[i], sum(s["values"][i] for s in series_list))
                for i in range(len(categories))
            ]
            best_cat, best_total = max(totals_per_cat, key=lambda item: item[1])
            questions.append(
                {
                    "id": new_question_id(),
                    "image_id": image.id,
                    "category": "bar_chart",
                    "question_text": f"Which {x_label.lower()} has the highest combined total across all series, and what is that total? (Format: Category: Total)",
                    "expected_answer": f"{best_cat}: {best_total}",
                    "difficulty": "hard",
                    "reasoning_type": "multi_step_reasoning",
                    "verification_spec": {
                        "op": "bar_max_combined_category",
                        "answer_type": "text",
                    },
                }
            )
        else:
            ranked = sorted(zip(categories, vals), key=lambda x: x[1], reverse=True)
            second_cat, second_val = ranked[1]
            questions.append(
                {
                    "id": new_question_id(),
                    "image_id": image.id,
                    "category": "bar_chart",
                    "question_text": f"Which {x_label.lower()} has the second-highest value, and what is the difference between the highest and second-highest values? (Format: Category, Difference)",
                    "expected_answer": f"{second_cat}, {ranked[0][1] - second_val}",
                    "difficulty": "hard",
                    "reasoning_type": "multi_step_reasoning",
                    "verification_spec": {
                        "op": "bar_second_highest_and_gap",
                        "series": s_name,
                        "answer_type": "text",
                    },
                }
            )

        return questions

    def _generate_pie_chart_questions(
        self, image: ImageRecord, data: Dict[str, Any], target_diff: str
    ) -> List[Dict[str, Any]]:
        rng = random.Random(hash(image.id) & 0xFFFFFFFF)
        categories: List[str] = data["categories"]
        values: List[float] = data["values"]
        total_v = sum(values)
        percentages: List[float] = [round((v / total_v) * 100.0, 1) for v in values]
        unit: str = data.get("unit", "%")

        max_idx = max(range(len(values)), key=lambda i: values[i])
        min_idx = min(range(len(values)), key=lambda i: values[i])
        pick_idx = rng.randrange(len(categories))
        sorted_pcts = sorted(percentages, reverse=True)
        questions: List[Dict[str, Any]] = []

        # 1. Object identification (Easy)
        questions.append(
            {
                "id": new_question_id(),
                "image_id": image.id,
                "category": "pie_chart",
                "question_text": "Which category represents the largest share in the pie chart?",
                "expected_answer": categories[max_idx],
                "difficulty": "easy",
                "reasoning_type": "object_identification",
                "verification_spec": {"op": "pie_argmax", "answer_type": "text"},
            }
        )

        # 2. Value extraction (Easy)
        questions.append(
            {
                "id": new_question_id(),
                "image_id": image.id,
                "category": "pie_chart",
                "question_text": f"What percentage share does '{categories[pick_idx]}' account for in the pie chart?",
                "expected_answer": f"{percentages[pick_idx]:.1f}%",
                "difficulty": "easy",
                "reasoning_type": "value_extraction",
                "verification_spec": {
                    "op": "pie_pct",
                    "category": categories[pick_idx],
                    "answer_type": "percentage",
                    "unit": "%",
                },
            }
        )

        # 3. Counting (Medium)
        thresh_pct = 20.0
        cnt_above = sum(1 for p in percentages if p > thresh_pct)
        questions.append(
            {
                "id": new_question_id(),
                "image_id": image.id,
                "category": "pie_chart",
                "question_text": "How many categories have a percentage share strictly greater than 20%?",
                "expected_answer": str(cnt_above),
                "difficulty": "medium",
                "reasoning_type": "counting",
                "verification_spec": {
                    "op": "pie_count_above_pct",
                    "threshold": thresh_pct,
                    "answer_type": "numeric",
                },
            }
        )

        # 4. Comparison (Medium)
        diff_pct = round(percentages[max_idx] - percentages[min_idx], 1)
        questions.append(
            {
                "id": new_question_id(),
                "image_id": image.id,
                "category": "pie_chart",
                "question_text": (
                    f"What is the percentage-point difference between the largest slice ('{categories[max_idx]}') "
                    f"and the smallest slice ('{categories[min_idx]}')?"
                ),
                "expected_answer": f"{diff_pct:.1f}%",
                "difficulty": "medium",
                "reasoning_type": "comparison",
                "verification_spec": {
                    "op": "pie_diff_pct",
                    "answer_type": "percentage",
                    "unit": "%",
                },
            }
        )

        # 5. Mathematical reasoning (Medium/Hard)
        top2_sum = round(sorted_pcts[0] + sorted_pcts[1], 1)
        questions.append(
            {
                "id": new_question_id(),
                "image_id": image.id,
                "category": "pie_chart",
                "question_text": "What is the combined percentage share of the two largest categories?",
                "expected_answer": f"{top2_sum:.1f}%",
                "difficulty": "hard",
                "reasoning_type": "mathematical_reasoning",
                "verification_spec": {
                    "op": "pie_combined_top2",
                    "answer_type": "percentage",
                    "unit": "%",
                },
            }
        )

        # 6. Relationship understanding (Hard)
        ratio = round(values[max_idx] / values[min_idx], 2) if values[min_idx] else 0.0
        questions.append(
            {
                "id": new_question_id(),
                "image_id": image.id,
                "category": "pie_chart",
                "question_text": (
                    f"Approximately how many times larger is '{categories[max_idx]}' compared to '{categories[min_idx]}'? "
                    "(Round to 2 decimal places)"
                ),
                "expected_answer": f"{ratio:.2f}",
                "difficulty": "hard",
                "reasoning_type": "relationship_understanding",
                "verification_spec": {"op": "pie_ratio", "answer_type": "numeric"},
            }
        )

        # 7. Multi-step reasoning (Hard)
        if unit != "%":
            total_val = data["total"]
            questions.append(
                {
                    "id": new_question_id(),
                    "image_id": image.id,
                    "category": "pie_chart",
                    "question_text": f"What is the total combined value across all categories in the pie chart (in {unit})?",
                    "expected_answer": str(total_val),
                    "difficulty": "hard",
                    "reasoning_type": "multi_step_reasoning",
                    "verification_spec": {"op": "pie_total", "answer_type": "numeric", "unit": unit},
                }
            )
        else:
            questions.append(
                {
                    "id": new_question_id(),
                    "image_id": image.id,
                    "category": "pie_chart",
                    "question_text": "Which category has the smallest share, and what is its percentage? (Format: Category, XX.X%)",
                    "expected_answer": f"{categories[min_idx]}, {percentages[min_idx]:.1f}%",
                    "difficulty": "medium",
                    "reasoning_type": "multi_step_reasoning",
                    "verification_spec": {"op": "pie_min_and_pct", "answer_type": "text"},
                }
            )

        return questions

    def _generate_line_graph_questions(
        self, image: ImageRecord, data: Dict[str, Any], target_diff: str
    ) -> List[Dict[str, Any]]:
        rng = random.Random(hash(image.id) & 0xFFFFFFFF)
        x_values: List[str] = data["x_values"]
        series_list: List[Dict[str, Any]] = data["series"]
        intersections: List[Dict[str, Any]] = data.get("intersections", [])
        x_label = data.get("x_label", "Point")
        unit = data.get("unit", "")
        s0 = series_list[0]
        s_name = s0["name"]
        vals = s0["values"]
        questions: List[Dict[str, Any]] = []

        max_idx = max(range(len(vals)), key=lambda i: vals[i])
        min_idx = min(range(len(vals)), key=lambda i: vals[i])
        pick_idx = rng.randrange(len(x_values))

        # 1. Object identification (Easy)
        questions.append(
            {
                "id": new_question_id(),
                "image_id": image.id,
                "category": "line_graph",
                "question_text": f"At which {x_label.lower()} does '{s_name}' reach its peak (highest) value?",
                "expected_answer": x_values[max_idx],
                "difficulty": "easy",
                "reasoning_type": "object_identification",
                "verification_spec": {"op": "line_peak_x", "series": s_name, "answer_type": "text"},
            }
        )

        # 2. Value extraction (Easy)
        questions.append(
            {
                "id": new_question_id(),
                "image_id": image.id,
                "category": "line_graph",
                "question_text": f"What is the value of '{s_name}' at '{x_values[pick_idx]}'?",
                "expected_answer": str(vals[pick_idx]),
                "difficulty": "easy",
                "reasoning_type": "value_extraction",
                "verification_spec": {
                    "op": "line_value",
                    "series": s_name,
                    "x_val": x_values[pick_idx],
                    "answer_type": "numeric",
                    "unit": unit,
                },
            }
        )

        # 3. Counting (Medium)
        inc_count = sum(1 for i in range(len(vals) - 1) if vals[i + 1] > vals[i])
        questions.append(
            {
                "id": new_question_id(),
                "image_id": image.id,
                "category": "line_graph",
                "question_text": f"In how many consecutive intervals does '{s_name}' strictly increase?",
                "expected_answer": str(inc_count),
                "difficulty": "medium",
                "reasoning_type": "counting",
                "verification_spec": {"op": "line_count_increases", "series": s_name, "answer_type": "numeric"},
            }
        )

        # 4. Comparison (Medium)
        val_range = vals[max_idx] - vals[min_idx]
        questions.append(
            {
                "id": new_question_id(),
                "image_id": image.id,
                "category": "line_graph",
                "question_text": f"What is the difference between the peak value and the minimum value for '{s_name}'?",
                "expected_answer": str(val_range),
                "difficulty": "medium",
                "reasoning_type": "comparison",
                "verification_spec": {"op": "line_range", "series": s_name, "answer_type": "numeric", "unit": unit},
            }
        )

        # 5. Trend analysis (Medium/Hard)
        net_change = vals[-1] - vals[0]
        questions.append(
            {
                "id": new_question_id(),
                "image_id": image.id,
                "category": "line_graph",
                "question_text": f"What is the net change in '{s_name}' from '{x_values[0]}' to '{x_values[-1]}'?",
                "expected_answer": str(net_change),
                "difficulty": "medium",
                "reasoning_type": "trend_analysis",
                "verification_spec": {"op": "line_net_change", "series": s_name, "answer_type": "numeric", "unit": unit},
            }
        )

        # 6. Mathematical reasoning (Hard)
        avg_val = round(sum(vals) / len(vals), 2)
        questions.append(
            {
                "id": new_question_id(),
                "image_id": image.id,
                "category": "line_graph",
                "question_text": f"What is the average value of '{s_name}' across all {len(x_values)} time points? (Round to 2 decimal places)",
                "expected_answer": f"{avg_val:.2f}",
                "difficulty": "hard",
                "reasoning_type": "mathematical_reasoning",
                "verification_spec": {"op": "line_mean", "series": s_name, "answer_type": "numeric", "unit": unit},
            }
        )

        # 7. Relationship understanding / Intersection (Hard)
        if intersections:
            inter = intersections[0]
            questions.append(
                {
                    "id": new_question_id(),
                    "image_id": image.id,
                    "category": "line_graph",
                    "question_text": (
                        f"At which {x_label.lower()} do '{inter['series_a']}' and '{inter['series_b']}' "
                        "intersect (share the exact same value)?"
                    ),
                    "expected_answer": inter["x_label"],
                    "difficulty": "hard",
                    "reasoning_type": "relationship_understanding",
                    "verification_spec": {
                        "op": "line_intersection",
                        "series_a": inter["series_a"],
                        "series_b": inter["series_b"],
                        "answer_type": "text",
                    },
                }
            )

        # 8. Multi-step reasoning (Hard)
        if len(series_list) >= 2:
            s1 = series_list[1]
            gaps = [(x_values[i], abs(vals[i] - s1["values"][i])) for i in range(len(x_values))]
            max_x, max_gap = max(gaps, key=lambda item: item[1])
            questions.append(
                {
                    "id": new_question_id(),
                    "image_id": image.id,
                    "category": "line_graph",
                    "question_text": (
                        f"At which {x_label.lower()} is the absolute gap between '{s_name}' and '{s1['name']}' "
                        "largest, and what is that gap? (Format: Label, Gap)"
                    ),
                    "expected_answer": f"{max_x}, {max_gap}",
                    "difficulty": "hard",
                    "reasoning_type": "multi_step_reasoning",
                    "verification_spec": {
                        "op": "line_max_gap",
                        "series_a": s_name,
                        "series_b": s1["name"],
                        "answer_type": "text",
                    },
                }
            )

        return questions

    def _generate_data_table_questions(
        self, image: ImageRecord, data: Dict[str, Any], target_diff: str
    ) -> List[Dict[str, Any]]:
        rng = random.Random(hash(image.id) & 0xFFFFFFFF)
        headers: List[str] = data["headers"]
        rows: List[List[Any]] = data["rows"]
        numeric_cols: List[str] = data["numeric_columns"]
        row_header = headers[0]
        questions: List[Dict[str, Any]] = []

        # Pick a numeric column without missing values when possible, or handle None safely
        col_name = rng.choice(numeric_cols)
        col_idx = headers.index(col_name)
        valid_pairs = [(r[0], r[col_idx]) for r in rows if r[col_idx] is not None]

        # 1. Object identification (Easy)
        best_row, _ = max(valid_pairs, key=lambda x: x[1])
        worst_row, _ = min(valid_pairs, key=lambda x: x[1])
        questions.append(
            {
                "id": new_question_id(),
                "image_id": image.id,
                "category": "data_table",
                "question_text": f"Which {row_header.lower()} has the highest '{col_name}' in the table?",
                "expected_answer": str(best_row),
                "difficulty": "easy",
                "reasoning_type": "object_identification",
                "verification_spec": {"op": "table_argmax_col", "column": col_name, "answer_type": "text"},
            }
        )

        # 2. Value extraction (Easy)
        pick_row_name, pick_val = rng.choice(valid_pairs)
        questions.append(
            {
                "id": new_question_id(),
                "image_id": image.id,
                "category": "data_table",
                "question_text": f"What is the '{col_name}' value for '{pick_row_name}'?",
                "expected_answer": str(pick_val),
                "difficulty": "easy",
                "reasoning_type": "value_extraction",
                "verification_spec": {
                    "op": "table_cell",
                    "row_name": str(pick_row_name),
                    "column": col_name,
                    "answer_type": "numeric",
                },
            }
        )

        # 3. Counting (Medium)
        missing_count = sum(1 for r in rows for cell in r if cell is None)
        if missing_count > 0:
            questions.append(
                {
                    "id": new_question_id(),
                    "image_id": image.id,
                    "category": "data_table",
                    "question_text": "How many missing ('N/A') entries appear in the entire table?",
                    "expected_answer": str(missing_count),
                    "difficulty": "medium",
                    "reasoning_type": "counting",
                    "verification_spec": {"op": "table_count_missing", "answer_type": "numeric"},
                }
            )
        else:
            vals_col = [v for _, v in valid_pairs]
            mid_val = sorted(vals_col)[len(vals_col) // 2]
            cnt_gt = sum(1 for _, v in valid_pairs if v > mid_val)
            questions.append(
                {
                    "id": new_question_id(),
                    "image_id": image.id,
                    "category": "data_table",
                    "question_text": f"How many {row_header.lower()}s have '{col_name}' strictly greater than {mid_val}?",
                    "expected_answer": str(cnt_gt),
                    "difficulty": "medium",
                    "reasoning_type": "counting",
                    "verification_spec": {
                        "op": "table_count_above",
                        "column": col_name,
                        "threshold": mid_val,
                        "answer_type": "numeric",
                    },
                }
            )

        # 4. Comparison (Medium)
        r_a, v_a = valid_pairs[0]
        r_b, v_b = valid_pairs[-1]
        if r_a == r_b and len(valid_pairs) > 1:
            r_b, v_b = valid_pairs[1]
        diff_val = round(abs(v_a - v_b), 2)
        diff_str = str(int(diff_val)) if float(diff_val).is_integer() else f"{diff_val:.2f}"
        questions.append(
            {
                "id": new_question_id(),
                "image_id": image.id,
                "category": "data_table",
                "question_text": f"What is the absolute difference in '{col_name}' between '{r_a}' and '{r_b}'?",
                "expected_answer": diff_str,
                "difficulty": "medium",
                "reasoning_type": "comparison",
                "verification_spec": {
                    "op": "table_diff_rows",
                    "column": col_name,
                    "row_a": str(r_a),
                    "row_b": str(r_b),
                    "answer_type": "numeric",
                },
            }
        )

        # 5. Mathematical reasoning (Medium/Hard)
        col_sum = round(sum(v for _, v in valid_pairs), 2)
        sum_str = str(int(col_sum)) if float(col_sum).is_integer() else f"{col_sum:.2f}"
        questions.append(
            {
                "id": new_question_id(),
                "image_id": image.id,
                "category": "data_table",
                "question_text": f"What is the total sum of all available numeric values in column '{col_name}'?",
                "expected_answer": sum_str,
                "difficulty": "medium",
                "reasoning_type": "mathematical_reasoning",
                "verification_spec": {"op": "table_sum_col", "column": col_name, "answer_type": "numeric"},
            }
        )

        # 6. Multi-step reasoning (Hard)
        avg_val = round(col_sum / len(valid_pairs), 2)
        questions.append(
            {
                "id": new_question_id(),
                "image_id": image.id,
                "category": "data_table",
                "question_text": (
                    f"Which {row_header.lower()} has the lowest '{col_name}', and what is the average of '{col_name}' "
                    "across all non-missing rows? (Format: Name, Average_2_decimals)"
                ),
                "expected_answer": f"{worst_row}, {avg_val:.2f}",
                "difficulty": "hard",
                "reasoning_type": "multi_step_reasoning",
                "verification_spec": {"op": "table_min_and_mean", "column": col_name, "answer_type": "text"},
            }
        )

        return questions

    def _generate_flowchart_questions(
        self, image: ImageRecord, data: Dict[str, Any], target_diff: str
    ) -> List[Dict[str, Any]]:
        nodes: List[Dict[str, Any]] = data["nodes"]
        edges: List[Dict[str, Any]] = data["edges"]
        scenarios: List[Dict[str, Any]] = data.get("scenarios", [])
        node_map = {n["id"]: n for n in nodes}
        questions: List[Dict[str, Any]] = []

        start_node = next((n for n in nodes if n["type"] == "terminal" and "start" in n["label"].lower()), nodes[0])
        decision_nodes = [n for n in nodes if n["type"] == "decision"]

        # 1. Object identification (Easy)
        questions.append(
            {
                "id": new_question_id(),
                "image_id": image.id,
                "category": "flowchart",
                "question_text": "What is the label of the starting terminal node in this flowchart?",
                "expected_answer": start_node["label"],
                "difficulty": "easy",
                "reasoning_type": "object_identification",
                "verification_spec": {"op": "flow_start_label", "answer_type": "text"},
            }
        )

        # 2. Counting decision nodes (Easy)
        questions.append(
            {
                "id": new_question_id(),
                "image_id": image.id,
                "category": "flowchart",
                "question_text": "How many decision (diamond-shaped) nodes are present in the flowchart?",
                "expected_answer": str(len(decision_nodes)),
                "difficulty": "easy",
                "reasoning_type": "counting",
                "verification_spec": {"op": "flow_count_type", "node_type": "decision", "answer_type": "numeric"},
            }
        )

        # 3. Counting total nodes (Medium)
        questions.append(
            {
                "id": new_question_id(),
                "image_id": image.id,
                "category": "flowchart",
                "question_text": "How many total nodes (including start, process, decision, and end nodes) are in this flowchart?",
                "expected_answer": str(len(nodes)),
                "difficulty": "medium",
                "reasoning_type": "counting",
                "verification_spec": {"op": "flow_count_all", "answer_type": "numeric"},
            }
        )

        # 4. Relationship understanding (Medium)
        if decision_nodes:
            d_node = decision_nodes[0]
            yes_edge = next((e for e in edges if e["from"] == d_node["id"] and e["condition"].lower() == "yes"), None)
            if yes_edge:
                target_label = node_map[yes_edge["to"]]["label"]
                questions.append(
                    {
                        "id": new_question_id(),
                        "image_id": image.id,
                        "category": "flowchart",
                        "question_text": f"From the decision '{d_node['label']}', which node does the 'Yes' branch point to directly?",
                        "expected_answer": target_label,
                        "difficulty": "medium",
                        "reasoning_type": "relationship_understanding",
                        "verification_spec": {
                            "op": "flow_branch_target",
                            "from_node_id": d_node["id"],
                            "condition": "Yes",
                            "answer_type": "text",
                        },
                    }
                )

        # 5 & 6. Multi-step reasoning (Hard) - Scenario path traversal
        for idx, scen in enumerate(scenarios[:2]):
            questions.append(
                {
                    "id": new_question_id(),
                    "image_id": image.id,
                    "category": "flowchart",
                    "question_text": (
                        f"Tracing the flowchart under the condition ({scen['description']}), "
                        "which action/process step is executed before reaching the end?"
                    ),
                    "expected_answer": scen["expected_outcome"],
                    "difficulty": "hard",
                    "reasoning_type": "multi_step_reasoning",
                    "verification_spec": {
                        "op": "flow_trace_outcome",
                        "decisions": scen["decisions"],
                        "answer_type": "text",
                    },
                }
            )
            if idx == 0:
                questions.append(
                    {
                        "id": new_question_id(),
                        "image_id": image.id,
                        "category": "flowchart",
                        "question_text": (
                            f"How many nodes are visited in total from Start to the terminal node when {scen['description']}?"
                        ),
                        "expected_answer": str(len(scen["expected_path"])),
                        "difficulty": "hard",
                        "reasoning_type": "multi_step_reasoning",
                        "verification_spec": {
                            "op": "flow_trace_length",
                            "decisions": scen["decisions"],
                            "answer_type": "numeric",
                        },
                    }
                )

        return questions

