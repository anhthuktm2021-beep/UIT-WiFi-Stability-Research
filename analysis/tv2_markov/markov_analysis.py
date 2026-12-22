"""Markov-chain analysis for the UIT Wi-Fi stability project.

Input (default): data/processed/wifi_markov_internet.csv
Outputs (default): results/tv2_kq/

The script deliberately keeps undefined transition probabilities blank in CSV
when a state has no observed outgoing transitions. It never replaces these
values with zero or invents transition probabilities.
"""

from __future__ import annotations

import argparse
import csv
import math
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

STATES = ["Good", "Fair", "Weak", "Disconnected"]
REQUIRED_COLUMNS = {
    "session_id",
    "location_id",
    "time_slot",
    "sequence",
    "status",
    "timestamp",
}
MAX_TIMESTAMP_GAP_SECONDS = 1.5


def project_root() -> Path:
    """Return the project root from this script's location."""
    script_path = Path(__file__).resolve()
    return script_path.parents[2]


def load_data(path: Path) -> tuple[list[dict[str, Any]], dict[str, int], list[str]]:
    """Load, validate, and conservatively clean Markov input rows.

    Rows with invalid required values are skipped and counted. If a session has
    duplicate sequence numbers, every row at those ambiguous sequence numbers
    is excluded. This prevents accidentally creating false transitions.
    """
    if not path.exists():
        raise FileNotFoundError(
            f"Khong tim thay file dau vao: {path}\n"
            "Hay kiem tra data/processed/wifi_markov_internet.csv."
        )

    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        fieldnames = set(reader.fieldnames or [])
        missing = REQUIRED_COLUMNS - fieldnames
        if missing:
            raise ValueError(
                "File dau vao thieu cot bat buoc: " + ", ".join(sorted(missing))
            )
        raw_rows = list(reader)

    quality = {
        "input_rows": len(raw_rows),
        "removed_non_internet": 0,
        "removed_invalid_status": 0,
        "removed_invalid_sequence_or_id": 0,
        "removed_duplicate_sequence_rows": 0,
        "used_rows": 0,
        "sessions": 0,
        "locations": 0,
    }
    warnings: list[str] = []

    # The cleaned file should already contain Internet only. Filter defensively
    # when a target column is available.
    if "target" in fieldnames:
        internet_rows = []
        for row in raw_rows:
            if (row.get("target") or "").strip().lower() == "internet":
                internet_rows.append(row)
            else:
                quality["removed_non_internet"] += 1
        raw_rows = internet_rows
    else:
        warnings.append(
            "File khong co cot 'target'; script tin rang file nay da duoc loc Internet."
        )

    valid_rows: list[dict[str, Any]] = []
    for line_number, row in enumerate(raw_rows, start=2):
        session_id = (row.get("session_id") or "").strip()
        location_id = (row.get("location_id") or "").strip()
        time_slot = (row.get("time_slot") or "").strip()
        status = (row.get("status") or "").strip()

        if status not in STATES:
            quality["removed_invalid_status"] += 1
            continue

        try:
            sequence = int(str(row.get("sequence", "")).strip())
        except (TypeError, ValueError):
            quality["removed_invalid_sequence_or_id"] += 1
            continue

        try:
            timestamp = datetime.fromisoformat(str(row.get("timestamp", "")).strip())
        except ValueError as error:
            raise ValueError(
                f"Dong {line_number}: timestamp khong hop le "
                f"('{row.get('timestamp', '')}')"
            ) from error

        if not session_id or not location_id or not time_slot:
            quality["removed_invalid_sequence_or_id"] += 1
            continue

        valid_rows.append(
            {
                **row,
                "session_id": session_id,
                "location_id": location_id,
                "time_slot": time_slot,
                "sequence": sequence,
                "status": status,
                "_timestamp": timestamp,
            }
        )

    # A second row with the same (session_id, sequence) makes that instant
    # ambiguous. Exclude all rows for that instant; do not choose one arbitrarily.
    by_session: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in valid_rows:
        by_session[row["session_id"]].append(row)

    clean_rows: list[dict[str, Any]] = []
    duplicate_sequences_found = 0
    for session_id, session_rows in by_session.items():
        seq_counts = Counter(row["sequence"] for row in session_rows)
        duplicate_seq = {seq for seq, count in seq_counts.items() if count > 1}
        duplicate_rows = [row for row in session_rows if row["sequence"] in duplicate_seq]
        duplicate_sequences_found += len(duplicate_seq)
        quality["removed_duplicate_sequence_rows"] += len(duplicate_rows)
        clean_rows.extend(
            row for row in session_rows if row["sequence"] not in duplicate_seq
        )

    clean_rows.sort(key=lambda row: (row["session_id"], row["sequence"]))
    quality["used_rows"] = len(clean_rows)
    quality["sessions"] = len({row["session_id"] for row in clean_rows})
    quality["locations"] = len({row["location_id"] for row in clean_rows})

    if duplicate_sequences_found:
        warnings.append(
            f"Phat hien {duplicate_sequences_found} sequence bi trung trong cac session; "
            f"da loai {quality['removed_duplicate_sequence_rows']} dong tai cac sequence trung."
        )
    if quality["removed_invalid_status"]:
        warnings.append(
            f"Da bo {quality['removed_invalid_status']} dong co status khong thuoc {STATES}."
        )
    if quality["removed_invalid_sequence_or_id"]:
        warnings.append(
            f"Da bo {quality['removed_invalid_sequence_or_id']} dong co sequence/ID khong hop le."
        )

    if not clean_rows:
        raise ValueError("Khong con dong du lieu Internet hop le de phan tich.")

    return clean_rows, quality, warnings


