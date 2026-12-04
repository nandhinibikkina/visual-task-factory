"""Independent Python-based programmatic verification engine."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class VerificationOutcome:
    reference_answer: str
    answer_type: str
    unit: Optional[str]
    verification_result: bool
    validation_status: str  # verified | corrected | failed | pending_manual_review | manually_verified
    explanation: str
    error_details: Optional[str] = None
    verified_by: str = "python_verification_engine_v1"
    is_ground_truth_verified: bool = True
    verification_source: str = "programmatic_engine"


def _answers_equivalent(expected: str, computed: str, answer_type: str) -> bool:
    e_norm = expected.strip().lower()
    c_norm = computed.strip().lower()
    if e_norm == c_norm:
        return True
    if answer_type in ("numeric", "percentage"):
        try:
            e_num = float(e_norm.replace("%", "").replace(",", "").strip())
            c_num = float(c_norm.replace("%", "").replace(",", "").strip())
            return abs(e_num - c_num) < 1e-4
        except ValueError:
            return False
    return False


class VerificationEngine:
    """Calculates and validates ground-truth answers purely from ImageSourceDataset."""

    def verify_question(
        self,
        question_expected: str,
        source_mode: str,
        structured_data: Optional[Dict[str, Any]],
        verification_spec: Optional[Dict[str, Any]],
    ) -> VerificationOutcome:
        if source_mode == "uploaded" or structured_data is None:
            return VerificationOutcome(
                reference_answer=question_expected,
                answer_type="text",
                unit=None,
                verification_result=False,
                validation_status="pending_manual_review",
                explanation=(
                    "This image was uploaded by a user without structured ground-truth source data. "
                    "A human reviewer must independently verify and approve the reference answer."
                ),
                error_details="No structured source dataset available for programmatic verification.",
                verified_by="pending_human_review",
                is_ground_truth_verified=False,
                verification_source="unverified",
            )

        if not verification_spec or "op" not in verification_spec:
            return VerificationOutcome(
                reference_answer=question_expected,
                answer_type="text",
                unit=None,
                verification_result=False,
                validation_status="failed",
                explanation="Missing verification specification for programmatic evaluation.",
                error_details="verification_spec is missing or lacks 'op' field.",
                is_ground_truth_verified=False,
                verification_source="unverified",
            )

        op = verification_spec["op"]
        try:
            if op.startswith("bar_"):
                ref_ans, ans_type, unit, explanation = self._verify_bar_op(
                    op, structured_data, verification_spec
                )
            elif op.startswith("pie_"):
                ref_ans, ans_type, unit, explanation = self._verify_pie_op(
                    op, structured_data, verification_spec
                )
            elif op.startswith("line_"):
                ref_ans, ans_type, unit, explanation = self._verify_line_op(
                    op, structured_data, verification_spec
                )
            elif op.startswith("table_"):
                ref_ans, ans_type, unit, explanation = self._verify_table_op(
                    op, structured_data, verification_spec
                )
            elif op.startswith("flow_"):
                ref_ans, ans_type, unit, explanation = self._verify_flowchart_op(
                    op, structured_data, verification_spec
                )
            else:
                raise ValueError(f"Unsupported verification operation: {op}")
        except Exception as exc:
            return VerificationOutcome(
                reference_answer=question_expected,
                answer_type=verification_spec.get("answer_type", "text"),
                unit=verification_spec.get("unit"),
                verification_result=False,
                validation_status="failed",
                explanation=f"Verification failed during execution of '{op}'.",
                error_details=str(exc),
                is_ground_truth_verified=False,
                verification_source="unverified",
            )

        matches = _answers_equivalent(question_expected, ref_ans, ans_type)
        if matches:
            return VerificationOutcome(
                reference_answer=ref_ans,
                answer_type=ans_type,
                unit=unit,
                verification_result=True,
                validation_status="verified",
                explanation=explanation,
                error_details=None,
                is_ground_truth_verified=True,
                verification_source="programmatic_engine",
            )
        else:
            return VerificationOutcome(
                reference_answer=ref_ans,
                answer_type=ans_type,
                unit=unit,
                verification_result=False,
                validation_status="corrected",
                explanation=explanation,
                error_details=(
                    f"Expected answer '{question_expected}' did not match independently "
                    f"calculated answer '{ref_ans}'. Ground truth updated to verified value."
                ),
                is_ground_truth_verified=True,
                verification_source="programmatic_engine",
            )

    def _get_bar_series(self, data: Dict[str, Any], series_name: str) -> List[float]:
        for s in data.get("series", []):
            if s["name"] == series_name:
                return s["values"]
        raise ValueError(f"Series '{series_name}' not found in bar chart dataset.")

    def _verify_bar_op(
        self, op: str, data: Dict[str, Any], spec: Dict[str, Any]
    ) -> Tuple[str, str, Optional[str], str]:
        categories: List[str] = data["categories"]
        series_list: List[Dict[str, Any]] = data["series"]
        unit: Optional[str] = spec.get("unit") or data.get("unit")
        ans_type: str = spec.get("answer_type", "text")

        if op == "bar_argmax":
            vals = self._get_bar_series(data, spec["series"])
            idx = max(range(len(vals)), key=lambda i: vals[i])
            pairs = ", ".join(f"{c}={v}" for c, v in zip(categories, vals))
            return (
                categories[idx],
                "text",
                None,
                f"Inspected series '{spec['series']}' values [{pairs}]. Maximum is {vals[idx]} at '{categories[idx]}'.",
            )

        if op == "bar_value":
            vals = self._get_bar_series(data, spec["series"])
            cat = spec["category"]
            idx = categories.index(cat)
            val = vals[idx]
            return (
                str(val),
                "numeric",
                unit,
                f"Looked up category '{cat}' in series '{spec['series']}' from source dataset: value = {val}.",
            )

        if op == "bar_count_above":
            vals = self._get_bar_series(data, spec["series"])
            threshold = spec["threshold"]
            matched = [(c, v) for c, v in zip(categories, vals) if v > threshold]
            return (
                str(len(matched)),
                "numeric",
                None,
                f"Counted categories in '{spec['series']}' with value > {threshold}: {[f'{c}({v})' for c, v in matched]} -> count = {len(matched)}.",
            )

        if op == "bar_abs_diff":
            vals_a = self._get_bar_series(data, spec["series_a"])
            vals_b = self._get_bar_series(data, spec["series_b"])
            va = vals_a[categories.index(spec["cat_a"])]
            vb = vals_b[categories.index(spec["cat_b"])]
            diff = abs(va - vb)
            return (
                str(diff),
                "numeric",
                unit,
                f"Computed |{spec['series_a']}[{spec['cat_a']}] ({va}) - {spec['series_b']}[{spec['cat_b']}] ({vb})| = {diff}.",
            )

        if op == "bar_sum_series":
            vals = self._get_bar_series(data, spec["series"])
            total = sum(vals)
            return (
                str(total),
                "numeric",
                unit,
                f"Summed all values in series '{spec['series']}': {' + '.join(str(v) for v in vals)} = {total}.",
            )

        if op == "bar_pct_change":
            vals = self._get_bar_series(data, spec["series"])
            v_start = vals[categories.index(spec["cat_start"])]
            v_end = vals[categories.index(spec["cat_end"])]
            if v_start == 0:
                raise ValueError("Cannot compute percentage change with starting value 0.")
            pct = round(((v_end - v_start) / v_start) * 100.0, 2)
            return (
                f"{pct:.2f}%",
                "percentage",
                "%",
                f"Calculated (({v_end} - {v_start}) / {v_start}) * 100 = {pct:.2f}%.",
            )

        if op == "bar_series_share_in_category":
            idx = categories.index(spec["category"])
            vals_s = self._get_bar_series(data, spec["series"])
            s_val = vals_s[idx]
            cat_total = sum(s["values"][idx] for s in series_list)
            if cat_total == 0:
                raise ValueError("Category total is 0; cannot calculate percentage share.")
            pct = round((s_val / cat_total) * 100.0, 2)
            return (
                f"{pct:.2f}%",
                "percentage",
                "%",
                f"In '{spec['category']}', '{spec['series']}' = {s_val} out of combined total {cat_total}. Share = ({s_val}/{cat_total})*100 = {pct:.2f}%.",
            )

        if op == "bar_count_above_mean":
            vals = self._get_bar_series(data, spec["series"])
            mean_v = sum(vals) / len(vals)
            matched = [(c, v) for c, v in zip(categories, vals) if v > mean_v]
            return (
                str(len(matched)),
                "numeric",
                None,
                f"Mean of '{spec['series']}' is {mean_v:.2f}. Values strictly above mean: {[f'{c}({v})' for c, v in matched]} -> count = {len(matched)}.",
            )

        if op == "bar_max_combined_category":
            totals = [
                (categories[i], sum(s["values"][i] for s in series_list))
                for i in range(len(categories))
            ]
            best_cat, best_total = max(totals, key=lambda item: item[1])
            summary = ", ".join(f"{c}={t}" for c, t in totals)
            return (
                f"{best_cat}: {best_total}",
                ans_type,
                None,
                f"Summed across all series per category [{summary}]. Highest is {best_cat} with {best_total}.",
            )

        if op == "bar_second_highest_and_gap":
            vals = self._get_bar_series(data, spec["series"])
            ranked = sorted(zip(categories, vals), key=lambda x: x[1], reverse=True)
            if len(ranked) < 2:
                raise ValueError("Need at least 2 categories for second-highest calculation.")
            gap = ranked[0][1] - ranked[1][1]
            return (
                f"{ranked[1][0]}, {gap}",
                ans_type,
                None,
                f"Ranked values descending: {ranked}. Second-highest is '{ranked[1][0]}' ({ranked[1][1]}). Gap from '{ranked[0][0]}' ({ranked[0][1]}) is {gap}.",
            )

        raise ValueError(f"Unknown bar chart operation: {op}")

    def _verify_pie_op(self, op: str, data: Dict[str, Any], spec: Dict[str, Any]) -> Tuple[str, str, Optional[str], str]:
        categories: List[str] = data["categories"]
        values: List[float] = data["values"]
        total_v = sum(values)
        if total_v <= 0:
            raise ValueError("Pie chart total must be positive.")
        # Independently recompute percentages from raw values!
        pcts = [round((v / total_v) * 100.0, 1) for v in values]
        unit = spec.get("unit") or data.get("unit")

        if op == "pie_argmax":
            idx = max(range(len(values)), key=lambda i: values[i])
            return (
                categories[idx],
                "text",
                None,
                f"Compared raw slice values {dict(zip(categories, values))}. Largest slice is '{categories[idx]}' ({values[idx]}).",
            )

        if op == "pie_pct":
            idx = categories.index(spec["category"])
            return (
                f"{pcts[idx]:.1f}%",
                "percentage",
                "%",
                f"Recomputed share for '{spec['category']}': ({values[idx]} / {total_v}) * 100 = {pcts[idx]:.1f}%.",
            )

        if op == "pie_count_above_pct":
            thresh = float(spec["threshold"])
            matched = [(c, p) for c, p in zip(categories, pcts) if p > thresh]
            return (
                str(len(matched)),
                "numeric",
                None,
                f"Recomputed percentages {dict(zip(categories, pcts))}. Slices > {thresh}%: {[c for c, _ in matched]} -> count = {len(matched)}.",
            )

        if op == "pie_diff_pct":
            max_i = max(range(len(values)), key=lambda i: values[i])
            min_i = min(range(len(values)), key=lambda i: values[i])
            diff_p = round(pcts[max_i] - pcts[min_i], 1)
            return (
                f"{diff_p:.1f}%",
                "percentage",
                "%",
                f"Largest slice '{categories[max_i]}' = {pcts[max_i]:.1f}%, smallest '{categories[min_i]}' = {pcts[min_i]:.1f}%. Difference = {diff_p:.1f}%.",
            )

        if op == "pie_combined_top2":
            sorted_p = sorted(pcts, reverse=True)
            comb = round(sorted_p[0] + sorted_p[1], 1)
            return (
                f"{comb:.1f}%",
                "percentage",
                "%",
                f"Sorted slice percentages descending: {sorted_p}. Top 2 sum = {sorted_p[0]:.1f}% + {sorted_p[1]:.1f}% = {comb:.1f}%.",
            )

        if op == "pie_ratio":
            max_v = max(values)
            min_v = min(values)
            if min_v == 0:
                raise ValueError("Smallest slice is 0; cannot divide by zero.")
            ratio = round(max_v / min_v, 2)
            return (
                f"{ratio:.2f}",
                "numeric",
                None,
                f"Computed max/min ratio: {max_v} / {min_v} = {ratio:.2f}.",
            )

        if op == "pie_total":
            tot_str = str(int(total_v)) if float(total_v).is_integer() else f"{total_v:.2f}"
            return (
                tot_str,
                "numeric",
                unit,
                f"Summed raw slice values {values} = {tot_str}.",
            )

        if op == "pie_min_and_pct":
            min_i = min(range(len(values)), key=lambda i: values[i])
            return (
                f"{categories[min_i]}, {pcts[min_i]:.1f}%",
                "text",
                None,
                f"Smallest slice is '{categories[min_i]}' with {pcts[min_i]:.1f}%.",
            )

        raise ValueError(f"Unknown pie chart operation: {op}")

    def _verify_line_op(self, op: str, data: Dict[str, Any], spec: Dict[str, Any]) -> Tuple[str, str, Optional[str], str]:
        x_values: List[str] = data["x_values"]
        series_list: List[Dict[str, Any]] = data["series"]
        unit = spec.get("unit") or data.get("unit")

        def get_s(name: str) -> List[float]:
            for s in series_list:
                if s["name"] == name:
                    return s["values"]
            raise ValueError(f"Series '{name}' not found.")

        if op == "line_peak_x":
            vals = get_s(spec["series"])
            idx = max(range(len(vals)), key=lambda i: vals[i])
            return (
                x_values[idx],
                "text",
                None,
                f"Peak of '{spec['series']}' is {vals[idx]} occurring at '{x_values[idx]}'.",
            )

        if op == "line_value":
            vals = get_s(spec["series"])
            idx = x_values.index(spec["x_val"])
            return (
                str(vals[idx]),
                "numeric",
                unit,
                f"Value of '{spec['series']}' at '{spec['x_val']}' = {vals[idx]}.",
            )

        if op == "line_count_increases":
            vals = get_s(spec["series"])
            inc = [(x_values[i], x_values[i + 1]) for i in range(len(vals) - 1) if vals[i + 1] > vals[i]]
            return (
                str(len(inc)),
                "numeric",
                None,
                f"Increasing intervals in '{spec['series']}': {inc} -> count = {len(inc)}.",
            )

        if op == "line_range":
            vals = get_s(spec["series"])
            r = max(vals) - min(vals)
            return (
                str(r),
                "numeric",
                unit,
                f"Range = max({max(vals)}) - min({min(vals)}) = {r}.",
            )

        if op == "line_net_change":
            vals = get_s(spec["series"])
            net = vals[-1] - vals[0]
            return (
                str(net),
                "numeric",
                unit,
                f"Net change from {x_values[0]} ({vals[0]}) to {x_values[-1]} ({vals[-1]}) = {net}.",
            )

        if op == "line_mean":
            vals = get_s(spec["series"])
            mean_v = round(sum(vals) / len(vals), 2)
            return (
                f"{mean_v:.2f}",
                "numeric",
                unit,
                f"Mean of {vals} = {sum(vals)} / {len(vals)} = {mean_v:.2f}.",
            )

        if op == "line_intersection":
            va = get_s(spec["series_a"])
            vb = get_s(spec["series_b"])
            shared = [x_values[i] for i in range(len(x_values)) if va[i] == vb[i]]
            if not shared:
                raise ValueError("No exact intersection point found between series.")
            return (
                shared[0],
                "text",
                None,
                f"Compared '{spec['series_a']}' and '{spec['series_b']}': equal value {va[x_values.index(shared[0])]} at '{shared[0]}'.",
            )

        if op == "line_max_gap":
            va = get_s(spec["series_a"])
            vb = get_s(spec["series_b"])
            gaps = [(x_values[i], abs(va[i] - vb[i])) for i in range(len(x_values))]
            best_x, best_gap = max(gaps, key=lambda item: item[1])
            return (
                f"{best_x}, {best_gap}",
                "text",
                None,
                f"Absolute gaps per point: {gaps}. Largest gap is {best_gap} at '{best_x}'.",
            )

        raise ValueError(f"Unknown line graph operation: {op}")

    def _verify_table_op(self, op: str, data: Dict[str, Any], spec: Dict[str, Any]) -> Tuple[str, str, Optional[str], str]:
        headers: List[str] = data["headers"]
        rows: List[List[Any]] = data["rows"]

        if op == "table_count_missing":
            cnt = sum(1 for r in rows for cell in r if cell is None)
            return (
                str(cnt),
                "numeric",
                None,
                f"Scanned all {len(rows)} rows x {len(headers)} columns for missing (None/N/A) cells -> count = {cnt}.",
            )

        col_name = spec["column"]
        col_idx = headers.index(col_name)
        valid_pairs = [(str(r[0]), r[col_idx]) for r in rows if r[col_idx] is not None]

        if op == "table_argmax_col":
            best_row, best_val = max(valid_pairs, key=lambda x: x[1])
            return (
                best_row,
                "text",
                None,
                f"Scanned column '{col_name}' values {valid_pairs}. Maximum is {best_val} for '{best_row}'.",
            )

        if op == "table_cell":
            row_name = spec["row_name"]
            for r in rows:
                if str(r[0]) == row_name:
                    return (
                        str(r[col_idx]),
                        "numeric",
                        None,
                        f"Located row '{row_name}', column '{col_name}' -> value = {r[col_idx]}.",
                    )
            raise ValueError(f"Row '{row_name}' not found.")

        if op == "table_count_above":
            thresh = spec["threshold"]
            matched = [(rn, v) for rn, v in valid_pairs if v > thresh]
            return (
                str(len(matched)),
                "numeric",
                None,
                f"Rows with '{col_name}' > {thresh}: {matched} -> count = {len(matched)}.",
            )

        if op == "table_diff_rows":
            val_map = dict(valid_pairs)
            va = val_map[spec["row_a"]]
            vb = val_map[spec["row_b"]]
            diff = round(abs(va - vb), 2)
            diff_str = str(int(diff)) if float(diff).is_integer() else f"{diff:.2f}"
            return (
                diff_str,
                "numeric",
                None,
                f"Computed |{spec['row_a']} ({va}) - {spec['row_b']} ({vb})| = {diff_str}.",
            )

        if op == "table_sum_col":
            total = round(sum(v for _, v in valid_pairs), 2)
            tot_str = str(int(total)) if float(total).is_integer() else f"{total:.2f}"
            return (
                tot_str,
                "numeric",
                None,
                f"Summed non-missing values in '{col_name}': {[v for _, v in valid_pairs]} = {tot_str}.",
            )

        if op == "table_min_and_mean":
            worst_row, worst_val = min(valid_pairs, key=lambda x: x[1])
            mean_v = round(sum(v for _, v in valid_pairs) / len(valid_pairs), 2)
            return (
                f"{worst_row}, {mean_v:.2f}",
                "text",
                None,
                f"Minimum in '{col_name}' is '{worst_row}' ({worst_val}); mean across {len(valid_pairs)} valid rows = {mean_v:.2f}.",
            )

        raise ValueError(f"Unknown data table operation: {op}")

    def _verify_flowchart_op(self, op: str, data: Dict[str, Any], spec: Dict[str, Any]) -> Tuple[str, str, Optional[str], str]:
        nodes: List[Dict[str, Any]] = data["nodes"]
        edges: List[Dict[str, Any]] = data["edges"]
        node_map = {n["id"]: n for n in nodes}

        if op == "flow_start_label":
            start = next((n for n in nodes if n["type"] == "terminal" and "start" in n["label"].lower()), nodes[0])
            return (
                start["label"],
                "text",
                None,
                f"Identified starting terminal node {start['id']} with label '{start['label']}'.",
            )

        if op == "flow_count_type":
            ntype = spec["node_type"]
            matched = [n["id"] for n in nodes if n["type"] == ntype]
            return (
                str(len(matched)),
                "numeric",
                None,
                f"Counted nodes of type '{ntype}': {matched} -> count = {len(matched)}.",
            )

        if op == "flow_count_all":
            return (
                str(len(nodes)),
                "numeric",
                None,
                f"Total nodes in flowchart graph = {len(nodes)}.",
            )

        if op == "flow_branch_target":
            from_id = spec["from_node_id"]
            cond = spec["condition"].lower()
            for e in edges:
                if e["from"] == from_id and e["condition"].lower() == cond:
                    target_lbl = node_map[e["to"]]["label"]
                    return (
                        target_lbl,
                        "text",
                        None,
                        f"Followed edge {from_id} --({spec['condition']})--> {e['to']} ('{target_lbl}').",
                    )
            raise ValueError(f"No edge found from {from_id} with condition '{spec['condition']}'.")

        if op in ("flow_trace_outcome", "flow_trace_length"):
            decisions: Dict[str, str] = spec.get("decisions", {})
            start = next((n for n in nodes if n["type"] == "terminal" and "start" in n["label"].lower()), nodes[0])
            cur_id = start["id"]
            path = [cur_id]
            visited = {cur_id}
            while True:
                outgoing = [e for e in edges if e["from"] == cur_id]
                if not outgoing:
                    break
                if len(outgoing) == 1 and not outgoing[0].get("condition"):
                    nxt = outgoing[0]["to"]
                else:
                    dec_val = decisions.get(cur_id)
                    if dec_val is None:
                        raise ValueError(f"Missing decision input for node {cur_id}.")
                    matched_edge = next(
                        (e for e in outgoing if e["condition"].lower() == dec_val.lower()),
                        None,
                    )
                    if matched_edge is None:
                        raise ValueError(f"No outgoing branch matching '{dec_val}' from {cur_id}.")
                    nxt = matched_edge["to"]
                if nxt in visited:
                    raise ValueError("Cycle detected while traversing flowchart.")
                visited.add(nxt)
                path.append(nxt)
                cur_id = nxt

            if op == "flow_trace_length":
                return (
                    str(len(path)),
                    "numeric",
                    None,
                    f"Programmatically traversed flowchart path: {' -> '.join(path)} (length = {len(path)} nodes).",
                )

            # Find last non-terminal action node (or last node if ends directly at action)
            action_nodes = [node_map[nid] for nid in path if node_map[nid]["type"] == "process"]
            outcome_label = action_nodes[-1]["label"] if action_nodes else node_map[path[-1]]["label"]
            return (
                outcome_label,
                "text",
                None,
                f"Traversed path {' -> '.join(path)} under decisions {decisions}. Final action step reached: '{outcome_label}'.",
            )

        raise ValueError(f"Unknown flowchart operation: {op}")

