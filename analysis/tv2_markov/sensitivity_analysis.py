"""Sensitivity analysis for the UIT Wi-Fi Markov project.

Scenario A: all valid Internet observations (primary analysis).
Scenario B: exclude four pre-flagged high-Internet-loss sessions (sensitivity only).

The script compares transition probabilities, stationary distributions, and
empirical state shares. It does not modify source CSV files.
Uses Python standard library only.
"""
from __future__ import annotations

import argparse
import csv
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

STATES = ["Good", "Fair", "Weak", "Disconnected"]
EXCLUDED_SESSIONS = [
    "L10_PUB_AFT",
    "L13_PUB_AFT",
    "L13_PUB_MOR",
    "L14_PUB_AFT",
]
REQUIRED_COLUMNS = {"session_id", "location_id", "time_slot", "sequence", "status"}


def project_root() -> Path:
    path = Path(__file__).resolve()
    return path.parent.parent if path.parent.name.lower() == "analysis" else Path.cwd()


def read_input(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        raise FileNotFoundError(f"Input CSV not found: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fields = set(reader.fieldnames or [])
        missing = REQUIRED_COLUMNS - fields
        if missing:
            raise ValueError(f"Missing required columns: {sorted(missing)}")
        rows = list(reader)

    if rows and "target" in rows[0]:
        rows = [r for r in rows if (r.get("target") or "").strip().lower() == "internet"]

    cleaned: list[dict[str, Any]] = []
    seen: dict[str, Counter[int]] = defaultdict(Counter)
    for r in rows:
        session = (r.get("session_id") or "").strip()
        loc = (r.get("location_id") or "").strip()
        slot = (r.get("time_slot") or "").strip()
        status = (r.get("status") or "").strip()
        try:
            seq = int(r.get("sequence", ""))
        except (TypeError, ValueError):
            continue
        if not session or not loc or not slot or status not in STATES:
            continue
        rr = dict(r)
        rr.update(session_id=session, location_id=loc, time_slot=slot,
                  sequence=seq, status=status)
        cleaned.append(rr)
        seen[session][seq] += 1

    # Exclude all ambiguous duplicate sequence rows, same safeguard as main model.
    duplicates = {
        (session, seq)
        for session, counts in seen.items()
        for seq, count in counts.items() if count > 1
    }
    if duplicates:
        cleaned = [r for r in cleaned if (r["session_id"], r["sequence"]) not in duplicates]

    cleaned.sort(key=lambda r: (r["session_id"], r["sequence"]))
    if not cleaned:
        raise ValueError("No valid Internet observations remain after validation.")
    return cleaned


def solve_linear(a: list[list[float]], b: list[float], eps: float = 1e-10) -> list[float] | None:
    n = len(b)
    aug = [a[i][:] + [b[i]] for i in range(n)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(aug[r][col]))
        if abs(aug[pivot][col]) < eps:
            return None
        aug[col], aug[pivot] = aug[pivot], aug[col]
        div = aug[col][col]
        for j in range(col, n + 1):
            aug[col][j] /= div
        for r in range(n):
            if r == col:
                continue
            factor = aug[r][col]
            for j in range(col, n + 1):
                aug[r][j] -= factor * aug[col][j]
    sol = [aug[i][n] for i in range(n)]
    return sol if all(math.isfinite(x) for x in sol) else None


def get_stationary(p: list[list[float]]) -> tuple[list[float] | None, str, float | None]:
    n = len(STATES)
    if any(any(not math.isfinite(x) for x in row) for row in p):
        return None, "INCOMPLETE_MISSING_OUTGOING_ROW", None
    if any(abs(sum(row) - 1.0) > 1e-7 for row in p):
        return None, "INVALID_ROW_SUM", None
    # Solve (P^T - I) pi = 0, replace final equation with sum(pi)=1.
    a = [[p[j][i] - (1.0 if i == j else 0.0) for j in range(n)] for i in range(n)]
    b = [0.0] * n
    a[-1] = [1.0] * n
    b[-1] = 1.0
    pi = solve_linear(a, b)
    if pi is None:
        return None, "NO_UNIQUE_STATIONARY_SOLUTION", None
    pi = [0.0 if -1e-9 <= x < 0 else x for x in pi]
    if any(x < 0 for x in pi) or sum(pi) <= 0:
        return None, "INVALID_STATIONARY_SOLUTION", None
    total = sum(pi)
    pi = [x / total for x in pi]
    residual = max(abs(sum(pi[i] * p[i][j] for i in range(n)) - pi[j]) for j in range(n))
    if residual > 1e-7 or abs(sum(pi) - 1.0) > 1e-7:
        return None, "STATIONARY_VALIDATION_FAILED", residual
    return pi, "PASS_UNIQUE", residual


def group_rows(rows: list[dict[str, Any]]) -> dict[tuple[str, str], list[dict[str, Any]]]:
    groups: dict[tuple[str, str], list[dict[str, Any]]] = {("overall", "ALL"): rows}
    buckets: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        buckets[("location", r["location_id"])].append(r)
        buckets[("time_slot", r["time_slot"])].append(r)
        buckets[("location_time_slot", f"{r['location_id']}_{r['time_slot']}")].append(r)
    groups.update(buckets)
    return groups


def analyze(rows: list[dict[str, Any]]) -> dict[str, Any]:
    counts = [[0] * len(STATES) for _ in STATES]
    states_seen = Counter(r["status"] for r in rows)
    by_session: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        by_session[r["session_id"]].append(r)
    transitions = 0
    gaps = 0
    for seq_rows in by_session.values():
        seq_rows.sort(key=lambda x: x["sequence"])
        for cur, nxt in zip(seq_rows, seq_rows[1:]):
            if nxt["sequence"] != cur["sequence"] + 1:
                gaps += 1
                continue
            i, j = STATES.index(cur["status"]), STATES.index(nxt["status"])
            counts[i][j] += 1
            transitions += 1
    probs: list[list[float]] = []
    for row in counts:
        total = sum(row)
        probs.append([v / total for v in row] if total else [math.nan] * len(STATES))
    pi, pi_status, residual = get_stationary(probs)
    n = len(rows)
    empirical = {s: states_seen[s] / n if n else math.nan for s in STATES}
    metric = {
        "n_observations": n,
        "n_sessions": len(by_session),
        "n_transitions": transitions,
        "n_sequence_gaps": gaps,
        "P_Good_to_Good": probs[0][0],
        "P_Good_to_Disconnected": probs[0][3],
        "P_Disconnected_to_Good": probs[3][0],
        "P_Disconnected_to_Disconnected": probs[3][3],
        "empirical_Good_share": empirical["Good"],
        "stationary_status": pi_status,
        "stationary_residual_max": residual if residual is not None else math.nan,
    }
    for i, state in enumerate(STATES):
        metric[f"empirical_{state}_share"] = empirical[state]
        metric[f"stationary_{state}"] = pi[i] if pi is not None else math.nan
    return {"counts": counts, "probabilities": probs, "metrics": metric,
            "state_counts": states_seen, "stationary": pi}


def fmt(x: Any, digits: int = 8) -> str:
    if x is None:
        return ""
    try:
        if not math.isfinite(float(x)):
            return ""
        return f"{float(x):.{digits}f}"
    except (TypeError, ValueError):
        return str(x)


def write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if fieldnames is None:
        fieldnames = list(rows[0].keys()) if rows else []
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Sensitivity analysis for UIT Wi-Fi Markov results")
    parser.add_argument("--input", default="data/processed/wifi_markov_internet.csv")
    parser.add_argument("--output-dir", default="results/sensitivity")
    parser.add_argument("--excluded-sessions", nargs="*", default=EXCLUDED_SESSIONS)
    args = parser.parse_args()

    root = project_root()
    input_path = Path(args.input)
    if not input_path.is_absolute():
        input_path = root / input_path
    out_dir = Path(args.output_dir)
    if not out_dir.is_absolute():
        out_dir = root / out_dir

    rows_all = read_input(input_path)
    present_sessions = {r["session_id"] for r in rows_all}
    missing_exclusions = sorted(set(args.excluded_sessions) - present_sessions)
    actual_exclusions = sorted(set(args.excluded_sessions) & present_sessions)
    rows_sens = [r for r in rows_all if r["session_id"] not in set(actual_exclusions)]

    if not actual_exclusions:
        raise ValueError("None of the excluded session IDs were found in the input file.")

    scenarios = {"A_ALL_30_SESSIONS": rows_all, "B_EXCLUDE_4_FLAGGED": rows_sens}
    results = {name: {key: analyze(group) for key, group in group_rows(rows).items()}
               for name, rows in scenarios.items()}

    # 1) Overall metrics, with absolute differences B - A.
    metric_names = list(results["A_ALL_30_SESSIONS"][("overall", "ALL")]["metrics"].keys())
    overall_rows = []
    m_a = results["A_ALL_30_SESSIONS"][("overall", "ALL")]["metrics"]
    m_b = results["B_EXCLUDE_4_FLAGGED"][("overall", "ALL")]["metrics"]
    for scenario, metrics in [("A_ALL_30_SESSIONS", m_a), ("B_EXCLUDE_4_FLAGGED", m_b)]:
        row = {"scenario": scenario}
        row.update({k: fmt(v) if isinstance(v, (float, int)) else v for k, v in metrics.items()})
        overall_rows.append(row)
    delta = {"scenario": "DELTA_B_MINUS_A"}
    for name in metric_names:
        va, vb = m_a.get(name), m_b.get(name)
        if isinstance(va, (float, int)) and isinstance(vb, (float, int)) and math.isfinite(float(va)) and math.isfinite(float(vb)):
            delta[name] = fmt(float(vb) - float(va))
        elif name == "stationary_status":
            delta[name] = "Not a numeric metric"
        else:
            delta[name] = ""
    overall_rows.append(delta)
    write_csv(out_dir / "sensitivity_overall_metrics.csv", overall_rows)

    # 2) Overall transition matrices for both scenarios, with counts and probabilities.
    matrix_rows = []
    for scenario in scenarios:
        res = results[scenario][("overall", "ALL")]
        for i, from_state in enumerate(STATES):
            row = {"scenario": scenario, "from_state": from_state,
                   "n_from_state": sum(res["counts"][i]),
                   "row_status": "OK" if sum(res["counts"][i]) else "NO_OUTGOING_TRANSITIONS"}
            for j, to_state in enumerate(STATES):
                row[f"count_to_{to_state}"] = res["counts"][i][j]
                row[f"P_to_{to_state}"] = fmt(res["probabilities"][i][j])
            matrix_rows.append(row)
    write_csv(out_dir / "sensitivity_overall_transition_matrix.csv", matrix_rows)

    # 3) Per-group metrics and deltas, keeping groups that disappear after exclusion.
    all_group_keys = sorted(set(results["A_ALL_30_SESSIONS"]) | set(results["B_EXCLUDE_4_FLAGGED"]))
    group_rows_out = []
    compare_keys = ["n_observations", "n_sessions", "n_transitions", "P_Good_to_Good",
                    "P_Good_to_Disconnected", "P_Disconnected_to_Good",
                    "P_Disconnected_to_Disconnected", "empirical_Good_share",
                    "stationary_Good", "stationary_Fair", "stationary_Weak",
                    "stationary_Disconnected"]
    for key in all_group_keys:
        a = results["A_ALL_30_SESSIONS"].get(key)
        b = results["B_EXCLUDE_4_FLAGGED"].get(key)
        ma = a["metrics"] if a else None
        mb = b["metrics"] if b else None
        row: dict[str, Any] = {"group_type": key[0], "group_id": key[1]}
        for scenario_name, metrics in [("A", ma), ("B", mb)]:
            row[f"{scenario_name}_status"] = "PRESENT" if metrics else "NO_OBSERVATIONS_AFTER_EXCLUSION"
            for col in compare_keys:
                row[f"{scenario_name}_{col}"] = fmt(metrics.get(col)) if metrics else ""
        for col in compare_keys:
            va = ma.get(col) if ma else None
            vb = mb.get(col) if mb else None
            if isinstance(va, (int, float)) and isinstance(vb, (int, float)) and math.isfinite(float(va)) and math.isfinite(float(vb)):
                d = float(vb) - float(va)
                row[f"delta_{col}"] = fmt(d)
                row[f"delta_{col}_pp"] = fmt(d * 100) if col in {
                    "P_Good_to_Good", "P_Good_to_Disconnected", "P_Disconnected_to_Good",
                    "P_Disconnected_to_Disconnected", "empirical_Good_share",
                    "stationary_Good", "stationary_Fair", "stationary_Weak", "stationary_Disconnected"
                } else ""
            else:
                row[f"delta_{col}"] = ""
                row[f"delta_{col}_pp"] = ""
        group_rows_out.append(row)
    write_csv(out_dir / "sensitivity_group_comparison.csv", group_rows_out)

    # 4) Summary of the excluded sessions and their Internet state distributions.
    excluded_rows = []
    for sid in actual_exclusions:
        sr = [r for r in rows_all if r["session_id"] == sid]
        st = Counter(r["status"] for r in sr)
        n = len(sr)
        seqs = sorted(r["sequence"] for r in sr)
        excluded_rows.append({
            "session_id": sid,
            "location_id": sr[0]["location_id"] if sr else "",
            "time_slot": sr[0]["time_slot"] if sr else "",
            "n_observations": n,
            "n_valid_transitions": sum(1 for x, y in zip(seqs, seqs[1:]) if y == x + 1),
            **{f"count_{s}": st[s] for s in STATES},
            **{f"share_{s}": fmt(st[s] / n if n else math.nan) for s in STATES},
        })
    write_csv(out_dir / "sensitivity_excluded_sessions.csv", excluded_rows)

    # 5) Human-readable run note.
    out_dir.mkdir(parents=True, exist_ok=True)
    note = [
        "SENSITIVITY ANALYSIS - UIT WIFI MARKOV",
        "Scenario A: all valid Internet observations (primary analysis).",
        "Scenario B: exclude the four flagged sessions (sensitivity analysis only).",
        "Excluded sessions: " + ", ".join(actual_exclusions),
        "Missing requested exclusions: " + (", ".join(missing_exclusions) if missing_exclusions else "None"),
        f"Scenario A observations/sessions/transitions: {m_a['n_observations']}/{m_a['n_sessions']}/{m_a['n_transitions']}",
        f"Scenario B observations/sessions/transitions: {m_b['n_observations']}/{m_b['n_sessions']}/{m_b['n_transitions']}",
        f"Scenario A stationary status: {m_a['stationary_status']}",
        f"Scenario B stationary status: {m_b['stationary_status']}",
        "Important: This analysis measures the effect of omitting flagged Internet-probe sessions; it does not prove those sessions are erroneous.",
        "Do not replace Scenario A with Scenario B unless an independent data-quality rule justifies exclusion.",
    ]
    (out_dir / "README_sensitivity.txt").write_text("\n".join(note) + "\n", encoding="utf-8")

    print("\nSENSITIVITY ANALYSIS COMPLETED")
    print(f"Scenario A: {m_a['n_observations']} observations, {m_a['n_sessions']} sessions, {m_a['n_transitions']} transitions")
    print(f"Scenario B: {m_b['n_observations']} observations, {m_b['n_sessions']} sessions, {m_b['n_transitions']} transitions")
    for metric in ["P_Good_to_Good", "P_Good_to_Disconnected", "P_Disconnected_to_Good",
                   "P_Disconnected_to_Disconnected", "stationary_Good"]:
        print(f"{metric}: A={fmt(m_a.get(metric))}, B={fmt(m_b.get(metric))}")
    print(f"Outputs saved to: {out_dir}")


if __name__ == "__main__":
    main()