def solve_linear_system(
    matrix: list[list[float]], vector: list[float], eps: float = 1e-10
) -> list[float] | None:
    """Solve Ax=b by Gaussian elimination with partial pivoting.

    Return None when the system is singular or numerically unstable.
    """
    n = len(vector)
    if n == 0 or len(matrix) != n or any(len(row) != n for row in matrix):
        return None

    augmented = [matrix[i][:] + [vector[i]] for i in range(n)]

    for col in range(n):
        pivot_row = max(range(col, n), key=lambda row: abs(augmented[row][col]))
        if abs(augmented[pivot_row][col]) < eps:
            return None

        augmented[col], augmented[pivot_row] = augmented[pivot_row], augmented[col]
        pivot_value = augmented[col][col]

        for j in range(col, n + 1):
            augmented[col][j] /= pivot_value

        for row in range(n):
            if row == col:
                continue
            factor = augmented[row][col]
            if abs(factor) < eps:
                continue
            for j in range(col, n + 1):
                augmented[row][j] -= factor * augmented[col][j]

    solution = [augmented[i][n] for i in range(n)]
    if any(not math.isfinite(value) for value in solution):
        return None
    return solution


def stationary_distribution(
    probabilities: list[list[float]],
) -> tuple[list[float] | None, str]:
    """Return unique stationary distribution, or None with an explanatory status.

    The solution satisfies pi P = pi and sum(pi)=1. A singular system means
    this method cannot establish a unique stationary distribution.
    """
    n = len(STATES)
    if len(probabilities) != n or any(len(row) != n for row in probabilities):
        return None, "INVALID_MATRIX_DIMENSIONS"

    for row in probabilities:
        if any(not math.isfinite(value) for value in row):
            return None, "MISSING_OUTGOING_TRANSITIONS"
        if any(value < -1e-10 for value in row):
            return None, "INVALID_NEGATIVE_PROBABILITY"
        if abs(sum(row) - 1.0) > 1e-8:
            return None, "ROWS_NOT_NORMALIZED"

    # Solve (P^T - I) pi = 0 and replace one dependent equation with sum(pi)=1.
    matrix = [
        [
            probabilities[column][row] - (1.0 if row == column else 0.0)
            for column in range(n)
        ]
        for row in range(n)
    ]
    vector = [0.0] * n
    matrix[-1] = [1.0] * n
    vector[-1] = 1.0

    solution = solve_linear_system(matrix, vector)
    if solution is None:
        return None, "NO_UNIQUE_STATIONARY_SOLUTION"

    # Tolerate tiny floating-point negatives only; substantial negatives are invalid.
    solution = [0.0 if -1e-9 <= value < 0 else value for value in solution]
    if any(value < 0 for value in solution):
        return None, "INVALID_STATIONARY_SOLUTION"

    total = sum(solution)
    if total <= 0 or not math.isfinite(total):
        return None, "INVALID_STATIONARY_SOLUTION"
    solution = [value / total for value in solution]

    # Verify normalization and the stationary equation numerically.
    residual = []
    for j in range(n):
        incoming = sum(solution[i] * probabilities[i][j] for i in range(n))
        residual.append(incoming - solution[j])
    if abs(sum(solution) - 1.0) > 1e-8 or max(abs(x) for x in residual) > 1e-7:
        return None, "STATIONARY_SOLUTION_FAILED_VALIDATION"

    return solution, "OK_UNIQUE_STATIONARY_DISTRIBUTION"


