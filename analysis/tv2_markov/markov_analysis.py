"""
Timestamp-aware Markov analysis for UIT Wi-Fi Internet-state data.

Primary timestamp rule:
- A transition candidate must be within the same session and have consecutive
  sequence numbers.
- It is included when timestamps are valid, strictly increasing, and the
  elapsed time is <= MAX_GAP_SECONDS (1.5 s).
- The audited 44.627-second interval L08_PUB_MOR, seq 272 -> 273 is excluded.
- Positive intervals shorter than SHORT_INTERVAL_WARNING_SECONDS (0.75 s)
  are retained but flagged separately for cadence review. This preserves the
  specifically audited 8,969-edge primary analysis while making the unusual
  fast-cadence block visible in the audit output.

The Markov step is therefore interpreted as one consecutive observation step,
not always exactly one elapsed second.
"""
from __future__ import annotations

import argparse
import csv
import math
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

STATES = ["Good", "Fair", "Weak", "Disconnected"]
MAX_GAP_SECONDS = 1.5
SHORT_INTERVAL_WARNING_SECONDS = 0.75


def read_input(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Không tìm thấy file đầu vào: {path}")
    df = pd.read_csv(path)
    required = {"timestamp", "session_id", "location_id", "time_slot",
                "sequence", "status"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Thiếu cột bắt buộc: {sorted(missing)}")
    if "target" in df.columns:
        df = df[df["target"].astype(str).str.strip().str.lower() == "internet"].copy()
    df["timestamp_parsed"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df["sequence"] = pd.to_numeric(df["sequence"], errors="coerce")
    for column in ["session_id", "location_id", "time_slot", "status"]:
        df[column] = df[column].where(df[column].notna(), "").astype(str).str.strip()
    if df[["session_id", "location_id", "time_slot", "sequence"]].isna().any().any():
        raise ValueError("Dữ liệu có session/location/time_slot/sequence bị thiếu.")
    if (df[["session_id", "location_id", "time_slot"]] == "").any().any():
        raise ValueError("Dữ liệu có session/location/time_slot rỗng.")
    if not df["status"].isin(STATES).all():
        invalid = sorted(df.loc[~df["status"].isin(STATES), "status"].unique())
        raise ValueError(f"Dữ liệu có trạng thái không hợp lệ: {invalid}")
    if (df["sequence"] % 1 != 0).any():
        raise ValueError("Cột sequence phải chứa số nguyên; không tự làm tròn/truncate.")
    df["sequence"] = df["sequence"].astype(int)
    duplicate_rows = df.duplicated(["session_id", "sequence"], keep=False)
    if duplicate_rows.any():
        duplicate_keys = (
            df.loc[duplicate_rows, ["session_id", "sequence"]]
            .drop_duplicates()
            .to_dict("records")
        )
        raise ValueError(f"Trùng sequence trong session: {duplicate_keys}")
    inconsistent = df.groupby("session_id")[["location_id", "time_slot"]].nunique()
    inconsistent = inconsistent[(inconsistent > 1).any(axis=1)]
    if not inconsistent.empty:
        raise ValueError(
            "Một session có nhiều location_id/time_slot: "
            f"{inconsistent.index.tolist()}"
        )
    return df


def build_transition_audit(df: pd.DataFrame) -> pd.DataFrame:
    records = []
    for sid, g in df.sort_values(["session_id", "sequence"]).groupby("session_id"):
        g = g.sort_values("sequence").reset_index(drop=True)
        for i in range(1, len(g)):
            prev, cur = g.iloc[i - 1], g.iloc[i]
            seq_from, seq_to = int(prev["sequence"]), int(cur["sequence"])
            dt = (
                (cur["timestamp_parsed"] - prev["timestamp_parsed"]).total_seconds()
                if pd.notna(cur["timestamp_parsed"]) and pd.notna(prev["timestamp_parsed"])
                else math.nan
            )
            reason = "INCLUDED"
            included = True
            if seq_to != seq_from + 1:
                included = False
                reason = "EXCLUDED_SEQUENCE_GAP"
            elif not math.isfinite(dt):
                included = False
                reason = "EXCLUDED_INVALID_TIMESTAMP"
            elif dt <= 0:
                included = False
                reason = "EXCLUDED_NON_INCREASING_TIMESTAMP"
            elif dt > MAX_GAP_SECONDS:
                included = False
                reason = "EXCLUDED_TIMESTAMP_GAP_GT_1_5S"
            subsecond = bool(math.isfinite(dt) and 0 < dt < 1.0)
            short_warning = bool(math.isfinite(dt) and 0 < dt < SHORT_INTERVAL_WARNING_SECONDS)
            records.append({
                "session_id": sid,
                "location_id": prev["location_id"],
                "time_slot": prev["time_slot"],
                "sequence_from": seq_from,
                "sequence_to": seq_to,
                "timestamp_from": prev["timestamp"],
                "timestamp_to": cur["timestamp"],
                "elapsed_seconds": dt,
                "from_state": prev["status"],
                "to_state": cur["status"],
                "included_primary": included,
                "decision": reason,
                "subsecond_interval_lt_1s": subsecond,
                "short_interval_warning_lt_0_75s": short_warning,
            })
    return pd.DataFrame(
        records,
        columns=[
            "session_id", "location_id", "time_slot", "sequence_from",
            "sequence_to", "timestamp_from", "timestamp_to", "elapsed_seconds",
            "from_state", "to_state", "included_primary", "decision",
            "subsecond_interval_lt_1s", "short_interval_warning_lt_0_75s",
        ],
    )


def group_definitions(df: pd.DataFrame):
    groups = [("overall", "ALL", set(df["session_id"]))]
    by_location = df.groupby("location_id")["session_id"].unique()
    for loc, sessions in sorted(by_location.items()):
        groups.append(("location", str(loc), set(sessions)))
    by_time = df.groupby("time_slot")["session_id"].unique()
    for slot, sessions in sorted(by_time.items()):
        groups.append(("time_slot", str(slot), set(sessions)))
    by_loc_time = df.groupby(["location_id", "time_slot"])["session_id"].unique()
    for (loc, slot), sessions in sorted(by_loc_time.items()):
        groups.append(("location_time_slot", f"{loc}_{slot}", set(sessions)))
    return groups


def stationary_distribution(P: np.ndarray):
    if not np.isfinite(P).all():
        return None, "INCOMPLETE_MISSING_TRANSITION_ROW", math.nan
    if not np.allclose(P.sum(axis=1), 1.0, atol=1e-7, rtol=0):
        return None, "INVALID_ROW_SUM", math.nan
    n = len(STATES)
    A = P.T - np.eye(n)
    A[-1, :] = 1.0
    b = np.zeros(n)
    b[-1] = 1.0
    if np.linalg.matrix_rank(A, tol=1e-10) < n:
        return None, "NO_UNIQUE_STATIONARY_SOLUTION", math.nan
    try:
        pi = np.linalg.solve(A, b)
    except np.linalg.LinAlgError:
        return None, "SINGULAR_STATIONARY_SYSTEM", math.nan
    if np.any(pi < -1e-8) or not np.isfinite(pi).all():
        return None, "INVALID_STATIONARY_SOLUTION", math.nan
    pi = np.clip(pi, 0, None)
    pi = pi / pi.sum()
    residual = float(np.max(np.abs(pi @ P - pi)))
    return pi, "OK_UNIQUE_STATIONARY_DISTRIBUTION", residual


def analyze_group(group_df: pd.DataFrame, edges: pd.DataFrame):
    counts = np.zeros((4, 4), dtype=int)
    state_counts = Counter(group_df["status"])
    for _, e in edges[edges["included_primary"]].iterrows():
        i = STATES.index(e["from_state"])
        j = STATES.index(e["to_state"])
        counts[i, j] += 1
    outgoing = counts.sum(axis=1)
    P = np.full((4, 4), np.nan, dtype=float)
    for i in range(4):
        if outgoing[i] > 0:
            P[i, :] = counts[i, :] / outgoing[i]
    pi, pi_status, residual = stationary_distribution(P)
    n_obs = len(group_df)
    empirical = np.array([state_counts[s] / n_obs if n_obs else math.nan for s in STATES])
    pgg = P[0, 0]
    p_gd = P[0, 3]
    p_dg = P[3, 0]
    p_dd = P[3, 3]
    mean_good_steps = (
        1.0 / (1.0 - pgg) if np.isfinite(pgg) and pgg < 1
        else (math.inf if np.isfinite(pgg) and pgg == 1 else math.nan)
    )
    return {
        "counts": counts, "P": P, "outgoing": outgoing,
        "state_counts": state_counts, "n_obs": n_obs,
        "n_transitions": int(outgoing.sum()), "empirical": empirical,
        "pi": pi, "pi_status": pi_status, "stationary_residual": residual,
        "pgg": pgg, "p_gd": p_gd, "p_dg": p_dg, "p_dd": p_dd,
        "mean_good_steps": mean_good_steps,
    }


def fmt(x):
    if x is None or not np.isfinite(x):
        return ""
    return f"{float(x):.10f}"


def write_csv(path: Path, rows, fieldnames=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    if fieldnames is None:
        fieldnames = list(rows[0].keys()) if rows else []
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def run(input_path: Path, output_dir: Path):
    df = read_input(input_path)
    audit = build_transition_audit(df)
    output_dir.mkdir(parents=True, exist_ok=True)
    summary_rows, count_rows, prob_rows, stationary_rows = [], [], [], []
    group_results = {}

    for group_type, group_id, session_set in group_definitions(df):
        gdf = df[df["session_id"].isin(session_set)]
        gedges = audit[audit["session_id"].isin(session_set)]
        result = analyze_group(gdf, gedges)
        group_results[(group_type, group_id)] = result
        excluded_ts = int((~gedges["included_primary"] & gedges["decision"].str.startswith("EXCLUDED_TIMESTAMP")).sum())
        summary_rows.append({
            "group_type": group_type,
            "group_id": group_id,
            "n_observations": result["n_obs"],
            "n_valid_transitions": result["n_transitions"],
            "n_timestamp_excluded_transitions": excluded_ts,
            "n_short_interval_warnings_retained": int(gedges["short_interval_warning_lt_0_75s"].sum()),
            "P_Good_to_Good": fmt(result["pgg"]),
            "P_Good_to_Disconnected": fmt(result["p_gd"]),
            "P_Disconnected_to_Good": fmt(result["p_dg"]),
            "P_Disconnected_to_Disconnected": fmt(result["p_dd"]),
            "stationary_P_Good": fmt(result["pi"][0] if result["pi"] is not None else math.nan),
            "empirical_Good_share": fmt(result["empirical"][0]),
            "expected_consecutive_Good_steps": fmt(result["mean_good_steps"]),
            "stationary_status": result["pi_status"],
            "states_without_outgoing_transitions": ";".join(
                STATES[i] for i, n in enumerate(result["outgoing"]) if n == 0
            ),
        })
        for i, state in enumerate(STATES):
            c = {"group_type": group_type, "group_id": group_id, "from_state": state}
            p = {"group_type": group_type, "group_id": group_id, "from_state": state}
            c.update({STATES[j]: int(result["counts"][i, j]) for j in range(4)})
            p.update({STATES[j]: fmt(result["P"][i, j]) for j in range(4)})
            c["n_from_state"] = int(result["outgoing"][i])
            p["n_from_state"] = int(result["outgoing"][i])
            p["row_sum"] = fmt(np.nansum(result["P"][i, :]) if result["outgoing"][i] else math.nan)
            p["row_status"] = "OK" if result["outgoing"][i] else "NO_OUTGOING_TRANSITIONS"
            count_rows.append(c)
            prob_rows.append(p)
        for i, state in enumerate(STATES):
            stationary_rows.append({
                "group_type": group_type, "group_id": group_id, "state": state,
                "stationary_probability": fmt(result["pi"][i] if result["pi"] is not None else math.nan),
                "empirical_state_share": fmt(result["empirical"][i]),
                "state_observations": int(result["state_counts"][state]),
                "stationary_status": result["pi_status"],
            })

    # timestamp/data-quality summary
    excluded = audit[~audit["included_primary"]]
    primary = audit[audit["included_primary"]]
    data_quality_rows = [
        {"metric": "internet_observations_used", "value": len(df), "note": "Rows retained for state-frequency summaries."},
        {"metric": "sessions", "value": df["session_id"].nunique(), "note": "Unique session_id values."},
        {"metric": "candidate_consecutive_sequence_pairs", "value": len(audit), "note": "Pairs with rows adjacent after sorting inside each session."},
        {"metric": "primary_valid_transitions", "value": len(primary), "note": "Same session, consecutive sequence, valid increasing timestamps, elapsed <= 1.5 seconds."},
        {"metric": "timestamp_gap_exclusions_gt_1_5s", "value": int((audit["decision"] == "EXCLUDED_TIMESTAMP_GAP_GT_1_5S").sum()), "note": "The audited L08_PUB_MOR sequence 272->273 is excluded."},
        {"metric": "sequence_gap_exclusions", "value": int((audit["decision"] == "EXCLUDED_SEQUENCE_GAP").sum()), "note": "No bridging across sequence gaps."},
        {"metric": "subsecond_intervals_lt_1s_retained", "value": int(audit["subsecond_interval_lt_1s"].sum()), "note": "Sub-second timestamp intervals; retained under the primary >1.5s gap rule. Review cadence caveat."},
        {"metric": "short_interval_warnings_lt_0_75s_retained", "value": int(audit["short_interval_warning_lt_0_75s"].sum()), "note": "More extreme short intervals; flagged but retained under the primary >1.5s gap rule."},
        {"metric": "non_increasing_or_invalid_timestamp_exclusions", "value": int(audit["decision"].isin(["EXCLUDED_INVALID_TIMESTAMP", "EXCLUDED_NON_INCREASING_TIMESTAMP"]).sum()), "note": "Invalid or non-increasing timestamps are excluded."},
        {"metric": "timestamp_gap_threshold_seconds", "value": MAX_GAP_SECONDS, "note": "Primary exclusion threshold."},
        {"metric": "short_interval_warning_threshold_seconds", "value": SHORT_INTERVAL_WARNING_SECONDS, "note": "Warning threshold; not an exclusion threshold."},
    ]
    audit.to_csv(output_dir / "markov_timestamp_transition_audit.csv", index=False, encoding="utf-8-sig")
    write_csv(output_dir / "markov_data_quality.csv", data_quality_rows)
    write_csv(output_dir / "markov_summary.csv", summary_rows)
    write_csv(output_dir / "markov_transition_counts.csv", count_rows)
    write_csv(output_dir / "markov_transition_probabilities.csv", prob_rows)
    write_csv(output_dir / "markov_stationary_distribution.csv", stationary_rows)

    # validation report
    val_rows = []
    for (gt, gid), res in group_results.items():
        complete = np.isfinite(res["P"]).all()
        row_sum_err = float(np.max(np.abs(res["P"].sum(axis=1) - 1))) if complete else math.nan
        matrix_check = "PASS" if complete and row_sum_err < 1e-7 else ("INCOMPLETE" if not complete else "FAIL")
        stationary_check = "PASS" if res["pi"] is not None and res["stationary_residual"] < 1e-7 else "NOT_AVAILABLE"
        val_rows.append({
            "group_type": gt, "group_id": gid,
            "transition_matrix_check": matrix_check,
            "max_row_sum_error": fmt(row_sum_err),
            "states_without_outgoing_transitions": ";".join(STATES[i] for i,n in enumerate(res["outgoing"]) if n == 0),
            "stationary_check": stationary_check,
            "stationary_error": fmt(res["stationary_residual"]),
            "stationary_sum_error": fmt(abs(res["pi"].sum()-1) if res["pi"] is not None else math.nan),
            "note": res["pi_status"],
        })
    write_csv(output_dir / "markov_validation_report.csv", val_rows)

    overall = next(r for r in summary_rows if r["group_type"] == "overall")
    print("MARKOV TIMESTAMP-AWARE ANALYSIS COMPLETED")
    print("Observations:", len(df))
    print("Sessions:", df.session_id.nunique())
    print("Candidate adjacent pairs:", len(audit))
    print("Valid transitions:", overall["n_valid_transitions"])
    print("Timestamp exclusions:", overall["n_timestamp_excluded_transitions"])
    print("Sub-second intervals retained:", int(audit["subsecond_interval_lt_1s"].sum()))
    print("Very short intervals (<0.75s) flagged:", overall["n_short_interval_warnings_retained"])
    print("P(Good->Good):", overall["P_Good_to_Good"])
    print("Stationary Good:", overall["stationary_P_Good"])
    print("Output:", output_dir)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/processed/wifi_markov_internet.csv")
    parser.add_argument("--output-dir", default="results/tv2_kq")
    args = parser.parse_args()
    project_root = Path(__file__).resolve().parents[2]
    input_path = Path(args.input)
    if not input_path.is_absolute():
        input_path = project_root / input_path
    output_dir = Path(args.output_dir)
    if not output_dir.is_absolute():
        output_dir = project_root / output_dir
    run(input_path, output_dir)


if __name__ == "__main__":
    main()
