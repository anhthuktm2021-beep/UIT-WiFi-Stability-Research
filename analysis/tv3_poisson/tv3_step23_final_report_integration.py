from __future__ import annotations

"""
STEP 23 - FINAL REPORT INTEGRATION & CONSISTENCY AUDIT
UIT WIFI STABILITY RESEARCH - TV3

- Reads verified Step 18-22 outputs and processed event/Markov/Poisson data.
- Does not refit models, modify raw data, or overwrite previous step folders.
- Recursively audits Step 21 tables and figure catalog.
- Creates report-ready CSV tables, PNG figures, Vietnamese Markdown report,
  source inventory, and consistency audit in a separate output directory.
"""

from pathlib import Path
import traceback

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


# =====================================================================
# 1. PATHS AND CONFIGURATION
# =====================================================================
ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "processed"
RESULTS = ROOT / "results"

EVENT_FILE = DATA / "wifi_disconnect_events.csv"
MARKOV_FILE = DATA / "wifi_markov_internet.csv"
POISSON_FILE = DATA / "wifi_poisson_5min.csv"

STEP18 = RESULTS / "tv3_step18_exponential_gof_timestamp"
STEP19 = RESULTS / "tv3_step19_stratified_poisson_timestamp_v2"
STEP20 = RESULTS / "tv3_step20_final_model_selection_timestamp_v2"
STEP21 = RESULTS / "tv3_step21_report_visuals_timestamp_v2"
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
EXPECTED_START_GAP_MEAN = 6.559597523219814

EXPECTED_TIMESTAMP_INTERARRIVALS = 1291
EXPECTED_TIMESTAMP_EVENT_PAIRS = 1292
EXPECTED_TIMESTAMP_EXCLUDED = 1
EXPECTED_TIMESTAMP_MEAN = 6.546548412083657
EXPECTED_TIMESTAMP_CV = 1.705084393749284
EXPECTED_TIMESTAMP_KS = 0.2557977414634562
EXPECTED_TIMESTAMP_BOOTSTRAP_P = 0.0001999600079984003
EXPECTED_TIMESTAMP_BOOTSTRAP_REPLICATES = 5000


# =====================================================================
# 2. HELPERS
# =====================================================================
def add_check(
    checks: list[dict],
    name: str,
    passed: bool,
    detail: str,
    severity: str = "required",
) -> None:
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


def find_column(frame: pd.DataFrame, candidates: list[str]) -> str | None:
    for candidate in candidates:
        if candidate in frame.columns:
            return candidate
    return None


def save_csv(frame: pd.DataFrame, name: str) -> Path:
    path = OUT / name
    frame.to_csv(path, index=False, encoding="utf-8-sig")
    return path


def truth_count(series: pd.Series) -> int:
    values = series.astype(str).str.strip().str.lower()
    return int(values.isin(["true", "1", "yes"]).sum())


def relative_or_absolute(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


# =====================================================================
# 3. STEP 21 RECURSIVE INVENTORY
# =====================================================================
def inventory_step21(checks: list[dict]) -> dict:
    """
    Step 21 uses nested tables/ and figures/ directories.
    Catalog may be inside tables/ or at the Step 21 root.
    This function inventories actual files; catalog entries are not
    treated as proof that image files exist.
    """
    if not STEP21.exists():
        add_check(
            checks, "Step 21 output directory exists", False,
            f"Missing directory: {STEP21}", severity="warning",
        )
        return {
            "files": [], "table_files": [], "figure_files": [],
            "expected_figures": [], "missing_figures": [],
            "catalog_path": None,
        }

    files = sorted(p for p in STEP21.rglob("*") if p.is_file())
    table_files = [
        p for p in files
        if p.suffix.lower() in {".csv", ".xlsx"}
        and p.name.lower() != "step21_consistency_checks.csv"
    ]
    figure_files = [
        p for p in files
        if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".svg"}
    ]

    candidates = [
        STEP21 / "tables" / "step21_figure_catalog.csv",
        STEP21 / "step21_figure_catalog.csv",
    ]
    catalog_path = next((p for p in candidates if p.exists()), None)

    expected_figures: list[str] = []
    catalog_ok = False
    if catalog_path is not None:
        catalog = pd.read_csv(catalog_path)
        if "file" in catalog.columns:
            expected_figures = (
                catalog["file"].dropna().astype(str).str.strip().tolist()
            )
            catalog_ok = len(expected_figures) > 0

    actual_names = {p.name for p in figure_files}
    missing_figures = [
        name for name in expected_figures if name not in actual_names
    ]

    records = []
    for path in files:
        suffix = path.suffix.lower()
        if suffix in {".png", ".jpg", ".jpeg", ".svg"}:
            category = "figure"
        elif suffix in {".csv", ".xlsx"}:
            category = "table"
        else:
            category = "other"
        records.append({
            "relative_path": path.relative_to(STEP21).as_posix(),
            "file_name": path.name,
            "extension": suffix,
            "category": category,
            "size_bytes": path.stat().st_size,
        })

    inventory_df = pd.DataFrame(
        records,
        columns=[
            "relative_path", "file_name", "extension",
            "category", "size_bytes",
        ],
    )
    save_csv(inventory_df, "step23_step21_recursive_inventory.csv")

    add_check(
        checks, "Step 21 report tables inventoried", len(table_files) >= 1,
        f"Found {len(table_files)} table files.",
        severity="warning",
    )
    add_check(
        checks, "Step 21 figure catalog available", catalog_ok,
        f"Catalog={catalog_path}; declared figures={len(expected_figures)}",
        severity="warning",
    )
    add_check(
        checks, "Step 21 catalog figures exist",
        catalog_ok and len(missing_figures) == 0,
        (
            f"Declared={len(expected_figures)}; actual image files="
            f"{len(figure_files)}; missing={missing_figures}"
        ),
        severity="warning",
    )

    return {
        "files": files,
        "table_files": table_files,
        "figure_files": figure_files,
        "expected_figures": expected_figures,
        "missing_figures": missing_figures,
        "catalog_path": catalog_path,
    }


