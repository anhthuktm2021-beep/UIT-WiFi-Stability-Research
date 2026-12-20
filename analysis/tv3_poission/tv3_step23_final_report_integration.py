from __future__ import annotations

"""
STEP 23 - FINAL REPORT INTEGRATION & CONSISTENCY AUDIT
UIT WIFI STABILITY RESEARCH - TV3

Reads the verified Step 18-22 outputs and raw event/Poisson data.
Does not refit models, modify raw data, or overwrite previous step folders.
Creates report-ready CSV tables, figures, a Vietnamese Markdown narrative,
and an integration consistency audit in a new output directory.
"""

from pathlib import Path
import math
import re
import traceback

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


# ---------------------------------------------------------------------
# 1. PATHS AND CONFIGURATION
# ---------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
RESULTS = ROOT / "results"

EVENT_FILE = DATA / "wifi_disconnect_events.csv"
MARKOV_FILE = DATA / "wifi_markov_internet.csv"
POISSON_FILE = DATA / "wifi_poisson_5min.csv"

STEP18 = RESULTS / "tv3_step18_exponential_gof"
STEP19 = RESULTS / "tv3_step19_stratified_poisson"
STEP20 = RESULTS / "tv3_step20_final_model_selection"
STEP21 = RESULTS / "tv3_step21_report_visuals"
STEP22 = RESULTS / "tv3_step22_monte_carlo_30min_v3"

OUT = RESULTS / "tv3_step23_final_report_integration"
OUT.mkdir(parents=True, exist_ok=True)

EXPECTED_SESSIONS = 30
EXPECTED_LOCATIONS = 15
EXPECTED_EVENTS = 1322
EXPECTED_INTERARRIVALS = 1292
EXPECTED_MARKOV_SECONDS = 9000
EXPECTED_VALID_TRANSITIONS = 8969
EXPECTED_MONTE_CARLO_PER_CASE = 100_000
EXPECTED_DURATION_SECONDS = 1800
WILCOXON_ALPHA = 0.05


# ---------------------------------------------------------------------
# 2. GENERIC HELPERS
# ---------------------------------------------------------------------
def add_check(checks: list[dict], name: str, passed: bool, detail: str,
              severity: str = "required") -> None:
    checks.append({
        "check": name,
        "passed": bool(passed),
        "severity": severity,
        "detail": str(detail),
    })


def read_csv(path: Path, required: bool = True) -> pd.DataFrame | None:
    if not path.exists():
        if required:
            raise FileNotFoundError(f"Required source file not found: {path}")
        return None
    return pd.read_csv(path)


def numeric_value(value, default=np.nan):
    try:
        result = float(value)
        return result if np.isfinite(result) else default
    except (TypeError, ValueError):
        return default


def first_value(frame: pd.DataFrame | None, column: str, default=np.nan):
    if frame is None or frame.empty or column not in frame.columns:
        return default
    values = frame[column].dropna()
    return values.iloc[0] if not values.empty else default


def pass_counts(path: Path) -> tuple[int, int, int]:
    frame = read_csv(path)
    assert frame is not None
    if "passed" not in frame.columns:
        raise ValueError(f"No 'passed' column in {path}")
    values = frame["passed"].astype(str).str.strip().str.lower()
    passed = int(values.isin(["true", "1", "yes"]).sum())
    return len(frame), passed, len(frame) - passed


def save_csv(frame: pd.DataFrame, name: str) -> Path:
    path = OUT / name
    frame.to_csv(path, index=False, encoding="utf-8-sig")
    return path


def fmt(value, digits=6):
    if value is None or pd.isna(value):
        return "không có trong nguồn kết quả"
    if isinstance(value, (float, np.floating)):
        return f"{float(value):.{digits}f}"
    return str(value)


def find_column(frame: pd.DataFrame, candidates: list[str]) -> str | None:
    for candidate in candidates:
        if candidate in frame.columns:
            return candidate
    return None


