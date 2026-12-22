"""Validate Markov transition matrices and stationary distributions.

Run from the project root:
    python analysis/tv2_markov/markov_validation_v2.py

The probability CSV is written to 8 decimal places, so a 1e-7 tolerance
is used to avoid false CHECK results caused only by decimal rounding.
"""

from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path

STATES = ["Good", "Fair", "Weak", "Disconnected"]
TOL = 1e-7


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(f"Khong tim thay file: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def to_float(value: str | None) -> float:
    if value is None or value.strip() == "":
        return math.nan
    try:
        return float(value)
    except ValueError:
        return math.nan


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate Markov analysis outputs.")
    parser.add_argument(
        "--results-dir",
        default="results/tv2_kq",
        help="Directory containing the Markov CSV outputs.",
    )
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parents[2]
    results_dir = Path(args.results_dir)
    if not results_dir.is_absolute():
        results_dir = project_root / results_dir
    prob_path = results_dir / "markov_transition_probabilities.csv"
    stationary_path = results_dir / "markov_stationary_distribution.csv"

    prob_rows = read_csv(prob_path)
    stationary_rows = read_csv(stationary_path)

    required = {"group_type", "group_id", "from_state", *STATES}
    missing = required - set(prob_rows[0].keys()) if prob_rows else required
    if missing:
        raise ValueError(f"File transition probabilities thieu cot: {sorted(missing)}")

    # Index stationary probabilities by group and state.
    pi_lookup: dict[tuple[str, str], dict[str, float]] = {}
    for row in stationary_rows:
        key = (row["group_type"], row["group_id"])
        pi_lookup.setdefault(key, {})[row["state"]] = to_float(row.get("stationary_probability"))

    groups: dict[tuple[str, str], list[dict[str, str]]] = {}
    for row in prob_rows:
        key = (row["group_type"], row["group_id"])
        groups.setdefault(key, []).append(row)

    report: list[dict[str, str | int | float]] = []

    for (group_type, group_id), rows in sorted(groups.items()):
        by_state: dict[str, dict[str, str]] = {}
        duplicate_states: list[str] = []
        for row in rows:
            state = row.get("from_state", "")
            if state in by_state:
                duplicate_states.append(state)
            by_state[state] = row

        missing_states = [s for s in STATES if s not in by_state]
        matrix: list[list[float]] = []
        row_errors: list[float] = []
        empty_rows: list[str] = []
        invalid_rows: list[str] = []

        for state in STATES:
            row = by_state.get(state)
            if row is None:
                empty_rows.append(state)
                matrix.append([math.nan] * len(STATES))
                continue

            values = [to_float(row.get(col)) for col in STATES]
            if all(math.isnan(v) for v in values):
                empty_rows.append(state)
                matrix.append(values)
                continue

            if any(not math.isfinite(v) for v in values):
                invalid_rows.append(state)
                matrix.append(values)
                continue

            row_sum = sum(values)
            row_errors.append(abs(row_sum - 1.0))
            if abs(row_sum - 1.0) > TOL:
                invalid_rows.append(state)
            matrix.append(values)

        max_error = max(row_errors) if row_errors else math.nan

        # A complete transition matrix requires four observed outgoing rows.
        if duplicate_states or invalid_rows:
            transition_status = "FAIL"
        elif empty_rows:
            transition_status = "INCOMPLETE"
        else:
            transition_status = "PASS"

        stationary_status = "NOT_AVAILABLE_INCOMPLETE_MATRIX"
        stationary_error = math.nan
        stationary_sum_error = math.nan

        if transition_status == "PASS":
            pi_map = pi_lookup.get((group_type, group_id), {})
            pi = [pi_map.get(state, math.nan) for state in STATES]

            if not all(math.isfinite(v) for v in pi):
                stationary_status = "NOT_AVAILABLE_NO_UNIQUE_SOLUTION"
            elif any(v < -TOL for v in pi):
                stationary_status = "FAIL_INVALID_PI"
            else:
                stationary_sum_error = abs(sum(pi) - 1.0)
                pi_times_p = [
                    sum(pi[i] * matrix[i][j] for i in range(len(STATES)))
                    for j in range(len(STATES))
                ]
                stationary_error = max(
                    abs(pi_times_p[j] - pi[j]) for j in range(len(STATES))
                )
                if stationary_sum_error <= TOL and stationary_error <= TOL:
                    stationary_status = "PASS"
                else:
                    stationary_status = "CHECK"

        reason_parts = []
        if duplicate_states:
            reason_parts.append("DUPLICATE_ROWS=" + ",".join(sorted(set(duplicate_states))))
        if missing_states:
            reason_parts.append("MISSING_ROWS=" + ",".join(missing_states))
        if empty_rows:
            reason_parts.append("NO_OUTGOING_TRANSITIONS=" + ",".join(empty_rows))
        if invalid_rows:
            reason_parts.append("INVALID_ROW_SUM_OR_VALUES=" + ",".join(sorted(set(invalid_rows))))
        if transition_status == "PASS" and stationary_status == "NOT_AVAILABLE_NO_UNIQUE_SOLUTION":
            reason_parts.append("STATIONARY_DISTRIBUTION_NOT_AVAILABLE_IN_SOURCE_OUTPUT")
        if not reason_parts:
            reason_parts.append("OK")

        report.append({
            "group_type": group_type,
            "group_id": group_id,
            "transition_matrix_check": transition_status,
            "max_row_sum_error": "" if math.isnan(max_error) else f"{max_error:.12g}",
            "missing_or_empty_from_states": ",".join(empty_rows),
            "stationary_check": stationary_status,
            "stationary_error": "" if math.isnan(stationary_error) else f"{stationary_error:.12g}",
            "stationary_sum_error": "" if math.isnan(stationary_sum_error) else f"{stationary_sum_error:.12g}",
            "note": "; ".join(reason_parts),
        })

    output_path = results_dir / "markov_validation_report.csv"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    headers = list(report[0].keys()) if report else []
    with output_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        writer.writerows(report)

    def count_status(column: str) -> None:
        counts: dict[str, int] = {}
        for row in report:
            value = str(row[column])
            counts[value] = counts.get(value, 0) + 1
        print(f"\n{column}:")
        for key, value in sorted(counts.items()):
            print(f"  {key}: {value}")

    print("\nMARKOV VALIDATION V2 COMPLETED")
    print(f"Tolerance: {TOL:g}")
    count_status("transition_matrix_check")
    count_status("stationary_check")
    print(f"\nBao cao da luu: {output_path}")


if __name__ == "__main__":
    main()