# =====================================================================
# 4. MAIN
# =====================================================================
def main() -> int:
    checks: list[dict] = []
    source_inventory: list[dict] = []

    print("=" * 78)
    print("STEP 23 - FINAL REPORT INTEGRATION & CONSISTENCY AUDIT")
    print("UIT WIFI STABILITY RESEARCH - TV3")
    print("=" * 78)

    # -----------------------------------------------------------------
    # 4.1 Required source inventory
    # -----------------------------------------------------------------
    source_paths = [
        EVENT_FILE, MARKOV_FILE, POISSON_FILE,
        STEP18 / "exponential_gof_by_location.csv",
        STEP18 / "exponential_gof_by_session.csv",
        STEP18 / "exponential_gof_overall.csv",
        STEP18 / "timestamp_interarrival_input_audit.csv",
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
        exists = path.exists()
        source_inventory.append({
            "source_file": relative_or_absolute(path),
            "exists": exists,
            "bytes": path.stat().st_size if exists and path.is_file() else 0,
        })

    source_df = pd.DataFrame(source_inventory)
    save_csv(source_df, "step23_source_inventory.csv")
    missing_sources = source_df.loc[
        ~source_df["exists"], "source_file"
    ].tolist()

    add_check(
        checks, "Required source files exist", len(missing_sources) == 0,
        f"Missing={missing_sources if missing_sources else 'none'}",
    )
    if missing_sources:
        raise FileNotFoundError(
            f"Missing required Step 23 source files: {missing_sources}"
        )

    # -----------------------------------------------------------------
    # 4.2 Load all authoritative files
    # -----------------------------------------------------------------
    events = read_csv(EVENT_FILE)
    markov_raw = read_csv(MARKOV_FILE)
    poisson = read_csv(POISSON_FILE, required=False)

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
    # 4.3 Validate raw Markov data
    # -----------------------------------------------------------------
    required_markov_cols = {
        "session_id", "location_id", "sequence",
        "status", "ssid", "timestamp",
    }
    missing_markov_cols = sorted(required_markov_cols - set(markov_raw.columns))

    add_check(
        checks, "Raw Markov file has expected row count and columns",
        len(markov_raw) == EXPECTED_MARKOV_SECONDS and not missing_markov_cols,
        (
            f"Rows={len(markov_raw)}; expected={EXPECTED_MARKOV_SECONDS}; "
            f"missing_columns={missing_markov_cols}"
        ),
    )

    ssid_values = sorted(
        markov_raw["ssid"].dropna().astype(str).str.strip().unique().tolist()
    ) if "ssid" in markov_raw.columns else []

    add_check(
        checks, "Raw Markov file contains only UIT Public",
        ssid_values == ["UIT Public"],
        f"SSID values={ssid_values}",
    )

    # -----------------------------------------------------------------
    # 4.4 Previous-step audit summaries
    # -----------------------------------------------------------------
    previous_checks = []
    for name, frame in [
        ("Step 20", s20_checks),
        ("Step 21", s21_checks),
        ("Step 22 v3", s22_checks),
    ]:
        passed_count = truth_count(frame["passed"])
        total_count = len(frame)
        failed_count = total_count - passed_count
        previous_checks.append({
            "step": name,
            "total_checks": total_count,
            "passed": passed_count,
            "failed": failed_count,
        })
        add_check(
            checks, f"{name} consistency checks all passed",
            failed_count == 0,
            (
                f"Total={total_count}; passed={passed_count}; "
                f"failed={failed_count}"
            ),
        )

    save_csv(
        pd.DataFrame(previous_checks),
        "step23_previous_step_check_summary.csv",
    )

    # Recursive Step 21 inventory (fixes the former iterdir bug).
    s21_audit = inventory_step21(checks)
    s21_file_count = len(s21_audit["files"])
    s21_table_count = len(s21_audit["table_files"])
    s21_figure_count = len(s21_audit["figure_files"])
    s21_expected_figure_count = len(s21_audit["expected_figures"])
    missing_figures = s21_audit["missing_figures"]

    # -----------------------------------------------------------------
    # 4.5 Event and interarrival definition audit
    # -----------------------------------------------------------------
    required_event_cols = {
        "session_id", "location_id", "start_seq",
        "end_seq", "inter_event_sec",
    }
    missing_event_cols = sorted(required_event_cols - set(events.columns))

    add_check(
        checks, "Event file has required interarrival columns",
        not missing_event_cols,
        f"Missing={missing_event_cols if missing_event_cols else 'none'}",
    )
    if missing_event_cols:
        raise ValueError(f"Missing event columns: {missing_event_cols}")

    for col in ["start_seq", "end_seq", "inter_event_sec"]:
        events[col] = pd.to_numeric(events[col], errors="coerce")

    events = events.sort_values(["session_id", "start_seq"]).copy()
    events["previous_start"] = events.groupby("session_id")["start_seq"].shift(1)
    events["previous_end"] = events.groupby("session_id")["end_seq"].shift(1)
    events["start_to_start_sec"] = (
        events["start_seq"] - events["previous_start"]
    )
    events["previous_end_to_next_start_sec"] = (
        events["start_seq"] - events["previous_end"]
    )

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
        {
            "measure": "disconnect_event_count",
            "definition": "Số sự kiện mất kết nối",
            "n": event_count,
            "mean_seconds": np.nan,
            "mismatches": np.nan,
        },
        {
            "measure": "start_to_start_interarrival",
            "definition": (
                "start_seq hiện tại - start_seq trước đó trong cùng session"
            ),
            "n": n_gaps,
            "mean_seconds": mean_start_gap,
            "mismatches": np.nan,
        },
        {
            "measure": "previous_end_to_next_start_idle_gap",
            "definition": (
                "start_seq hiện tại - end_seq trước đó trong cùng session"
            ),
            "n": stored_gap_nonnull,
            "mean_seconds": mean_idle_gap,
            "mismatches": idle_mismatches,
        },
    ])
    save_csv(interarrival_audit, "step23_interarrival_definition_audit.csv")

    add_check(
        checks, "Expected disconnect event count",
        event_count == EXPECTED_EVENTS,
        f"Observed={event_count}; expected={EXPECTED_EVENTS}",
    )
    add_check(
        checks, "Expected number of start-to-start interarrivals",
        n_gaps == EXPECTED_INTERARRIVALS,
        f"Observed={n_gaps}; expected={EXPECTED_INTERARRIVALS}",
    )
    add_check(
        checks, "Stored inter_event_sec matches end-to-start definition",
        stored_gap_nonnull == EXPECTED_INTERARRIVALS and idle_mismatches == 0,
        f"Non-null={stored_gap_nonnull}; mismatches={idle_mismatches}",
    )
    add_check(
        checks, "Sequence-based start-to-start mean matches independent event audit",
        abs(mean_start_gap - EXPECTED_START_GAP_MEAN) < 1e-8,
        f"Recomputed mean={mean_start_gap:.12f} seconds",
    )

    # -----------------------------------------------------------------
    # 4.6 Wilcoxon audit
    # -----------------------------------------------------------------
    wilcoxon_required = [
        "paired_locations", "morning_mean_rate", "afternoon_mean_rate",
        "mean_rate_difference_morning_minus_afternoon",
        "wilcoxon_statistic", "wilcoxon_p_value",
        "wilcoxon_zero_method", "wilcoxon_method",
        "wilcoxon_continuity_correction",
    ]
    missing_wilcoxon = [
        c for c in wilcoxon_required if c not in s19_time.columns
    ]

    add_check(
        checks, "Step 19 Wilcoxon output schema valid",
        not missing_wilcoxon,
        f"Missing={missing_wilcoxon if missing_wilcoxon else 'none'}",
    )
    if missing_wilcoxon:
        raise ValueError(
            f"Step 19 time comparison missing columns: {missing_wilcoxon}"
        )
    if len(s19_time) != 1:
        raise ValueError(
            f"Expected one Step 19 time-comparison row; got {len(s19_time)}"
        )

    time_row = s19_time.iloc[0]
    wilcoxon_p = float(time_row["wilcoxon_p_value"])
    wilcoxon_stat = float(time_row["wilcoxon_statistic"])
    wilcoxon_method = str(time_row["wilcoxon_method"])
    wilcoxon_zero = str(time_row["wilcoxon_zero_method"])
    continuity = str(time_row["wilcoxon_continuity_correction"])

    add_check(
        checks, "Wilcoxon p-value is finite and within [0, 1]",
        np.isfinite(wilcoxon_p) and 0.0 <= wilcoxon_p <= 1.0,
        f"p={wilcoxon_p:.15f}; alpha={WILCOXON_ALPHA}",
    )
    add_check(
        checks, "Wilcoxon configuration matches documented method",
        (
            wilcoxon_method == "approx"
            and wilcoxon_zero == "wilcox"
            and continuity.lower() in ["false", "0"]
        ),
        (
            f"method={wilcoxon_method}; zero_method={wilcoxon_zero}; "
            f"continuity_correction={continuity}"
        ),
    )

    # -----------------------------------------------------------------
    # 4.7 Poisson count heterogeneity and location test
    # -----------------------------------------------------------------
    poisson_stats = {}
    mean_count = variance_count = fano = np.nan

    if poisson is not None and "disconnect_events" in poisson.columns:
        counts = pd.to_numeric(
            poisson["disconnect_events"], errors="coerce"
        ).dropna()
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

    location_test_p = np.nan
    p_col = find_column(
        s19_location_test,
        ["p_value", "location_rate_p_value", "kruskal_p_value"],
    )
    if p_col and not s19_location_test.empty:
        location_test_p = numeric_value(s19_location_test.iloc[0][p_col])

    # -----------------------------------------------------------------
    # 4.8 Step 18 exponential goodness-of-fit summary
    # -----------------------------------------------------------------
    exp_overall = (
        s18_overall.iloc[0].to_dict() if not s18_overall.empty else {}
    )
    if not s18_overall.empty:
        save_csv(s18_overall, "step23_step18_exponential_overall_source.csv")

    exp_gof_p = np.nan
    exp_gof_ks = np.nan
    exp_gof_mean = mean_start_gap
    exp_gof_n = n_gaps
    exp_gof_cv = np.nan

    for key, value in exp_overall.items():
        key_lower = str(key).lower()
        candidate = numeric_value(value)

        if "bootstrap_p_value" in key_lower or "p_value" in key_lower:
            if np.isfinite(candidate):
                exp_gof_p = candidate
        if "ks_statistic" in key_lower:
            exp_gof_ks = candidate
        if "mean_interarrival" in key_lower or "mean_gap" in key_lower:
            if np.isfinite(candidate):
                exp_gof_mean = candidate
        if "interarrival_cv" in key_lower:
            exp_gof_cv = candidate
        if "interarrival_observations" in key_lower or key_lower == "n_interarrival":
            if np.isfinite(candidate):
                exp_gof_n = int(candidate)

    # Validate the timestamp-based Step 18 result directly.
    s18_audit = read_csv(
        STEP18 / "timestamp_interarrival_input_audit.csv"
    )

    audit_passed = (
        s18_audit["passed"].astype(str).str.strip().str.lower()
        if "passed" in s18_audit.columns
        else pd.Series(dtype=str)
    )

    s18_audit_ok = (
        len(s18_audit) == 5
        and len(audit_passed) == 5
        and audit_passed.isin(["true", "1", "yes"]).all()
    )

    add_check(
        checks,
        "Step 18 timestamp input audit passes",
        s18_audit_ok,
        f"Passed={int(audit_passed.isin(['true', '1', 'yes']).sum())}/"
        f"{len(s18_audit)}",
    )

    s18_row = exp_overall if exp_overall else {}

    timestamp_pairs = numeric_value(
        s18_row.get("total_expected_adjacent_event_pairs")
    )
    timestamp_excluded = numeric_value(
        s18_row.get("excluded_interarrival_intervals")
    )
    timestamp_replicates = numeric_value(
        s18_row.get("bootstrap_replicates")
    )
    timestamp_basis = str(
        s18_row.get("interarrival_time_basis", "")
    ).lower()

    timestamp_gof_ok = (
        len(s18_overall) == 1
        and np.isfinite(exp_gof_n)
        and int(exp_gof_n) == EXPECTED_TIMESTAMP_INTERARRIVALS
        and timestamp_pairs == EXPECTED_TIMESTAMP_EVENT_PAIRS
        and timestamp_excluded == EXPECTED_TIMESTAMP_EXCLUDED
        and np.isclose(
            exp_gof_mean, EXPECTED_TIMESTAMP_MEAN, atol=1e-8, rtol=0
        )
        and np.isclose(
            exp_gof_cv, EXPECTED_TIMESTAMP_CV, atol=1e-8, rtol=0
        )
        and np.isclose(
            exp_gof_ks, EXPECTED_TIMESTAMP_KS, atol=1e-8, rtol=0
        )
        and np.isclose(
            exp_gof_p, EXPECTED_TIMESTAMP_BOOTSTRAP_P,
            atol=1e-12, rtol=0
        )
        and timestamp_replicates == EXPECTED_TIMESTAMP_BOOTSTRAP_REPLICATES
        and "timestamp elapsed seconds" in timestamp_basis
    )

    add_check(
        checks,
        "Step 18 timestamp Exponential GoF matches audited results",
        timestamp_gof_ok,
        (
            f"N={exp_gof_n}; pairs={timestamp_pairs}; "
            f"excluded={timestamp_excluded}; mean={exp_gof_mean}; "
            f"CV={exp_gof_cv}; KS={exp_gof_ks}; "
            f"bootstrap_p={exp_gof_p}; replicates={timestamp_replicates}"
        ),
    )

    # -----------------------------------------------------------------
    # 4.9 Step 22 v3 schema and probability results
    # -----------------------------------------------------------------
    required_s22 = [
        "location_id", "start_scenario", "duration_seconds",
        "n_simulations", "simulated_no_disconnect_sessions",
        "exact_markov_log10_probability_no_disconnect",
        "dirichlet_posterior_ci95_lower_log10",
        "dirichlet_posterior_ci95_upper_log10",
        "rank_by_exact_probability",
    ]
    missing_s22 = [c for c in required_s22 if c not in s22_summary.columns]

    add_check(
        checks, "Step 22 v3 summary schema valid",
        not missing_s22,
        f"Missing={missing_s22 if missing_s22 else 'none'}",
    )
    if missing_s22:
        raise ValueError(f"Step 22 v3 summary missing columns: {missing_s22}")

    start_good = s22_summary[
        s22_summary["start_scenario"].eq("start_good")
    ].copy()

    numeric_s22_cols = [
        "exact_markov_log10_probability_no_disconnect",
        "rank_by_exact_probability", "duration_seconds",
        "n_simulations", "simulated_no_disconnect_sessions",
    ]
    for col in numeric_s22_cols:
        start_good[col] = pd.to_numeric(start_good[col], errors="coerce")

    add_check(
        checks, "Step 22 has 15 start-Good location estimates",
        (
            len(start_good) == EXPECTED_LOCATIONS
            and start_good["location_id"].nunique() == EXPECTED_LOCATIONS
        ),
        (
            f"Rows={len(start_good)}; "
            f"locations={start_good['location_id'].nunique()}"
        ),
    )
    add_check(
        checks, "Step 22 duration is 1,800 seconds",
        bool((start_good["duration_seconds"] == EXPECTED_DURATION_SECONDS).all()),
        f"Durations={sorted(start_good['duration_seconds'].dropna().unique().tolist())}",
    )
    add_check(
        checks, "Step 22 uses 100,000 simulations per location",
        bool((start_good["n_simulations"] == EXPECTED_MONTE_CARLO_PER_CASE).all()),
        f"Simulation counts={sorted(start_good['n_simulations'].dropna().unique().tolist())}",
    )
    add_check(
        checks, "Step 22 log10 probabilities are finite",
        bool(np.isfinite(
            start_good["exact_markov_log10_probability_no_disconnect"]
        ).all()),
        (
            "Non-finite values="
            f"{int((~np.isfinite(start_good['exact_markov_log10_probability_no_disconnect'])).sum())}"
        ),
    )

    if "uses_prior_only_row" in start_good.columns:
        start_good["uses_prior_only_row"] = (
            start_good["uses_prior_only_row"]
            .astype(str).str.lower().isin(["true", "1", "yes"])
        )
    elif "rows_with_zero_local_outgoing_transitions" in start_good.columns:
        start_good["uses_prior_only_row"] = pd.to_numeric(
            start_good["rows_with_zero_local_outgoing_transitions"],
            errors="coerce",
        ).fillna(0).gt(0)
    else:
        start_good["uses_prior_only_row"] = False

    if "row_source" in s22_sources.columns:
        prior_only = s22_sources[
            s22_sources["row_source"].astype(str).str.contains(
                "prior_only", case=False, na=False
            )
        ]
        if {"location_id", "from_state"}.issubset(prior_only.columns):
            prior_only_map = (
                prior_only.groupby("location_id")["from_state"]
                .apply(lambda x: "; ".join(sorted(set(x.astype(str)))))
                .to_dict()
            )
        else:
            prior_only_map = {}
    else:
        prior_only_map = {}

    start_good["prior_only_states"] = (
        start_good["location_id"].map(prior_only_map).fillna("")
    )

    keep_s22_cols = [
        "location_id", "rank_by_exact_probability",
        "exact_markov_log10_probability_no_disconnect",
        "dirichlet_posterior_median_log10",
        "dirichlet_posterior_ci95_lower_log10",
        "dirichlet_posterior_ci95_upper_log10",
        "simulated_no_disconnect_sessions", "n_simulations",
        "uses_prior_only_row", "prior_only_states",
    ]
    keep_s22_cols = [c for c in keep_s22_cols if c in start_good.columns]
    ranking = start_good[keep_s22_cols].sort_values(
        "rank_by_exact_probability"
    ).copy()
    save_csv(ranking, "step23_probability_30min_start_good_by_location.csv")

    if ranking.empty:
        raise ValueError("Step 22 start_good ranking is empty.")

    # -----------------------------------------------------------------
    # 4.10 Tau sensitivity
    # -----------------------------------------------------------------
    s22_tau = s22_tau.copy()
    s22_tau["tau"] = pd.to_numeric(s22_tau["tau"], errors="coerce")
    s22_tau["log10_exact_probability_no_disconnect"] = pd.to_numeric(
        s22_tau["log10_exact_probability_no_disconnect"], errors="coerce"
    )

    tau_top_orders = {}
    for tau, group in s22_tau[
        s22_tau["start_scenario"].eq("start_good")
    ].groupby("tau"):
        ordered = group.sort_values(
            "log10_exact_probability_no_disconnect",
            ascending=False,
        )
        tau_top_orders[float(tau)] = (
            ordered["location_id"].astype(str).head(4).tolist()
        )

    top4_consistent = (
        bool(tau_top_orders)
        and len({tuple(values) for values in tau_top_orders.values()}) == 1
    )

    add_check(
        checks, "Top-four order stable across tau sensitivity",
        top4_consistent,
        f"Top-four by tau={tau_top_orders}",
    )
    save_csv(s22_tau, "step23_tau_sensitivity_source.csv")

    # -----------------------------------------------------------------
    # 4.11 Monte Carlo zero-success interpretation
    # -----------------------------------------------------------------
    zero_mc = int(
        (start_good["simulated_no_disconnect_sessions"] == 0).sum()
    )
    n_cases = len(start_good)

    # Exact one-sided 95% Clopper-Pearson upper bound for 0 successes:
    # p_upper = 1 - alpha^(1/N), alpha = 0.05.
    approx_upper_zero = (
        1.0 - (0.05 ** (1.0 / EXPECTED_MONTE_CARLO_PER_CASE))
    )

    mc_note = (
        f"{zero_mc}/{n_cases} khu vực có 0 phiên sống sót trong "
        f"{EXPECTED_MONTE_CARLO_PER_CASE:,} lần mô phỏng. "
        f"Với 0 thành công/{EXPECTED_MONTE_CARLO_PER_CASE:,} lần mô phỏng, "
        f"cận trên chính xác một phía 95% theo Clopper-Pearson là "
        f"{approx_upper_zero:.8g}. Không được diễn giải tỷ lệ Monte Carlo "
        "bằng 0 thành xác suất toán học bằng 0. Dùng log10 xác suất Markov "
        "để biểu diễn các giá trị cực nhỏ."
    )

    save_csv(
        pd.DataFrame([{
            "zero_success_locations": zero_mc,
            "total_locations": n_cases,
            "simulations_per_location": EXPECTED_MONTE_CARLO_PER_CASE,
            "monte_carlo_resolution": 1 / EXPECTED_MONTE_CARLO_PER_CASE,
            "exact_upper_95_clopper_pearson": approx_upper_zero,
            "interpretation": mc_note,
        }]),
        "step23_monte_carlo_resolution_note.csv",
    )

    add_check(
        checks, "Monte Carlo zero-success interpretation documented",
        zero_mc == n_cases,
        (
            f"Zero-success cases={zero_mc}/{n_cases}; "
            f"resolution=1/N={1/EXPECTED_MONTE_CARLO_PER_CASE:.8g}; "
            f"exact upper one-sided 95%={approx_upper_zero:.8g}"
        ),
        severity="interpretation",
    )

    # -----------------------------------------------------------------
    # 4.12 Report-ready key findings table
    # -----------------------------------------------------------------
    top_location = str(ranking.iloc[0]["location_id"])
    key_records = [
        {
            "topic": "Dataset", "measure": "Số phiên đo",
            "value": n_sessions,
            "interpretation": "Mỗi phiên có độ dài kế hoạch 5 phút.",
        },
        {
            "topic": "Dataset", "measure": "Số khu vực",
            "value": n_locations,
            "interpretation": "Phạm vi nghiên cứu UIT Public.",
        },
        {
            "topic": "Events", "measure": "Tổng số sự kiện mất kết nối",
            "value": event_count,
            "interpretation": "Số episode được ghi nhận trong 30 phiên.",
        },
        {
            "topic": "Interarrival", "measure": "Số khoảng start-to-start",
            "value": n_gaps,
            "interpretation": (
                "Khoảng cách giữa hai thời điểm bắt đầu sự kiện liên tiếp "
                "trong cùng phiên."
            ),
        },
        {
            "topic": "Interarrival",
            "measure": "Trung bình start-to-start (giây)",
            "value": mean_start_gap,
            "interpretation": "Định nghĩa được Step 18 sử dụng.",
        },
        {
            "topic": "Idle gap",
            "measure": "Trung bình end-to-start (giây)",
            "value": mean_idle_gap,
            "interpretation": (
                "Thời gian từ khi episode trước kết thúc đến episode kế tiếp "
                "bắt đầu; không thay thế interarrival."
            ),
        },
        {
            "topic": "Wilcoxon", "measure": "p-value Sáng so với Chiều",
            "value": wilcoxon_p,
            "interpretation": (
                "Không bác bỏ H0 ở mức 5%; chưa đủ bằng chứng về khác biệt "
                "có ý nghĩa thống kê."
                if wilcoxon_p > 0.05
                else "Bác bỏ H0 ở mức 5%."
            ),
        },
        {
            "topic": "Wilcoxon", "measure": "Thống kê Wilcoxon",
            "value": wilcoxon_stat,
            "interpretation": (
                f"method={wilcoxon_method}; zero_method={wilcoxon_zero}; "
                f"continuity correction={continuity}."
            ),
        },
        {
            "topic": "Exponential GOF",
            "measure": "Bootstrap p-value pooled",
            "value": exp_gof_p,
            "interpretation": "Trích xuất từ bảng Step 18 tổng thể.",
        },
        {
            "topic": "Exponential GOF",
            "measure": "KS statistic pooled",
            "value": exp_gof_ks,
            "interpretation": "Trích xuất từ bảng Step 18 tổng thể.",
        },
        {
            "topic": "Markov Monte Carlo",
            "measure": "Thời lượng mô phỏng (giây)",
            "value": EXPECTED_DURATION_SECONDS,
            "interpretation": "1.800 giây = 30 phút.",
        },
        {
            "topic": "Markov Monte Carlo",
            "measure": "Số mô phỏng mỗi khu vực/kịch bản",
            "value": EXPECTED_MONTE_CARLO_PER_CASE,
            "interpretation": (
                "0 lần sống sót không đồng nghĩa xác suất thực bằng 0."
            ),
        },
        {
            "topic": "Markov Monte Carlo",
            "measure": "Số khu vực có 0 phiên sống sót",
            "value": f"{zero_mc}/{n_cases}",
            "interpretation": (
                "Dùng xác suất Markov trên thang log10 để biểu diễn "
                "các xác suất cực nhỏ."
            ),
        },
        {
            "topic": "Markov Monte Carlo",
            "measure": "Khu vực đứng đầu theo ước lượng điểm",
            "value": top_location,
            "interpretation": (
                "Đứng đầu theo ước lượng điểm; khoảng hậu nghiệm có thể "
                "chồng lấn nên không khẳng định vượt trội có ý nghĩa."
            ),
        },
        {
            "topic": "Robustness",
            "measure": "Thứ tự top 4 ổn định theo tau",
            "value": top4_consistent,
            "interpretation": str(tau_top_orders),
        },
        {
            "topic": "Audit", "measure": "Step 20 checks",
            "value": (
                f"{previous_checks[0]['passed']}/"
                f"{previous_checks[0]['total_checks']}"
            ),
            "interpretation": "Kết quả audit Step 20.",
        },
        {
            "topic": "Audit", "measure": "Step 21 checks",
            "value": (
                f"{previous_checks[1]['passed']}/"
                f"{previous_checks[1]['total_checks']}"
            ),
            "interpretation": (
                f"Recursive inventory: {s21_table_count} tables, "
                f"{s21_figure_count} figures; catalog missing "
                f"{len(missing_figures)} figures."
            ),
        },
        {
            "topic": "Audit", "measure": "Step 22 v3 checks",
            "value": (
                f"{previous_checks[2]['passed']}/"
                f"{previous_checks[2]['total_checks']}"
            ),
            "interpretation": "Kết quả audit Step 22 v3.",
        },
    ]

    if poisson_stats:
        key_records.extend([
            {
                "topic": "Poisson counts",
                "measure": "Trung bình số event/phiên 5 phút",
                "value": poisson_stats["mean_disconnects_per_5min"],
                "interpretation": "Tính từ wifi_poisson_5min.csv.",
            },
            {
                "topic": "Poisson counts",
                "measure": "Phương sai số event/phiên 5 phút",
                "value": poisson_stats["sample_variance_disconnects"],
                "interpretation": "Phương sai mẫu, ddof=1.",
            },
            {
                "topic": "Poisson counts",
                "measure": "Fano factor giữa phiên",
                "value": poisson_stats["fano_factor"],
                "interpretation": (
                    "Variance/mean; lớn hơn 1 cho thấy overdispersion "
                    "ở mức đếm theo phiên."
                ),
            },
        ])

    if np.isfinite(location_test_p):
        key_records.append({
            "topic": "Location test",
            "measure": "p-value khác biệt tỷ lệ theo khu vực",
            "value": location_test_p,
            "interpretation": (
                "Diễn giải theo kiểm định Step 19; số phiên mỗi khu vực "
                "còn hạn chế."
            ),
        })

    save_csv(pd.DataFrame(key_records), "step23_key_findings.csv")

    # -----------------------------------------------------------------
    # 4.13 Report figures
    # -----------------------------------------------------------------
    # Figure 1: disconnect rate by location.
    if "mean_rate_per_min" in s19_loc.columns:
        plot_loc = s19_loc.copy()
        plot_loc["mean_rate_per_min"] = pd.to_numeric(
            plot_loc["mean_rate_per_min"], errors="coerce"
        )
        plot_loc = plot_loc.dropna(subset=["mean_rate_per_min"]).sort_values(
            "mean_rate_per_min", ascending=True
        )

        if not plot_loc.empty:
            plt.figure(figsize=(10, 6))
            plt.barh(
                plot_loc["location_id"].astype(str),
                plot_loc["mean_rate_per_min"],
            )
            plt.xlabel("Mean disconnect events per minute")
            plt.ylabel("Location")
            plt.title("Disconnect rate by location - UIT Public")
            plt.tight_layout()
            plt.savefig(
                OUT / "step23_disconnect_rate_by_location.png",
                dpi=180,
            )
            plt.close()
    else:
        add_check(
            checks, "Step 23 location-rate figure generated", False,
            "Step 19 location table lacks mean_rate_per_min.",
            severity="warning",
        )

    # Figure 2: start-to-start interarrival histogram.
    if len(pairs) and pairs["start_to_start_sec"].notna().any():
        plt.figure(figsize=(9, 5))
        plt.hist(
            pairs["start_to_start_sec"].dropna(),
            bins=35,
            density=True,
        )
        plt.xlabel("Start-to-start interarrival (seconds)")
        plt.ylabel("Density")
        plt.title("Observed interarrival times - start-to-start definition")
        plt.tight_layout()
        plt.savefig(OUT / "step23_interarrival_histogram.png", dpi=180)
        plt.close()

    # Figure 3: Markov 30-minute log10 probabilities and posterior intervals.
    rank_plot = ranking.sort_values(
        "exact_markov_log10_probability_no_disconnect",
        ascending=True,
    ).copy()
    y = np.arange(len(rank_plot))
    x = pd.to_numeric(
        rank_plot["exact_markov_log10_probability_no_disconnect"],
        errors="coerce",
    ).to_numpy()

    lo_col = "dirichlet_posterior_ci95_lower_log10"
    hi_col = "dirichlet_posterior_ci95_upper_log10"
    med_col = "dirichlet_posterior_median_log10"

    if lo_col in rank_plot.columns and hi_col in rank_plot.columns:
        med = (
            pd.to_numeric(rank_plot[med_col], errors="coerce").to_numpy()
            if med_col in rank_plot.columns else x
        )
        lo = pd.to_numeric(rank_plot[lo_col], errors="coerce").to_numpy()
        hi = pd.to_numeric(rank_plot[hi_col], errors="coerce").to_numpy()
        left = np.maximum(0.0, med - lo)
        right = np.maximum(0.0, hi - med)

        plt.figure(figsize=(10, 7))
        plt.errorbar(
            med, y, xerr=np.vstack([left, right]),
            fmt="o", capsize=3,
        )
        plt.scatter(
            x, y, marker="x",
            label="Posterior-mean transition matrix",
        )
        plt.yticks(y, rank_plot["location_id"].astype(str))
        plt.xlabel("log10 P(no Disconnected during 30 minutes)")
        plt.ylabel("Location")
        plt.title(
            "30-minute continuity probability by location\n"
            "Dirichlet posterior 95% credible intervals"
        )
        plt.legend()
        plt.tight_layout()
        plt.savefig(OUT / "step23_30min_probability_log10.png", dpi=180)
        plt.close()

    # Figure 4: tau sensitivity for top six locations at tau=20 ranking.
    top_locations = ranking.head(6)["location_id"].astype(str).tolist()
    tau_plot = s22_tau[
        s22_tau["start_scenario"].eq("start_good")
        & s22_tau["location_id"].astype(str).isin(top_locations)
    ].copy()

    if not tau_plot.empty:
        plt.figure(figsize=(9, 5))
        for loc in top_locations:
            sub = tau_plot[
                tau_plot["location_id"].astype(str).eq(loc)
            ].sort_values("tau")
            if not sub.empty:
                plt.plot(
                    sub["tau"],
                    sub["log10_exact_probability_no_disconnect"],
                    marker="o",
                    label=loc,
                )
        plt.xlabel("Prior concentration tau")
        plt.ylabel("log10 probability")
        plt.title(
            "Sensitivity of 30-minute continuity estimates to tau\n"
            "Top six locations"
        )
        plt.legend(title="Location")
        plt.tight_layout()
        plt.savefig(OUT / "step23_tau_sensitivity_top6.png", dpi=180)
        plt.close()

    # Record the generated figure inventory.
    generated_figures = sorted(OUT.glob("*.png"))
    save_csv(
        pd.DataFrame([
            {
                "file": p.name,
                "size_bytes": p.stat().st_size,
                "exists": p.exists(),
            }
            for p in generated_figures
        ]),
        "step23_figure_inventory.csv",
    )
    add_check(
        checks, "Step 23 report figures generated",
        len(generated_figures) >= 3,
        f"Generated {len(generated_figures)} PNG files: {[p.name for p in generated_figures]}",
        severity="warning",
    )

    # -----------------------------------------------------------------
    # 4.14 Vietnamese report
    # -----------------------------------------------------------------
    morning = float(time_row["morning_mean_rate"])
    afternoon = float(time_row["afternoon_mean_rate"])
    diff = float(
        time_row["mean_rate_difference_morning_minus_afternoon"]
    )

    top3 = ranking.head(3)[
        ["location_id", "exact_markov_log10_probability_no_disconnect"]
    ]
    top3_text = ", ".join(
        (
            f"{row.location_id} "
            f"(log10 P={float(row.exact_markov_log10_probability_no_disconnect):.3f})"
        )
        for row in top3.itertuples(index=False)
    )

    prior_only_locations = sorted(set(prior_only_map.keys()))
    prior_only_text = (
        ", ".join(prior_only_locations) if prior_only_locations else "không có"
    )

    missing_figures_text = (
        ", ".join(missing_figures) if missing_figures else "không có"
    )

    report_lines = [
        "# TỔNG HỢP KẾT QUẢ PHÂN TÍCH TV3 – STEP 23",
        "",
        "## 1. Dữ liệu nghiên cứu",
        (
            f"Bộ dữ liệu gồm {n_sessions} phiên đo tại {n_locations} khu vực, "
            f"với {event_count} episode mất kết nối. Phạm vi SSID là UIT Public. "
            "Các phân tích Markov sử dụng 9.000 quan sát một giây; một khoảng "
            "thời gian bất thường 44,627 giây được loại khỏi ước lượng chuyển "
            "trạng thái, còn dữ liệu quan sát gốc được giữ nguyên."
        ),
        "",
        "## 2. Định nghĩa interarrival",
        (
            f"Interarrival trong Step 18 được xác định theo start-to-start: "
            f"hiệu giữa start_seq của hai sự kiện liên tiếp trong cùng phiên. "
            f"Audit tính lại được {n_gaps} khoảng, trung bình "
            f"{mean_start_gap:.6f} giây. Cột inter_event_sec đo end-to-start, "
            f"trung bình {mean_idle_gap:.6f} giây; cả {stored_gap_nonnull} "
            f"giá trị đều khớp công thức này (số sai khác: {idle_mismatches}). "
            "Hai đại lượng không thay thế cho nhau."
        ),
        "",
        "## 3. So sánh buổi sáng và buổi chiều",
        (
            f"Trung bình tỷ lệ sự kiện mất kết nối là {morning:.6f} event/phút "
            f"vào buổi sáng và {afternoon:.6f} event/phút vào buổi chiều; "
            f"chênh lệch sáng-trừ-chiều là {diff:.6f}. Kiểm định Wilcoxon "
            f"signed-rank hai phía cho W={wilcoxon_stat:.3f}, "
            f"p={wilcoxon_p:.6f} (zero_method={wilcoxon_zero}, "
            f"method={wilcoxon_method}, continuity correction={continuity}). "
            f"Vì p {'>' if wilcoxon_p > WILCOXON_ALPHA else '<='} 0,05, "
            f"{'chưa có đủ bằng chứng thống kê về sự khác biệt có ý nghĩa giữa hai thời điểm' if wilcoxon_p > WILCOXON_ALPHA else 'có bằng chứng thống kê về sự khác biệt giữa hai thời điểm'} "
            "ở mức ý nghĩa 5%."
        ),
        "",
        "## 4. Kiểm định interarrival theo phân phối mũ",
        (
            f"Step 18 dùng {n_gaps} khoảng interarrival start-to-start, với "
            f"trung bình tính lại {mean_start_gap:.6f} giây. "
            + (
                f"Bootstrap p-value pooled được ghi nhận là {exp_gof_p:.6g}; "
                if np.isfinite(exp_gof_p)
                else (
                    "Không trích xuất được bootstrap p-value pooled từ file "
                    "tổng hợp Step 18; cần đối chiếu exponential_gof_overall.csv. "
                )
            )
            + (
                f"KS statistic={exp_gof_ks:.6f}. "
                if np.isfinite(exp_gof_ks) else ""
            )
            + "Kết quả kiểm định cần được diễn giải theo đúng giả định mô hình "
            "và không đồng nghĩa mọi phiên/khu vực đều có cùng cường độ sự kiện."
        ),
        "",
        "## 5. Mô phỏng Markov 30 phút",
        (
            f"Step 22 v3 ngoại suy xác suất không rơi vào trạng thái "
            f"Disconnected trong 1.800 giây từ ma trận Markov theo khu vực. "
            f"Các khu vực đứng đầu theo ước lượng điểm ở kịch bản bắt đầu từ "
            f"Good là: {top3_text}. Đây là xác suất theo mô hình, không phải "
            "xác suất đo trực tiếp trong phiên thực nghiệm 30 phút."
        ),
        mc_note,
        (
            f"Mức độ pooling tau được khảo sát tại 5, 20 và 50. Thứ tự top 4 "
            f"có ổn định giữa các mức tau hay không: "
            f"{'Có' if top4_consistent else 'Không'}. Các hàng prior-only nằm "
            f"tại: {prior_only_text}. Những khu vực này cần được đánh dấu khi "
            "diễn giải do thiếu chuyển tiếp địa phương ở ít nhất một trạng thái."
        ),
        (
            "Khoảng 95% được tạo từ phân phối hậu nghiệm Dirichlet của các hàng "
            "chuyển trạng thái; đây là khoảng tin cậy Bayes hậu nghiệm "
            "(credible interval), không gọi là khoảng tin cậy tần suất."
        ),
        "",
        "## 6. Kiểm tra chất lượng và giới hạn",
        (
            f"Step 20: {previous_checks[0]['passed']}/"
            f"{previous_checks[0]['total_checks']} checks đạt; "
            f"Step 21: {previous_checks[1]['passed']}/"
            f"{previous_checks[1]['total_checks']} checks đạt; "
            f"Step 22 v3: {previous_checks[2]['passed']}/"
            f"{previous_checks[2]['total_checks']} checks đạt."
        ),
        (
            f"Kiểm kê đệ quy Step 21 tìm thấy {s21_file_count} file tổng cộng, "
            f"gồm {s21_table_count} file bảng và {s21_figure_count} file hình. "
            f"Figure catalog khai báo {s21_expected_figure_count} hình; "
            f"số hình chưa tìm thấy là {len(missing_figures)}. "
            f"Các hình thiếu: {missing_figures_text}. "
            "Step 23 tạo các hình tổng hợp riêng trong thư mục đầu ra của mình; "
            "không ghi đè sản phẩm Step 21."
        ),
        (
            "Mỗi khu vực chỉ có hai phiên đo 5 phút. Kết quả 30 phút là ngoại "
            "suy theo giả định Markov đồng nhất theo thời gian và không thay "
            "thế phép đo trực tiếp 30 phút. Tiêu chí không có bất kỳ tick "
            "Disconnected nào nghiêm ngặt hơn tiêu chí một cuộc gọi trực tuyến "
            "thực tế không bị ngắt."
        ),
        "",
        "## 7. Tệp đầu ra Step 23",
        (
            "Các bảng CSV và hình PNG trong thư mục "
            "tv3_step23_final_report_integration là sản phẩm tổng hợp. "
            "Không có dữ liệu gốc hoặc kết quả Step 18–22 nào bị ghi đè."
        ),
    ]

    (OUT / "step23_final_report_sections_vi.md").write_text(
        "\n\n".join(report_lines),
        encoding="utf-8",
    )

    # -----------------------------------------------------------------
    # 4.15 Final checks and summary
    # -----------------------------------------------------------------
    checks_df = pd.DataFrame(checks)
    save_csv(checks_df, "step23_consistency_checks.csv")

    total = len(checks_df)
    passed = int(checks_df["passed"].sum())

    # "warning" checks do not block completion.
    blocking_checks = checks_df[checks_df["severity"] != "warning"]
    failed = int((~blocking_checks["passed"]).sum())
    warnings = checks_df[
        (checks_df["severity"] == "warning")
        & (~checks_df["passed"])
    ]

    summary_lines = [
        "STEP 23 - FINAL REPORT INTEGRATION COMPLETED",
        "UIT WIFI STABILITY RESEARCH - TV3",
        "",
        f"Checks: {passed}/{total} passed; {failed} blocking failures",
        f"Warnings: {len(warnings)}",
        (
            f"Sessions: {n_sessions}; locations: {n_locations}; "
            f"disconnect episodes: {event_count}"
        ),
        (
            f"Start-to-start interarrivals: {n_gaps}; "
            f"mean={mean_start_gap:.6f} sec"
        ),
        (
            f"End-to-start idle gaps: {stored_gap_nonnull}; "
            f"mean={mean_idle_gap:.6f} sec; mismatches={idle_mismatches}"
        ),
        f"Wilcoxon p-value: {wilcoxon_p:.15f}",
        f"Step 22 v3 top point estimate (start_good): {top_location}",
        f"Top-four stable across tau: {top4_consistent}",
        f"Zero Monte Carlo successes: {zero_mc}/{n_cases}",
        (
            f"Step 21 recursive inventory: tables={s21_table_count}; "
            f"figures={s21_figure_count}; catalog={s21_expected_figure_count}; "
            f"missing_figures={len(missing_figures)}"
        ),
        "",
        "Warnings:",
    ]

    if warnings.empty:
        summary_lines.append("None")
    else:
        for row in warnings.itertuples(index=False):
            summary_lines.append(f"- {row.check}: {row.detail}")

    summary_lines.extend(["", f"Output directory: {OUT}"])
    (OUT / "step23_summary.txt").write_text(
        "\n".join(summary_lines),
        encoding="utf-8",
    )

    print("\n" + "=" * 78)
    print("STEP 23 COMPLETED")
    print("=" * 78)
    print(f"Checks: {passed}/{total} passed; {failed} blocking failures")
    print(f"Warnings: {len(warnings)}")
    print(f"Wilcoxon p-value: {wilcoxon_p:.15f}")
    print(f"Start-to-start mean interarrival: {mean_start_gap:.6f} sec")
    print(f"End-to-start mean idle gap: {mean_idle_gap:.6f} sec")
    print(f"Step 22 v3 top point estimate: {top_location}")
    print(f"Top-four stable across tau: {top4_consistent}")
    print(
        f"Step 21 inventory: {s21_table_count} tables; "
        f"{s21_figure_count} figures; {len(missing_figures)} missing catalog figures"
    )
    print(f"Output directory: {OUT}")

    if failed:
        print("\nBlocking failed checks:")
        print(
            checks_df.loc[
                (checks_df["severity"] != "warning")
                & (~checks_df["passed"]),
                ["check", "detail"],
            ].to_string(index=False)
        )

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