# ---------------------------------------------------------------------
# 3. LOAD AUTHORITATIVE STEP OUTPUTS
# ---------------------------------------------------------------------
def main() -> int:
    checks: list[dict] = []
    inventory: list[dict] = []
    print("=" * 78)
    print("STEP 23 - FINAL REPORT INTEGRATION & CONSISTENCY AUDIT")
    print("UIT WIFI STABILITY RESEARCH - TV3")
    print("=" * 78)

    source_paths = [
        EVENT_FILE, MARKOV_FILE, POISSON_FILE,
        STEP18 / "exponential_gof_by_location.csv",
        STEP18 / "exponential_gof_by_session.csv",
        STEP18 / "exponential_gof_overall.csv",
        STEP19 / "step19_by_location.csv",
        STEP19 / "step19_by_session.csv",
        STEP19 / "step19_between_session_heterogeneity.csv",
        STEP19 / "step19_location_rate_test.csv",
        STEP19 / "step19_morning_afternoon_paired.csv",
        STEP19 / "step19_time_comparison.csv",
        STEP19 / "step19_overall_summary.csv",
        STEP20 / "step20_consistency_checks.csv",
        STEP20 / "step20_key_findings.csv",
        STEP20 / "step20_model_comparison.csv",
        STEP20 / "step20_model_validation.csv",
        STEP20 / "step20_probability_comparison.csv",
        STEP21 / "step21_consistency_checks.csv",
        STEP21 / "step21_report_notes.txt",
        STEP22 / "step22_v3_consistency_checks.csv",
        STEP22 / "step22_v3_monte_carlo_summary.csv",
        STEP22 / "step22_v3_probability_by_location.csv",
        STEP22 / "step22_v3_tau_sensitivity.csv",
        STEP22 / "step22_v3_transition_matrices_by_location.csv",
        STEP22 / "step22_v3_transition_row_sources.csv",
    ]
    for path in source_paths:
        inventory.append({
            "source_file": str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path),
            "exists": path.exists(),
            "bytes": path.stat().st_size if path.exists() and path.is_file() else 0,
        })
    inv_df = pd.DataFrame(inventory)
    save_csv(inv_df, "step23_source_inventory.csv")
    missing = inv_df.loc[~inv_df["exists"], "source_file"].tolist()
    add_check(checks, "Required source files exist", len(missing) == 0,
              f"Missing={missing if missing else 'none'}")
    if missing:
        raise FileNotFoundError(f"Missing required Step 23 source files: {missing}")

    events = read_csv(EVENT_FILE)
    markov_raw = read_csv(MARKOV_FILE)
    poisson = read_csv(POISSON_FILE, required=False)
    required_markov_cols = {"session_id", "location_id", "sequence", "status", "ssid", "timestamp"}
    missing_markov_cols = sorted(required_markov_cols - set(markov_raw.columns))
    add_check(checks, "Raw Markov file has expected row count and columns",
              len(markov_raw) == EXPECTED_MARKOV_SECONDS and not missing_markov_cols,
              f"Rows={len(markov_raw)}; expected={EXPECTED_MARKOV_SECONDS}; missing_columns={missing_markov_cols}")
    add_check(checks, "Raw Markov file contains only UIT Public",
              set(markov_raw["ssid"].dropna().astype(str).str.strip().unique()) == {"UIT Public"},
              f"SSID values={sorted(markov_raw['ssid'].dropna().astype(str).str.strip().unique().tolist())}")
    s18_loc = read_csv(STEP18 / "exponential_gof_by_location.csv")
    s18_session = read_csv(STEP18 / "exponential_gof_by_session.csv")
    s18_overall = read_csv(STEP18 / "exponential_gof_overall.csv")
    s19_loc = read_csv(STEP19 / "step19_by_location.csv")
    s19_session = read_csv(STEP19 / "step19_by_session.csv")
    s19_hetero = read_csv(STEP19 / "step19_between_session_heterogeneity.csv")
    s19_location_test = read_csv(STEP19 / "step19_location_rate_test.csv")
    s19_paired = read_csv(STEP19 / "step19_morning_afternoon_paired.csv")
    s19_time = read_csv(STEP19 / "step19_time_comparison.csv")
    s19_overall = read_csv(STEP19 / "step19_overall_summary.csv")
    s20_checks = read_csv(STEP20 / "step20_consistency_checks.csv")
    s20_findings = read_csv(STEP20 / "step20_key_findings.csv")
    s20_model_comparison = read_csv(STEP20 / "step20_model_comparison.csv")
    s20_model_validation = read_csv(STEP20 / "step20_model_validation.csv")
    s20_probability = read_csv(STEP20 / "step20_probability_comparison.csv")
    s21_checks = read_csv(STEP21 / "step21_consistency_checks.csv")
    s22_checks = read_csv(STEP22 / "step22_v3_consistency_checks.csv")
    s22_summary = read_csv(STEP22 / "step22_v3_monte_carlo_summary.csv")
    s22_probability = read_csv(STEP22 / "step22_v3_probability_by_location.csv")
    s22_tau = read_csv(STEP22 / "step22_v3_tau_sensitivity.csv")
    s22_matrices = read_csv(STEP22 / "step22_v3_transition_matrices_by_location.csv")
    s22_sources = read_csv(STEP22 / "step22_v3_transition_row_sources.csv")

    # -----------------------------------------------------------------
    # 4. AUDIT PASS COUNTS FROM PREVIOUS STEPS
    # -----------------------------------------------------------------
    previous_checks = []
    for name, frame in [
        ("Step 20", s20_checks),
        ("Step 21", s21_checks),
        ("Step 22 v3", s22_checks),
    ]:
        assert frame is not None
        values = frame["passed"].astype(str).str.strip().str.lower()
        passed = int(values.isin(["true", "1", "yes"]).sum())
        total = len(frame)
        failed = total - passed
        previous_checks.append({"step": name, "total_checks": total,
                                "passed": passed, "failed": failed})
        add_check(checks, f"{name} consistency checks all passed", failed == 0,
                  f"Total={total}; passed={passed}; failed={failed}")
    save_csv(pd.DataFrame(previous_checks), "step23_previous_step_check_summary.csv")

    # Step 21 report deliverables inventory. The user's listing currently
    # shows only the checks CSV and notes TXT; flag rather than silently
    # assuming the old 6+17+20 report assets are present.
    s21_files = sorted(p.name for p in STEP21.iterdir() if p.is_file())
    s21_visual_table_files = [
        name for name in s21_files
        if name.lower().endswith((".png", ".jpg", ".jpeg", ".svg", ".csv", ".xlsx"))
        and name not in {"step21_consistency_checks.csv"}
    ]
    add_check(checks, "Step 21 report artifacts inventoried", len(s21_visual_table_files) > 0,
              f"Files in Step 21 folder={s21_files}; report artifacts excluding checks={s21_visual_table_files}",
              severity="warning")

    # -----------------------------------------------------------------
    # 5. INTERARRIVAL DEFINITION AUDIT FROM RAW EVENT FILE
    # -----------------------------------------------------------------
    required_event_cols = {"session_id", "location_id", "start_seq", "end_seq", "inter_event_sec"}
    missing_event_cols = sorted(required_event_cols - set(events.columns))
    add_check(checks, "Event file has required interarrival columns", not missing_event_cols,
              f"Missing={missing_event_cols if missing_event_cols else 'none'}")
    if missing_event_cols:
        raise ValueError(f"Missing event columns: {missing_event_cols}")

    for col in ["start_seq", "end_seq", "inter_event_sec"]:
        events[col] = pd.to_numeric(events[col], errors="coerce")
    events = events.sort_values(["session_id", "start_seq"]).copy()
    events["previous_start"] = events.groupby("session_id")["start_seq"].shift(1)
    events["previous_end"] = events.groupby("session_id")["end_seq"].shift(1)
    events["start_to_start_sec"] = events["start_seq"] - events["previous_start"]
    events["previous_end_to_next_start_sec"] = events["start_seq"] - events["previous_end"]
    pairs = events[events["previous_start"].notna()].copy()
    pairs["stored_idle_gap_matches"] = np.isclose(
        pairs["inter_event_sec"].to_numpy(dtype=float),
        pairs["previous_end_to_next_start_sec"].to_numpy(dtype=float),
        equal_nan=False,
    )
    event_count = len(events)
    n_sessions = int(events["session_id"].nunique())
    n_locations = int(events["location_id"].nunique())
    n_gaps = int(pairs["start_to_start_sec"].notna().sum())
    mean_start_gap = float(pairs["start_to_start_sec"].mean())
    mean_idle_gap = float(pairs["previous_end_to_next_start_sec"].mean())
    stored_gap_nonnull = int(pairs["inter_event_sec"].notna().sum())
    idle_mismatches = int((~pairs["stored_idle_gap_matches"]).sum())

    interarrival_audit = pd.DataFrame([
        {"measure": "disconnect_event_count", "definition": "Số sự kiện mất kết nối", "n": event_count, "mean_seconds": np.nan, "mismatches": np.nan},
        {"measure": "start_to_start_interarrival", "definition": "start_seq hiện tại - start_seq trước đó trong cùng session", "n": n_gaps, "mean_seconds": mean_start_gap, "mismatches": np.nan},
        {"measure": "previous_end_to_next_start_idle_gap", "definition": "start_seq hiện tại - end_seq trước đó trong cùng session", "n": stored_gap_nonnull, "mean_seconds": mean_idle_gap, "mismatches": idle_mismatches},
    ])
    save_csv(interarrival_audit, "step23_interarrival_definition_audit.csv")
    add_check(checks, "Expected disconnect event count", event_count == EXPECTED_EVENTS,
              f"Observed={event_count}; expected={EXPECTED_EVENTS}")
    add_check(checks, "Expected number of start-to-start interarrivals", n_gaps == EXPECTED_INTERARRIVALS,
              f"Observed={n_gaps}; expected={EXPECTED_INTERARRIVALS}")
    add_check(checks, "Stored inter_event_sec matches end-to-start definition",
              stored_gap_nonnull == EXPECTED_INTERARRIVALS and idle_mismatches == 0,
              f"Non-null={stored_gap_nonnull}; mismatches={idle_mismatches}")
    add_check(checks, "Start-to-start mean interarrival matches validated Step 18 result",
              abs(mean_start_gap - 6.559597523219814) < 1e-8,
              f"Recomputed mean={mean_start_gap:.12f} seconds")

    # -----------------------------------------------------------------
    # 6. WILCOXON AUDIT - STEP 19 AUTHORITATIVE RESULT
    # -----------------------------------------------------------------
    wilcoxon_required = ["paired_locations", "morning_mean_rate", "afternoon_mean_rate",
                         "mean_rate_difference_morning_minus_afternoon", "wilcoxon_statistic",
                         "wilcoxon_p_value", "wilcoxon_zero_method", "wilcoxon_method",
                         "wilcoxon_continuity_correction"]
    missing_wilcoxon = [c for c in wilcoxon_required if c not in s19_time.columns]
    add_check(checks, "Step 19 Wilcoxon output schema valid", not missing_wilcoxon,
              f"Missing={missing_wilcoxon if missing_wilcoxon else 'none'}")
    if missing_wilcoxon:
        raise ValueError(f"Step 19 time comparison missing columns: {missing_wilcoxon}")
    if len(s19_time) != 1:
        raise ValueError(f"Expected one Step 19 time-comparison row; got {len(s19_time)}")
    time_row = s19_time.iloc[0]
    wilcoxon_p = float(time_row["wilcoxon_p_value"])
    wilcoxon_stat = float(time_row["wilcoxon_statistic"])
    wilcoxon_method = str(time_row["wilcoxon_method"])
    wilcoxon_zero = str(time_row["wilcoxon_zero_method"])
    continuity = str(time_row["wilcoxon_continuity_correction"])
    add_check(checks, "Wilcoxon p-value is above 0.05", wilcoxon_p > WILCOXON_ALPHA,
              f"p={wilcoxon_p:.15f}; alpha={WILCOXON_ALPHA}")
    add_check(checks, "Wilcoxon configuration matches documented method",
              wilcoxon_method == "approx" and wilcoxon_zero == "wilcox" and continuity.lower() in ["false", "0"],
              f"method={wilcoxon_method}; zero_method={wilcoxon_zero}; continuity_correction={continuity}")

    # -----------------------------------------------------------------
    # 7. POISSON COUNT HETEROGENEITY AND LOCATION TEST
    # -----------------------------------------------------------------
    poisson_stats = {}
    if poisson is not None and "disconnect_events" in poisson.columns:
        counts = pd.to_numeric(poisson["disconnect_events"], errors="coerce").dropna()
        if len(counts):
            mean_count = float(counts.mean())
            variance_count = float(counts.var(ddof=1))
            fano = variance_count / mean_count if mean_count > 0 else np.nan
            poisson_stats = {
                "sessions": int(len(counts)),
                "mean_disconnects_per_5min": mean_count,
                "sample_variance_disconnects": variance_count,
                "fano_factor": fano,
            }
    else:
        mean_count = variance_count = fano = np.nan
        poisson_stats = {}

    location_test_p = np.nan
    if s19_location_test is not None and not s19_location_test.empty:
        p_col = find_column(s19_location_test, ["p_value", "location_rate_p_value", "kruskal_p_value"])
        if p_col:
            location_test_p = numeric_value(s19_location_test.iloc[0][p_col])

    # -----------------------------------------------------------------
    # 8. STEP 18 EXPONENTIAL GOF SUMMARY
    # -----------------------------------------------------------------
    exp_overall = s18_overall.iloc[0].to_dict() if not s18_overall.empty else {}
    # Keep the original file columns as a separate evidence table.
    if not s18_overall.empty:
        save_csv(s18_overall, "step23_step18_exponential_overall_source.csv")
    exp_gof_p = np.nan
    exp_gof_ks = np.nan
    exp_gof_mean = mean_start_gap
    exp_gof_n = n_gaps
    exp_gof_cv = np.nan
    # Search common spelling/casing from the source summary.
    for key, val in exp_overall.items():
        k = str(key).lower()
        if "bootstrap_p_value" in k or "p_value" in k:
            candidate = numeric_value(val)
            if np.isfinite(candidate):
                exp_gof_p = candidate
        if "ks_statistic" in k:
            exp_gof_ks = numeric_value(val)
        if "mean_interarrival" in k or "mean_gap" in k:
            candidate = numeric_value(val)
            if np.isfinite(candidate):
                exp_gof_mean = candidate
        if "interarrival_cv" in k:
            exp_gof_cv = numeric_value(val)
        if "interarrival_observations" in k or k == "n_interarrival":
            exp_gof_n = int(numeric_value(val, exp_gof_n))
    # Step 20 may preserve prefixed copies of Step 18 summary fields.
    if not np.isfinite(exp_gof_p):
        candidates = [c for c in s20_model_validation.columns if c.endswith("bootstrap_p_value") and "step18" in c]
        for c in candidates:
            vals = pd.to_numeric(s20_model_validation[c], errors="coerce").dropna()
            if not vals.empty:
                exp_gof_p = float(vals.iloc[0])
                break

    # -----------------------------------------------------------------
    # 9. STEP 22 V3 RESULTS AND ROBUSTNESS
    # -----------------------------------------------------------------
    required_s22 = ["location_id", "start_scenario", "duration_seconds", "n_simulations",
                    "simulated_no_disconnect_sessions", "exact_markov_log10_probability_no_disconnect",
                    "dirichlet_posterior_ci95_lower_log10", "dirichlet_posterior_ci95_upper_log10",
                    "rank_by_exact_probability"]
    missing_s22 = [c for c in required_s22 if c not in s22_summary.columns]
    add_check(checks, "Step 22 v3 summary schema valid", not missing_s22,
              f"Missing={missing_s22 if missing_s22 else 'none'}")
    if missing_s22:
        raise ValueError(f"Step 22 v3 summary missing columns: {missing_s22}")
    start_good = s22_summary[s22_summary["start_scenario"].eq("start_good")].copy()
    start_good["exact_markov_log10_probability_no_disconnect"] = pd.to_numeric(
        start_good["exact_markov_log10_probability_no_disconnect"], errors="coerce")
    start_good["rank_by_exact_probability"] = pd.to_numeric(
        start_good["rank_by_exact_probability"], errors="coerce")
    start_good["duration_seconds"] = pd.to_numeric(start_good["duration_seconds"], errors="coerce")
    start_good["n_simulations"] = pd.to_numeric(start_good["n_simulations"], errors="coerce")
    start_good["simulated_no_disconnect_sessions"] = pd.to_numeric(
        start_good["simulated_no_disconnect_sessions"], errors="coerce")
    add_check(checks, "Step 22 has 15 start-Good location estimates",
              len(start_good) == EXPECTED_LOCATIONS and start_good["location_id"].nunique() == EXPECTED_LOCATIONS,
              f"Rows={len(start_good)}; locations={start_good['location_id'].nunique()}")
    add_check(checks, "Step 22 duration is 1,800 seconds",
              bool((start_good["duration_seconds"] == EXPECTED_DURATION_SECONDS).all()),
              f"Durations={sorted(start_good['duration_seconds'].dropna().unique().tolist())}")
    add_check(checks, "Step 22 uses 100,000 simulations per location",
              bool((start_good["n_simulations"] == EXPECTED_MONTE_CARLO_PER_CASE).all()),
              f"Simulation counts={sorted(start_good['n_simulations'].dropna().unique().tolist())}")
    add_check(checks, "Step 22 log10 probabilities are finite",
              bool(np.isfinite(start_good["exact_markov_log10_probability_no_disconnect"]).all()),
              f"Non-finite values={int((~np.isfinite(start_good['exact_markov_log10_probability_no_disconnect'])).sum())}")

    # Flag pooled-only rows and preserve the fact in report tables.
    if "uses_prior_only_row" in start_good.columns:
        start_good["uses_prior_only_row"] = start_good["uses_prior_only_row"].astype(str).str.lower().isin(["true", "1", "yes"])
    elif "rows_with_zero_local_outgoing_transitions" in start_good.columns:
        start_good["uses_prior_only_row"] = pd.to_numeric(
            start_good["rows_with_zero_local_outgoing_transitions"], errors="coerce").fillna(0).gt(0)
    else:
        start_good["uses_prior_only_row"] = False

    # Include prior-only state names from row-source detail.
    if "row_source" in s22_sources.columns:
        prior_only = s22_sources[s22_sources["row_source"].astype(str).str.contains("prior_only", case=False, na=False)]
        prior_only_map = prior_only.groupby("location_id")["from_state"].apply(lambda x: "; ".join(sorted(set(x.astype(str))))).to_dict()
    else:
        prior_only_map = {}
    start_good["prior_only_states"] = start_good["location_id"].map(prior_only_map).fillna("")

    keep_s22_cols = [
        "location_id", "rank_by_exact_probability", "exact_markov_log10_probability_no_disconnect",
        "dirichlet_posterior_median_log10", "dirichlet_posterior_ci95_lower_log10",
        "dirichlet_posterior_ci95_upper_log10", "simulated_no_disconnect_sessions",
        "n_simulations", "uses_prior_only_row", "prior_only_states",
    ]
    keep_s22_cols = [c for c in keep_s22_cols if c in start_good.columns]
    ranking = start_good[keep_s22_cols].sort_values("rank_by_exact_probability").copy()
    save_csv(ranking, "step23_probability_30min_start_good_by_location.csv")

    # Tau sensitivity: confirm whether top-4 ordering remains the same.
    s22_tau = s22_tau.copy()
    s22_tau["tau"] = pd.to_numeric(s22_tau["tau"], errors="coerce")
    s22_tau["log10_exact_probability_no_disconnect"] = pd.to_numeric(
        s22_tau["log10_exact_probability_no_disconnect"], errors="coerce")
    tau_top_orders = {}
    for tau, group in s22_tau[s22_tau["start_scenario"].eq("start_good")].groupby("tau"):
        ordered = group.sort_values("log10_exact_probability_no_disconnect", ascending=False)
        tau_top_orders[float(tau)] = ordered["location_id"].astype(str).head(4).tolist()
    top4_consistent = bool(tau_top_orders) and len({tuple(v) for v in tau_top_orders.values()}) == 1
    add_check(checks, "Top-four order stable across tau sensitivity",
              top4_consistent, f"Top-four by tau={tau_top_orders}")
    save_csv(s22_tau, "step23_tau_sensitivity_source.csv")

    # Monte Carlo resolution warning.
    zero_mc = int((start_good["simulated_no_disconnect_sessions"] == 0).sum())
    n_cases = len(start_good)
    approx_upper_zero = 1.0 - (0.05 ** (1.0 / EXPECTED_MONTE_CARLO_PER_CASE))
    mc_note = (
        f"{zero_mc}/{n_cases} khu vực có 0 phiên sống sót trong {EXPECTED_MONTE_CARLO_PER_CASE:,} lần mô phỏng. "
        f"Với 0 thành công/100.000 lần, cận trên Wilson 95% xấp xỉ "
        f"{3.84146 / EXPECTED_MONTE_CARLO_PER_CASE:.8g}; không được diễn giải tỷ lệ Monte Carlo bằng 0 "
        "thành xác suất toán học bằng 0. Dùng log10 xác suất Markov để mô tả các giá trị cực nhỏ."
    )
    add_check(checks, "Monte Carlo zero-success interpretation documented",
              zero_mc == n_cases,
              f"Zero-success cases={zero_mc}/{n_cases}; resolution=1/N={1/EXPECTED_MONTE_CARLO_PER_CASE:.8g}; approximate exact upper 95%={approx_upper_zero:.8g}",
              severity="interpretation")

    # -----------------------------------------------------------------
    # 10. REPORT-READY KEY FINDINGS TABLE
    # -----------------------------------------------------------------
    key_records = [
        {"topic": "Dataset", "measure": "Số phiên đo", "value": n_sessions, "interpretation": "Mỗi phiên có độ dài kế hoạch 5 phút."},
        {"topic": "Dataset", "measure": "Số khu vực", "value": n_locations, "interpretation": "Phạm vi nghiên cứu UIT Public."},
        {"topic": "Events", "measure": "Tổng số sự kiện mất kết nối", "value": event_count, "interpretation": "Số episode được ghi nhận trong 30 phiên."},
        {"topic": "Interarrival", "measure": "Số khoảng start-to-start", "value": n_gaps, "interpretation": "Khoảng cách giữa hai thời điểm bắt đầu sự kiện liên tiếp trong cùng phiên."},
        {"topic": "Interarrival", "measure": "Trung bình start-to-start (giây)", "value": mean_start_gap, "interpretation": "Định nghĩa được Step 18 sử dụng cho phân tích interarrival."},
        {"topic": "Idle gap", "measure": "Trung bình end-to-start (giây)", "value": mean_idle_gap, "interpretation": "Thời gian từ khi episode trước kết thúc đến episode kế tiếp bắt đầu; không thay thế interarrival."},
        {"topic": "Wilcoxon", "measure": "p-value Sáng so với Chiều", "value": wilcoxon_p, "interpretation": "Không bác bỏ H0 ở mức 5%; chưa đủ bằng chứng về khác biệt có ý nghĩa thống kê." if wilcoxon_p > 0.05 else "Bác bỏ H0 ở mức 5%."},
        {"topic": "Wilcoxon", "measure": "Thống kê Wilcoxon", "value": wilcoxon_stat, "interpretation": f"method={wilcoxon_method}; zero_method={wilcoxon_zero}; continuity correction={continuity}."},
        {"topic": "Exponential GOF", "measure": "Bootstrap p-value pooled", "value": exp_gof_p, "interpretation": "Lấy từ bảng Step 18 tổng thể nếu có trường p-value."},
        {"topic": "Exponential GOF", "measure": "KS statistic pooled", "value": exp_gof_ks, "interpretation": "Lấy từ bảng Step 18 tổng thể nếu có trường KS."},
        {"topic": "Markov Monte Carlo", "measure": "Thời lượng mô phỏng (giây)", "value": EXPECTED_DURATION_SECONDS, "interpretation": "1.800 giây = 30 phút."},
        {"topic": "Markov Monte Carlo", "measure": "Số mô phỏng mỗi khu vực/kịch bản", "value": EXPECTED_MONTE_CARLO_PER_CASE, "interpretation": "Tỷ lệ mô phỏng không có thành công không đồng nghĩa xác suất thực bằng 0."},
        {"topic": "Markov Monte Carlo", "measure": "Số khu vực có 0 phiên sống sót", "value": f"{zero_mc}/{n_cases}", "interpretation": "Dùng xác suất Markov trên thang log10 thay cho ước lượng tần suất MC ở vùng xác suất cực nhỏ."},
        {"topic": "Markov Monte Carlo", "measure": "Khu vực đứng đầu theo ước lượng điểm", "value": ranking.iloc[0]["location_id"], "interpretation": "Đứng đầu theo xác suất mô hình; khoảng hậu nghiệm của các khu vực đầu bảng chồng lấn nên không khẳng định vượt trội có ý nghĩa."},
        {"topic": "Robustness", "measure": "Thứ tự top 4 có ổn định theo tau", "value": top4_consistent, "interpretation": str(tau_top_orders)},
        {"topic": "Audit", "measure": "Step 20 checks", "value": f"{previous_checks[0]['passed']}/{previous_checks[0]['total_checks']}", "interpretation": "Tất cả kiểm tra Step 20 phải đạt."},
        {"topic": "Audit", "measure": "Step 21 checks", "value": f"{previous_checks[1]['passed']}/{previous_checks[1]['total_checks']}", "interpretation": "88 checks đạt, nhưng cần lưu ý file hình/bảng Step 21 hiện không có trong thư mục theo inventory."},
        {"topic": "Audit", "measure": "Step 22 v3 checks", "value": f"{previous_checks[2]['passed']}/{previous_checks[2]['total_checks']}", "interpretation": "Tất cả kiểm tra Step 22 v3 phải đạt."},
    ]
    if poisson_stats:
        key_records.extend([
            {"topic": "Poisson counts", "measure": "Trung bình số event/phiên 5 phút", "value": poisson_stats["mean_disconnects_per_5min"], "interpretation": "Tính từ wifi_poisson_5min.csv."},
            {"topic": "Poisson counts", "measure": "Phương sai số event/phiên 5 phút", "value": poisson_stats["sample_variance_disconnects"], "interpretation": "Phương sai mẫu, ddof=1."},
            {"topic": "Poisson counts", "measure": "Fano factor giữa phiên", "value": poisson_stats["fano_factor"], "interpretation": "Variance/mean; lớn hơn 1 cho thấy overdispersion ở mức đếm theo phiên."},
        ])
    if np.isfinite(location_test_p):
        key_records.append({"topic": "Location test", "measure": "p-value khác biệt tỷ lệ theo khu vực", "value": location_test_p, "interpretation": "Diễn giải theo kiểm định Step 19; số phiên mỗi khu vực còn hạn chế."})
    key_df = pd.DataFrame(key_records)
    save_csv(key_df, "step23_key_findings.csv")

    # -----------------------------------------------------------------
    # 11. REPORT FIGURES (REGENERATED HERE, NOT ASSUMED FROM STEP 21)
    # -----------------------------------------------------------------
    plt.figure(figsize=(10, 6))
    plot_loc = s19_loc.sort_values("mean_rate_per_min", ascending=True)
    plt.barh(plot_loc["location_id"].astype(str), pd.to_numeric(plot_loc["mean_rate_per_min"], errors="coerce"))
    plt.xlabel("Mean disconnect events per minute")
    plt.ylabel("Location")
    plt.title("Disconnect rate by location - UIT Public")
    plt.tight_layout()
    plt.savefig(OUT / "step23_disconnect_rate_by_location.png", dpi=180)
    plt.close()

    if len(pairs):
        plt.figure(figsize=(9, 5))
        plt.hist(pairs["start_to_start_sec"].dropna(), bins=35, density=True)
        plt.xlabel("Start-to-start interarrival (seconds)")
        plt.ylabel("Density")
        plt.title("Observed interarrival times - start-to-start definition")
        plt.tight_layout()
        plt.savefig(OUT / "step23_interarrival_histogram.png", dpi=180)
        plt.close()

    rank_plot = ranking.sort_values("exact_markov_log10_probability_no_disconnect", ascending=True)
    y = np.arange(len(rank_plot))
    x = rank_plot["exact_markov_log10_probability_no_disconnect"].astype(float).to_numpy()
    med_col = "dirichlet_posterior_median_log10"
    lo_col = "dirichlet_posterior_ci95_lower_log10"
    hi_col = "dirichlet_posterior_ci95_upper_log10"
    if all(c in rank_plot.columns for c in [lo_col, hi_col]):
        med = pd.to_numeric(rank_plot[med_col], errors="coerce").to_numpy() if med_col in rank_plot else x
        lo = pd.to_numeric(rank_plot[lo_col], errors="coerce").to_numpy()
        hi = pd.to_numeric(rank_plot[hi_col], errors="coerce").to_numpy()
        left = np.maximum(0.0, med - lo)
        right = np.maximum(0.0, hi - med)
        plt.figure(figsize=(10, 7))
        plt.errorbar(med, y, xerr=np.vstack([left, right]), fmt="o", capsize=3)
        plt.scatter(x, y, marker="x", label="Posterior-mean transition matrix")
        plt.yticks(y, rank_plot["location_id"].astype(str))
        plt.xlabel("log10 P(no Disconnected during 30 minutes)")
        plt.ylabel("Location")
        plt.title("30-minute continuity probability by location\nDirichlet posterior 95% intervals")
        plt.legend()
        plt.tight_layout()
        plt.savefig(OUT / "step23_30min_probability_log10.png", dpi=180)
        plt.close()

    # Tau sensitivity plot: show the six top locations under tau=20.
    top_locations = ranking.head(6)["location_id"].astype(str).tolist()
    tau_plot = s22_tau[(s22_tau["start_scenario"].eq("start_good")) &
                       (s22_tau["location_id"].astype(str).isin(top_locations))].copy()
    plt.figure(figsize=(9, 5))
    for loc in top_locations:
        sub = tau_plot[tau_plot["location_id"].astype(str).eq(loc)].sort_values("tau")
        if not sub.empty:
            plt.plot(sub["tau"], sub["log10_exact_probability_no_disconnect"], marker="o", label=loc)
    plt.xlabel("Prior concentration tau")
    plt.ylabel("log10 probability")
    plt.title("Sensitivity of 30-minute continuity estimates to tau\nTop six locations at tau=20")
    plt.legend(title="Location")
    plt.tight_layout()
    plt.savefig(OUT / "step23_tau_sensitivity_top6.png", dpi=180)
    plt.close()

    # -----------------------------------------------------------------
    # 12. VIETNAMESE REPORT TEXT
    # -----------------------------------------------------------------
    morning = float(time_row["morning_mean_rate"])
    afternoon = float(time_row["afternoon_mean_rate"])
    diff = float(time_row["mean_rate_difference_morning_minus_afternoon"])
    top3 = ranking.head(3)[["location_id", "exact_markov_log10_probability_no_disconnect"]]
    top3_text = ", ".join(
        f"{r.location_id} (log10 P={float(r.exact_markov_log10_probability_no_disconnect):.3f})"
        for r in top3.itertuples(index=False)
    )
    prior_only_locations = sorted(set(prior_only_map.keys()))
    prior_only_text = ", ".join(prior_only_locations) if prior_only_locations else "không có"

    report_lines = [
        "# TỔNG HỢP KẾT QUẢ PHÂN TÍCH TV3 – STEP 23",
        "",
        "## 1. Dữ liệu nghiên cứu",
        f"Bộ dữ liệu gồm {n_sessions} phiên đo tại {n_locations} khu vực, với {event_count} episode mất kết nối. "
        "Phạm vi SSID là UIT Public. Các phân tích Markov sử dụng 9.000 quan sát một giây; một khoảng thời gian bất thường 44,627 giây được loại khỏi ước lượng chuyển trạng thái, còn dữ liệu quan sát gốc được giữ nguyên.",
        "",
        "## 2. Định nghĩa interarrival",
        f"Interarrival trong Step 18 được xác định theo start-to-start: hiệu giữa start_seq của hai sự kiện liên tiếp trong cùng phiên. Audit tính lại được {n_gaps} khoảng, trung bình {mean_start_gap:.6f} giây. Cột inter_event_sec đo end-to-start, trung bình {mean_idle_gap:.6f} giây; cả {stored_gap_nonnull} giá trị đều khớp công thức này (số sai khác: {idle_mismatches}). Hai đại lượng không thay thế cho nhau.",
        "",
        "## 3. So sánh buổi sáng và buổi chiều",
        f"Trung bình tỷ lệ sự kiện mất kết nối là {morning:.6f} event/phút vào buổi sáng và {afternoon:.6f} event/phút vào buổi chiều; chênh lệch sáng-trừ-chiều là {diff:.6f}. Kiểm định Wilcoxon signed-rank hai phía cho W={wilcoxon_stat:.3f}, p={wilcoxon_p:.6f} (zero_method={wilcoxon_zero}, method={wilcoxon_method}, continuity correction={continuity}). Vì p {'>' if wilcoxon_p > WILCOXON_ALPHA else '<='} 0,05, {'chưa có đủ bằng chứng thống kê về sự khác biệt có ý nghĩa giữa hai thời điểm' if wilcoxon_p > WILCOXON_ALPHA else 'có bằng chứng thống kê về sự khác biệt giữa hai thời điểm'} ở mức ý nghĩa 5%.",
        "",
        "## 4. Kiểm định interarrival theo phân phối mũ",
        f"Step 18 dùng {n_gaps} khoảng interarrival start-to-start, với trung bình tính lại {mean_start_gap:.6f} giây. "
        + (f"Bootstrap p-value pooled được ghi nhận là {exp_gof_p:.6g}; " if np.isfinite(exp_gof_p) else "Không trích xuất được bootstrap p-value pooled từ file tổng hợp Step 18; cần đối chiếu exponential_gof_overall.csv. ")
        + (f"KS statistic={exp_gof_ks:.6f}. " if np.isfinite(exp_gof_ks) else "")
        + "Kết quả kiểm định cần được diễn giải theo đúng giả định mô hình và không đồng nghĩa mọi phiên/khu vực đều có cùng cường độ sự kiện.",
        "",
        "## 5. Mô phỏng Markov 30 phút",
        f"Step 22 v3 ngoại suy xác suất không rơi vào trạng thái Disconnected trong 1.800 giây từ ma trận Markov theo khu vực. Các khu vực đứng đầu theo ước lượng điểm ở kịch bản bắt đầu từ Good là: {top3_text}. Đây là xác suất theo mô hình, không phải xác suất đo trực tiếp trong phiên thực nghiệm 30 phút.",
        f"Trong 100.000 đường mô phỏng cho mỗi khu vực, {zero_mc}/{n_cases} khu vực ghi nhận 0 đường sống sót. Độ phân giải tần suất Monte Carlo là 1/100.000 = 0,00001; do đó tỷ lệ mô phỏng bằng 0 không chứng minh xác suất toán học bằng 0. Phân tích dùng log10 xác suất Markov để biểu diễn các giá trị cực nhỏ.",
        f"Mức độ pooling tau được khảo sát tại 5, 20 và 50. Thứ tự top 4 có ổn định giữa các mức tau hay không: {'Có' if top4_consistent else 'Không'}. Các hàng prior-only nằm tại: {prior_only_text}. Những khu vực này cần được đánh dấu khi diễn giải do thiếu chuyển tiếp địa phương ở ít nhất một trạng thái.",
        "Khoảng 95% được tạo từ phân phối hậu nghiệm Dirichlet của các hàng chuyển trạng thái; đây là khoảng tin cậy Bayes hậu nghiệm (credible interval), không gọi là khoảng tin cậy tần suất.",
        "",
        "## 6. Kiểm tra chất lượng và giới hạn",
        f"Step 20: {previous_checks[0]['passed']}/{previous_checks[0]['total_checks']} checks đạt; Step 21: {previous_checks[1]['passed']}/{previous_checks[1]['total_checks']} checks đạt; Step 22 v3: {previous_checks[2]['passed']}/{previous_checks[2]['total_checks']} checks đạt.",
        f"Lưu ý về sản phẩm Step 21: thư mục hiện chứa {len(s21_files)} file: {', '.join(s21_files)}. Vì các bảng/hình Step 21 trước đây không hiện diện trong thư mục ở thời điểm kiểm kê, Step 23 đã tạo lại các hình tổng hợp cần thiết trong thư mục riêng.",
        "Mỗi khu vực chỉ có hai phiên đo 5 phút. Kết quả 30 phút là ngoại suy theo giả định Markov đồng nhất theo thời gian và không thay thế phép đo trực tiếp 30 phút. Tiêu chí không có bất kỳ tick Disconnected nào nghiêm ngặt hơn tiêu chí một cuộc gọi trực tuyến thực tế không bị ngắt.",
        "",
        "## 7. Tệp đầu ra Step 23",
        "Các bảng CSV và hình PNG trong thư mục tv3_step23_final_report_integration là sản phẩm tổng hợp. Không có dữ liệu gốc hoặc kết quả Step 18–22 nào bị ghi đè.",
    ]
    (OUT / "step23_final_report_sections_vi.md").write_text("\n\n".join(report_lines), encoding="utf-8")

    # -----------------------------------------------------------------
    # 13. FINAL CHECKS AND SUMMARY
    # -----------------------------------------------------------------
    checks_df = pd.DataFrame(checks)
    save_csv(checks_df, "step23_consistency_checks.csv")
    total = len(checks_df)
    passed = int(checks_df["passed"].sum())
    # Warnings are reported separately and do not count as blocking failures.
    blocking_checks = checks_df[checks_df["severity"] != "warning"]
    failed = int((~blocking_checks["passed"]).sum())
    warnings = checks_df[(checks_df["severity"] == "warning") & (~checks_df["passed"])]

    summary_lines = [
        "STEP 23 - FINAL REPORT INTEGRATION COMPLETED",
        "UIT WIFI STABILITY RESEARCH - TV3",
        "",
        f"Checks: {passed}/{total} passed; {failed} failed",
        f"Warnings: {len(warnings)}",
        f"Sessions: {n_sessions}; locations: {n_locations}; disconnect episodes: {event_count}",
        f"Start-to-start interarrivals: {n_gaps}; mean={mean_start_gap:.6f} sec",
        f"End-to-start idle gaps: {stored_gap_nonnull}; mean={mean_idle_gap:.6f} sec; mismatches={idle_mismatches}",
        f"Wilcoxon p-value: {wilcoxon_p:.15f}",
        f"Step 22 v3 top location by point estimate (start_good): {ranking.iloc[0]['location_id']}",
        f"Top-four stable across tau: {top4_consistent}",
        f"Zero Monte Carlo successes: {zero_mc}/{n_cases}",
        "",
        "Warnings:",
    ]
    if warnings.empty:
        summary_lines.append("None")
    else:
        for row in warnings.itertuples(index=False):
            summary_lines.append(f"- {row.check}: {row.detail}")
    summary_lines.extend(["", f"Output directory: {OUT}"])
    (OUT / "step23_summary.txt").write_text("\n".join(summary_lines), encoding="utf-8")

    print("\n" + "=" * 78)
    print("STEP 23 COMPLETED")
    print("=" * 78)
    print(f"Checks: {passed}/{total} passed; {failed} failed")
    print(f"Warnings: {len(warnings)}")
    print(f"Wilcoxon p-value: {wilcoxon_p:.15f}")
    print(f"Start-to-start mean interarrival: {mean_start_gap:.6f} sec")
    print(f"End-to-start mean idle gap: {mean_idle_gap:.6f} sec")
    print(f"Step 22 v3 top point estimate: {ranking.iloc[0]['location_id']}")
    print(f"Top-four stable across tau: {top4_consistent}")
    print(f"Output directory: {OUT}")
    if failed:
        print("\nFailed checks:")
        print(checks_df.loc[~checks_df["passed"], ["check", "detail"]].to_string(index=False))
    if not warnings.empty:
        print("\nWarnings:")
        print(warnings[["check", "detail"]].to_string(index=False))
    return 0 if failed == 0 else 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print("\nSTEP 23 FAILED")
        print(f"{type(exc).__name__}: {exc}")
        traceback.print_exc()
        raise SystemExit(1)