def analyze_group(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Estimate transition counts/probabilities within sessions for one group."""
    counts = [[0 for _ in STATES] for _ in STATES]
    state_counts = Counter(row["status"] for row in rows)
    n_transitions = 0
    n_gaps = 0
    n_timestamp_gaps = 0

    by_session: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        by_session[row["session_id"]].append(row)

    for session_rows in by_session.values():
        session_rows.sort(key=lambda row: row["sequence"])
        for current, nxt in zip(session_rows, session_rows[1:]):
            # Do not bridge missing seconds or join separate measurement sessions.
            if nxt["sequence"] != current["sequence"] + 1:
                n_gaps += 1
                continue
            timestamp_gap = (nxt["_timestamp"] - current["_timestamp"]).total_seconds()
            if not 0 < timestamp_gap <= MAX_TIMESTAMP_GAP_SECONDS:
                n_timestamp_gaps += 1
                continue
            from_index = STATES.index(current["status"])
            to_index = STATES.index(nxt["status"])
            counts[from_index][to_index] += 1
            n_transitions += 1

    probabilities: list[list[float]] = []
    row_status: list[str] = []
    for index in range(len(STATES)):
        row_total = sum(counts[index])
        if row_total == 0:
            probabilities.append([math.nan] * len(STATES))
            row_status.append("NO_OUTGOING_TRANSITIONS")
        else:
            probabilities.append([value / row_total for value in counts[index]])
            row_status.append("OK")

    missing_outgoing_states = [
        STATES[index] for index, status in enumerate(row_status) if status != "OK"
    ]

    if missing_outgoing_states:
        pi = None
        stationary_status = "MISSING_OUTGOING_TRANSITIONS: " + ", ".join(
            missing_outgoing_states
        )
    else:
        pi, stationary_status = stationary_distribution(probabilities)

    n_observations = len(rows)
    empirical = {
        state: state_counts[state] / n_observations if n_observations else math.nan
        for state in STATES
    }

    p_gg = probabilities[0][0]
    p_dg = probabilities[3][0]
    p_gd = probabilities[0][3]
    p_dd = probabilities[3][3]
    stationary_good = pi[0] if pi is not None else math.nan

    if math.isnan(p_gg):
        mean_good_run = math.nan
    elif math.isclose(p_gg, 1.0, abs_tol=1e-12):
        mean_good_run = math.inf
    else:
        mean_good_run = 1.0 / (1.0 - p_gg)

    return {
        "counts": counts,
        "probabilities": probabilities,
        "row_status": row_status,
        "state_counts": state_counts,
        "n_observations": n_observations,
        "n_transitions": n_transitions,
        "n_sequence_gaps": n_gaps,
        "n_timestamp_gaps": n_timestamp_gaps,
        "empirical": empirical,
        "pi": pi,
        "stationary_status": stationary_status,
        "p_gg": p_gg,
        "p_dg": p_dg,
        "p_gd": p_gd,
        "p_dd": p_dd,
        "stationary_good": stationary_good,
        "mean_good_run": mean_good_run,
    }


def make_groups(rows: list[dict[str, Any]]) -> list[tuple[str, str, list[dict[str, Any]]]]:
    """Create overall, location, time-slot and location-by-time-slot groups."""
    groups: list[tuple[str, str, list[dict[str, Any]]]] = [("overall", "ALL", rows)]
    buckets: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)

    for row in rows:
        buckets[("location", row["location_id"])].append(row)
        buckets[("time_slot", row["time_slot"])].append(row)
        buckets[("location_time_slot", f"{row['location_id']}_{row['time_slot']}")].append(row)

    for (group_type, group_id), group_rows in sorted(buckets.items()):
        groups.append((group_type, group_id, group_rows))

    return groups


def write_csv(path: Path, header: list[str], rows: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=header, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def format_number(value: float) -> str:
    """Format numbers for CSV; undefined probabilities remain empty cells."""
    if math.isnan(value):
        return ""
    if math.isinf(value):
        return "Infinity"
    return f"{value:.8f}"


def run_analysis(input_path: Path, output_dir: Path) -> dict[str, Any]:
    rows, quality, warnings = load_data(input_path)

    summary_rows: list[dict[str, Any]] = []
    count_rows: list[dict[str, Any]] = []
    probability_rows: list[dict[str, Any]] = []
    stationary_rows: list[dict[str, Any]] = []

    for group_type, group_id, group_rows in make_groups(rows):
        result = analyze_group(group_rows)
        pi = result["pi"]

        summary_rows.append(
            {
                "group_type": group_type,
                "group_id": group_id,
                "n_observations": result["n_observations"],
                "n_valid_transitions": result["n_transitions"],
                "n_sequence_gaps": result["n_sequence_gaps"],
                "n_timestamp_gaps": result["n_timestamp_gaps"],
                "P_Good_to_Good": format_number(result["p_gg"]),
                "P_Good_to_Disconnected": format_number(result["p_gd"]),
                "P_Disconnected_to_Good": format_number(result["p_dg"]),
                "P_Disconnected_to_Disconnected": format_number(result["p_dd"]),
                "stationary_P_Good": format_number(result["stationary_good"]),
                "empirical_Good_share": format_number(result["empirical"]["Good"]),
                "expected_consecutive_Good_seconds": format_number(result["mean_good_run"]),
                "stationary_status": result["stationary_status"],
                "states_without_outgoing_transitions": ";".join(
                    state for state, status in zip(STATES, result["row_status"]) if status != "OK"
                ),
            }
        )

        for index, from_state in enumerate(STATES):
            count_row: dict[str, Any] = {
                "group_type": group_type,
                "group_id": group_id,
                "from_state": from_state,
            }
            probability_row: dict[str, Any] = {
                "group_type": group_type,
                "group_id": group_id,
                "from_state": from_state,
            }

            count_row.update(
                {STATES[j]: result["counts"][index][j] for j in range(len(STATES))}
            )
            probability_row.update(
                {
                    STATES[j]: format_number(result["probabilities"][index][j])
                    for j in range(len(STATES))
                }
            )

            n_from_state = sum(result["counts"][index])
            count_row["n_from_state"] = n_from_state
            probability_row["n_from_state"] = n_from_state
            probability_row["n_state_observations"] = result["state_counts"][from_state]
            probability_row["row_sum"] = (
                format_number(sum(result["probabilities"][index]))
                if result["row_status"][index] == "OK"
                else ""
            )
            probability_row["row_status"] = result["row_status"][index]

            count_rows.append(count_row)
            probability_rows.append(probability_row)

        for state in STATES:
            state_index = STATES.index(state)
            stationary_rows.append(
                {
                    "group_type": group_type,
                    "group_id": group_id,
                    "state": state,
                    "stationary_probability": (
                        format_number(pi[state_index]) if pi is not None else ""
                    ),
                    "empirical_state_share": format_number(result["empirical"][state]),
                    "state_observations": result["state_counts"][state],
                    "stationary_status": result["stationary_status"],
                }
            )

    # Write the standard four deliverables.
    write_csv(
        output_dir / "markov_summary.csv",
        [
            "group_type",
            "group_id",
            "n_observations",
            "n_valid_transitions",
            "n_sequence_gaps",
            "n_timestamp_gaps",
            "P_Good_to_Good",
            "P_Good_to_Disconnected",
            "P_Disconnected_to_Good",
            "P_Disconnected_to_Disconnected",
            "stationary_P_Good",
            "empirical_Good_share",
            "expected_consecutive_Good_seconds",
            "stationary_status",
            "states_without_outgoing_transitions",
        ],
        summary_rows,
    )

    matrix_header = ["group_type", "group_id", "from_state", *STATES, "n_from_state"]
    write_csv(output_dir / "markov_transition_counts.csv", matrix_header, count_rows)

    probability_header = [
        "group_type",
        "group_id",
        "from_state",
        *STATES,
        "n_from_state",
        "n_state_observations",
        "row_sum",
        "row_status",
    ]
    write_csv(
        output_dir / "markov_transition_probabilities.csv",
        probability_header,
        probability_rows,
    )

    write_csv(
        output_dir / "markov_stationary_distribution.csv",
        [
            "group_type",
            "group_id",
            "state",
            "stationary_probability",
            "empirical_state_share",
            "state_observations",
            "stationary_status",
        ],
        stationary_rows,
    )

    overall = next(row for row in summary_rows if row["group_type"] == "overall")
    quality["excluded_timestamp_transitions"] = overall["n_timestamp_gaps"]
    quality["maximum_accepted_timestamp_gap_seconds"] = MAX_TIMESTAMP_GAP_SECONDS
    if overall["n_timestamp_gaps"]:
        warnings.append(
            f"Da loai {overall['n_timestamp_gaps']} chuyen tiep co khoang timestamp "
            f"khong hop le (cho phep toi da {MAX_TIMESTAMP_GAP_SECONDS:g} giay)."
        )

    # A separate audit file makes all dropped/used rows transparent.
    quality_rows = [{"metric": key, "value": value} for key, value in quality.items()]
    write_csv(
        output_dir / "markov_data_quality.csv",
        ["metric", "value"],
        quality_rows,
    )

    return {
        "quality": quality,
        "warnings": warnings,
        "summary": summary_rows,
        "overall": overall,
        "output_dir": output_dir,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Phan tich Xich Markov cho du lieu Wi-Fi UIT"
    )
    parser.add_argument(
        "--input",
        default="data/processed/wifi_markov_internet.csv",
        help="Duong dan file Markov CSV (mac dinh: data/processed/wifi_markov_internet.csv)",
    )
    parser.add_argument(
        "--output-dir",
        default="results/tv2_kq",
        help="Thu muc xuat ket qua (mac dinh: results/tv2_kq)",
    )
    args = parser.parse_args()

    root = project_root()
    input_path = Path(args.input)
    if not input_path.is_absolute():
        input_path = root / input_path
    output_dir = Path(args.output_dir)
    if not output_dir.is_absolute():
        output_dir = root / output_dir

    try:
        result = run_analysis(input_path, output_dir)
    except (FileNotFoundError, ValueError, OSError) as error:
        print(f"LOI: {error}", file=sys.stderr)
        return 1

    quality = result["quality"]
    overall = result["overall"]

    print("\nDA HOAN THANH PHAN TICH MARKOV")
    print(f"File dau vao: {input_path}")
    print(f"So dong ban dau: {quality['input_rows']}")
    print(f"So quan sat duoc su dung: {quality['used_rows']}")
    print(f"So session: {quality['sessions']}")
    print(f"So dia diem: {quality['locations']}")
    print(f"So chuyen tiep hop le (overall): {overall['n_valid_transitions']}")
    print(f"So khoang gap sequence (overall): {overall['n_sequence_gaps']}")
    print(f"So khoang timestamp bi loai (overall): {overall['n_timestamp_gaps']}")
    print(f"P(Good -> Good): {overall['P_Good_to_Good'] or 'N/A'}")
    print(f"P(Good -> Disconnected): {overall['P_Good_to_Disconnected'] or 'N/A'}")
    print(f"P(Disconnected -> Good): {overall['P_Disconnected_to_Good'] or 'N/A'}")
    print(f"Phan phoi dung Good: {overall['stationary_P_Good'] or 'N/A'}")
    print(f"Ty le Good quan sat: {overall['empirical_Good_share'] or 'N/A'}")
    print(f"Trang thai phan phoi dung: {overall['stationary_status']}")
    print(f"Ket qua da luu tai: {output_dir}")

    if result["warnings"]:
        print("\nCANH BAO DU LIEU:")
        for warning in result["warnings"]:
            print(f"- {warning}")

    print("\nCac file ket qua:")
    for filename in [
        "markov_summary.csv",
        "markov_transition_counts.csv",
        "markov_transition_probabilities.csv",
        "markov_stationary_distribution.csv",
        "markov_data_quality.csv",
    ]:
        print(f"- {output_dir / filename}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
