
from pathlib import Path
from datetime import datetime

import numpy as np
import pandas as pd


# ============================================================
# STEP 20 - FINAL MODEL ASSESSMENT & STATISTICAL ROBUSTNESS
# UIT WIFI STABILITY RESEARCH - TV3
#
# VERSION 3.2 - TIMESTAMP-CORRECTED STEP 18/19 INPUTS
# ============================================================


# ============================================================
# 0. CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "results" / "tv3_figures"
PROCESSED = ROOT / "data" / "processed"

OUT = RESULTS / "tv3_step20_final_model_selection_timestamp_v2"
OUT.mkdir(parents=True, exist_ok=True)

EXPECTED_SESSIONS = 30
EXPECTED_LOCATIONS = 15
EXPECTED_EVENTS = 1322
EXPECTED_OBSERVATIONS = 9000
EXPECTED_OBSERVATIONS_PER_SESSION = 300

EXPECTED_ABNORMAL_GAPS = 1
EXPECTED_VALID_TRANSITIONS = 8969

EXPECTED_ADJACENT_EVENT_PAIRS = 1292
EXPECTED_VALID_TIMESTAMP_INTERARRIVALS = 1291
EXPECTED_EXCLUDED_INTERARRIVALS = 1
EXPECTED_OBSERVED_EXPOSURE_SECONDS = 8946.879
EXPECTED_EXCLUDED_OBSERVATION_GAP_SECONDS = 44.627

MAX_ACCEPTED_GAP_SECONDS = 1.5

RANDOM_SEED = 42
ALPHA = 0.05


# ============================================================
# 1. SOURCE FILES
# ============================================================

SOURCES = {

    # Steps 1-12
    "poisson_model_comparison":
        RESULTS / "tv3" /
        "negative_binomial_model_comparison.csv",

    "nb_step5_fit":
        RESULTS / "tv3" /
        "nb_step5_fit_summary.csv",

    "step12_gof":
        RESULTS / "tv3" /
        "step12_parametric_bootstrap_gof_summary.csv",

    "step10_probability":
        RESULTS / "tv3" /
        "step10_probability_model_comparison.csv",

    "step9_probability_bootstrap":
        RESULTS / "tv3" /
        "step9_probability_bootstrap_summary.csv",

    "step12_gof_statistics":
        RESULTS / "tv3" /
        "nb_gof_statistics.csv",

    # Step 10 Markov
    "step10_markov_matrix":
        RESULTS / "tv3" /
        "step10_markov_transition_matrix.csv",

    "step10_markov_counts":
        RESULTS / "tv3" /
        "step10_markov_transition_counts.csv",

    "step10_initial_distribution":
        RESULTS / "tv3" /
        "step10_markov_initial_distribution.csv",

    "step10_excluded_transitions":
        RESULTS / "tv3" /
        "step10_excluded_abnormal_transitions.csv",

    "step10_session_audit":
        RESULTS / "tv3" /
        "step10_session_time_audit.csv",

    # Step 13
    "step13_summary":
        RESULTS / "tv3_step13_heterogeneity" /
        "overall_summary.csv",

    "step13_location":
        RESULTS / "tv3_step13_heterogeneity" /
        "by_location.csv",

    # Step 14
    "step14_comparison":
        RESULTS / "tv3_step14_nb_regression" /
        "nb_regression_model_comparison.csv",

    "step14_lrt":
        RESULTS / "tv3_step14_nb_regression" /
        "nb_regression_likelihood_ratio_tests.csv",

    # Step 15
    "step15_gof":
        RESULTS / "tv3_step15_nb_regression_gof" /
        "nb_regression_gof_summary.csv",

    # Step 16
    "step16_cv":
        RESULTS / "tv3_step16_lolo_cv" /
        "step16_cv_model_summary.csv",

    "step16_common_cv":
        RESULTS / "tv3_step16_lolo_cv" /
        "step16_cv_common_fold_comparison.csv",

    # Step 17
    "step17_summary":
        RESULTS / "tv3_step17_clustering" /
        "clustering_overall_summary.csv",

    "step17_interarrival":
        RESULTS / "tv3_step17_clustering" /
        "interarrival_summary.csv",

    "step17_session":
        RESULTS / "tv3_step17_clustering" /
        "clustering_by_session.csv",

    # Step 18 - timestamp-based exponential GOF (authoritative)
    "step18_overall":
        RESULTS / "tv3_step18_exponential_gof_timestamp" /
        "exponential_gof_overall.csv",

    "step18_session":
        RESULTS / "tv3_step18_exponential_gof_timestamp" /
        "exponential_gof_by_session.csv",

    "step18_location":
        RESULTS / "tv3_step18_exponential_gof_timestamp" /
        "exponential_gof_by_location.csv",

    "step18_input_audit":
        RESULTS / "tv3_step18_exponential_gof_timestamp" /
        "timestamp_interarrival_input_audit.csv",

    "step18_timestamp_candidates":
        RESULTS / "tv3_step17_clustering" /
        "interarrival_timestamp_candidate.csv",

    # Step 19 - timestamp-based exposure and interarrival (authoritative)
    "step19_overall":
        RESULTS / "tv3_step19_stratified_poisson_timestamp_v2" /
        "step19_overall_summary.csv",

    "step19_session":
        RESULTS / "tv3_step19_stratified_poisson_timestamp_v2" /
        "step19_by_session.csv",

    "step19_location":
        RESULTS / "tv3_step19_stratified_poisson_timestamp_v2" /
        "step19_by_location.csv",

    "step19_time":
        RESULTS / "tv3_step19_stratified_poisson_timestamp_v2" /
        "step19_time_comparison.csv",

    "step19_location_test":
        RESULTS / "tv3_step19_stratified_poisson_timestamp_v2" /
        "step19_location_rate_test.csv",

    "step19_heterogeneity":
        RESULTS / "tv3_step19_stratified_poisson_timestamp_v2" /
        "step19_between_session_heterogeneity.csv",

    "step19_checks":
        RESULTS / "tv3_step19_stratified_poisson_timestamp_v2" /
        "step19_consistency_checks.csv",

    "step19_exposure":
        RESULTS / "tv3_step19_stratified_poisson_timestamp_v2" /
        "step19_observation_exposure_by_session.csv",

    "step19_interarrivals":
        RESULTS / "tv3_step19_stratified_poisson_timestamp_v2" /
        "step19_timestamp_interarrival_observations.csv",

    "step19_excluded_interarrivals":
        RESULTS / "tv3_step19_stratified_poisson_timestamp_v2" /
        "step19_excluded_interarrival_intervals.csv",

    "step19_observation_gaps":
        RESULTS / "tv3_step19_stratified_poisson_timestamp_v2" /
        "step19_abnormal_observation_gaps.csv",
}


# ============================================================
# 2. RAW DATA FILES
# ============================================================

RAW_EVENT_FILE = (
    PROCESSED / "wifi_disconnect_events.csv"
)

RAW_MARKOV_FILE = (
    PROCESSED / "wifi_markov_internet.csv"
)

RAW_POISSON_FILE = (
    PROCESSED / "wifi_poisson_5min.csv"
)


# ============================================================
# 3. GLOBAL VARIABLES
# ============================================================

data = {}

missing = []
read_errors = []

consistency_checks = []

raw_events = None
raw_markov = None
raw_poisson = None

session_audit = pd.DataFrame()
abnormal_transitions = pd.DataFrame()

actual_sessions = np.nan
actual_locations = np.nan
actual_events = np.nan
actual_observations = np.nan

actual_valid_transitions = np.nan
actual_abnormal_gaps = np.nan
actual_adjacent_event_pairs = np.nan
actual_valid_timestamp_interarrivals = np.nan
actual_excluded_interarrivals = np.nan
actual_mean_interarrival_seconds = np.nan
actual_observed_exposure_seconds = np.nan
actual_excluded_observation_gap_seconds = np.nan
timestamp_interarrival_audit = pd.DataFrame()
timestamp_excluded_interarrivals = pd.DataFrame()

raw_files_exist = False


# ============================================================
# 4. HELPER FUNCTIONS
# ============================================================

def make_unique_columns(columns):

    seen = set()
    output = []

    for col in columns:

        base = str(col).strip()

        if not base:
            base = "unnamed_column"

        candidate = base
        counter = 1

        while candidate.lower() in seen:

            candidate = f"{base}_{counter}"
            counter += 1

        seen.add(candidate.lower())
        output.append(candidate)

    return output


def find_column(df, candidates):

    if df is None or df.empty:
        return None

    lower_map = {
        str(col).strip().lower(): col
        for col in df.columns
    }

    for candidate in candidates:

        key = candidate.strip().lower()

        if key in lower_map:
            return lower_map[key]

    return None


def table_to_text(df, max_rows=30):

    if df is None or df.empty:
        return "No source table available."

    return df.head(max_rows).to_string(
        index=False
    )


def get_first_value(df, column, default=np.nan):
    """Return a scalar from the first row without hiding missing fields."""
    if df is None or df.empty or column not in df.columns:
        return default
    value = df.iloc[0][column]
    return default if pd.isna(value) else value


def format_number(value, digits=6):
    try:
        number = float(value)
        if np.isfinite(number):
            return f"{number:.{digits}f}"
    except (TypeError, ValueError):
        pass
    return "Not available"


def add_check(name, passed, detail):

    consistency_checks.append({

        "check": name,
        "passed": bool(passed),
        "detail": str(detail)

    })


def save_combined(keys, output_name):

    frames = []

    for key in keys:

        if key not in data:
            continue

        df = data[key].copy()

        df.columns = make_unique_columns(
            df.columns
        )

        df = df.rename(
            columns={
                col: f"{key}__{col}"
                for col in df.columns
            }
        )

        df.insert(
            0,
            "source_file",
            SOURCES[key].name
        )

        df.insert(
            0,
            "source_step",
            key
        )

        frames.append(df)

    if frames:

        result = pd.concat(
            frames,
            ignore_index=True,
            sort=False
        )

    else:

        result = pd.DataFrame(
            columns=[
                "source_step",
                "source_file"
            ]
        )

    result.columns = make_unique_columns(
        result.columns
    )

    output_path = OUT / output_name

    result.to_csv(
        output_path,
        index=False,
        encoding="utf-8-sig"
    )

    print(
        f"[SAVED] {output_name}: "
        f"{len(result)} rows, "
        f"{len(result.columns)} columns"
    )

    return result


def audit_csv_headers():

    print("\n" + "=" * 75)
    print("CSV HEADER AUDIT")
    print("=" * 75)

    all_ok = True

    for path in sorted(OUT.glob("*.csv")):

        try:

            header = pd.read_csv(
                path,
                nrows=0,
                encoding="utf-8-sig"
            ).columns.astype(str).tolist()

            normalized = [
                col.lower()
                for col in header
            ]

            duplicates = sorted({
                col for col in normalized
                if normalized.count(col) > 1
            })

            if duplicates:

                all_ok = False

                print(
                    f"[ERROR] {path.name}: "
                    f"{duplicates}"
                )

            else:

                print(
                    f"[OK] {path.name}: "
                    f"{len(header)} unique columns"
                )

        except Exception as exc:

            all_ok = False

            print(
                f"[ERROR] {path.name}: {exc}"
            )

    return all_ok


# ============================================================
# 5. LOAD SOURCE FILES
# ============================================================

print("=" * 75)
print("STEP 20 - LOADING SOURCE FILES")
print("=" * 75)

for key, path in SOURCES.items():

    if not path.exists():

        missing.append(
            (key, str(path), "FILE NOT FOUND")
        )

        print(f"[MISSING] {key}")
        continue

    try:

        df = pd.read_csv(
            path,
            encoding="utf-8-sig"
        )

        data[key] = df

        if df.empty:

            print(
                f"[WARNING] {key}: empty file"
            )

        else:

            print(
                f"[OK] {key}: {len(df)} rows"
            )

    except Exception as exc:

        read_errors.append(
            (key, str(path), str(exc))
        )

        print(
            f"[ERROR] {key}: {exc}"
        )


# ============================================================
# 6. MODEL COMPARISON
# ============================================================

print("\n" + "=" * 75)
print("6. MODEL COMPARISON")
print("=" * 75)

model_comparison = save_combined(
    [
        "poisson_model_comparison",
        "nb_step5_fit",
        "step14_comparison",
        "step16_cv",
        "step16_common_cv",
    ],
    "step20_model_comparison.csv"
)


# ============================================================
# 7. MODEL VALIDATION
# ============================================================

print("\n" + "=" * 75)
print("7. MODEL VALIDATION")
print("=" * 75)

validation = save_combined(
    [
        "step12_gof",
        "step12_gof_statistics",
        "step14_lrt",
        "step15_gof",
        "step17_summary",
        "step18_overall",
        "step19_overall",
        "step19_location_test",
        "step19_checks",
        "step10_markov_matrix",
        "step10_markov_counts",
        "step10_initial_distribution",
        "step10_excluded_transitions",
    ],
    "step20_model_validation.csv"
)


# ============================================================
# 8. PROBABILITY COMPARISON
# ============================================================

print("\n" + "=" * 75)
print("8. PROBABILITY COMPARISON")
print("=" * 75)

probability = save_combined(
    [
        "step10_probability",
        "step9_probability_bootstrap",
    ],
    "step20_probability_comparison.csv"
)


# ============================================================
# 9. HETEROGENEITY
# ============================================================

print("\n" + "=" * 75)
print("9. HETEROGENEITY")
print("=" * 75)

heterogeneity = save_combined(
    [
        "step13_summary",
        "step13_location",
        "step19_heterogeneity",
        "step19_location",
        "step19_time",
        "step19_session",
    ],
    "step20_heterogeneity_summary.csv"
)


# ============================================================
# 10. RETRIEVE IMPORTANT SOURCE TABLES
# ============================================================

step16_df = data.get("step16_common_cv")
step19_df = data.get("step19_overall")
step19_time_df = data.get("step19_time")
step19_location_test_df = data.get("step19_location_test")

step10_df = data.get("step10_probability")
bootstrap_df = data.get("step9_probability_bootstrap")

step12_df = data.get("step12_gof")
step15_df = data.get("step15_gof")

step18_df = data.get("step18_overall")
step18_session_df = data.get("step18_session")
step18_location_df = data.get("step18_location")
step19_exposure_df = data.get("step19_exposure")
step19_interarrivals_df = data.get("step19_interarrivals")
step19_excluded_interarrivals_df = data.get("step19_excluded_interarrivals")
step19_observation_gaps_df = data.get("step19_observation_gaps")

step14_df = data.get("step14_comparison")
step14_lrt_df = data.get("step14_lrt")

step10_matrix_df = data.get("step10_markov_matrix")
step10_initial_df = data.get("step10_initial_distribution")

step10_excluded_df = data.get(
    "step10_excluded_transitions"
)


# ============================================================
# 11. ACTUAL DATA CONSISTENCY CHECKS
# ============================================================

print("\n" + "=" * 75)
print("11. ACTUAL DATA CONSISTENCY CHECKS")
print("=" * 75)


# ------------------------------------------------------------
# 11.1 Required raw files
# ------------------------------------------------------------

required_raw_files = [
    RAW_EVENT_FILE,
    RAW_MARKOV_FILE,
    RAW_POISSON_FILE,
]

raw_files_exist = all(
    path.exists()
    for path in required_raw_files
)

for path in required_raw_files:

    add_check(
        f"Raw file exists: {path.name}",
        path.exists(),
        str(path)
    )


# ------------------------------------------------------------
# 11.2 Load raw data
# ------------------------------------------------------------

if raw_files_exist:

    try:

        raw_events = pd.read_csv(
            RAW_EVENT_FILE,
            encoding="utf-8-sig"
        )

        raw_markov = pd.read_csv(
            RAW_MARKOV_FILE,
            encoding="utf-8-sig"
        )

        raw_poisson = pd.read_csv(
            RAW_POISSON_FILE,
            encoding="utf-8-sig"
        )

        required_markov_columns = [
            "session_id",
            "timestamp",
            "status",
            "location_id",
            "target",
        ]

        required_event_columns = [
            "session_id",
            "start_seq",
            "start_timestamp",
        ]

        required_poisson_columns = [
            "session_id",
            "disconnect_events",
        ]

        missing_markov_columns = [
            col for col in required_markov_columns
            if col not in raw_markov.columns
        ]

        missing_event_columns = [
            col for col in required_event_columns
            if col not in raw_events.columns
        ]

        missing_poisson_columns = [
            col for col in required_poisson_columns
            if col not in raw_poisson.columns
        ]

        add_check(
            "Markov raw data required columns",
            len(missing_markov_columns) == 0,
            f"Missing: {missing_markov_columns}"
        )

        add_check(
            "Event raw data required columns",
            len(missing_event_columns) == 0,
            f"Missing: {missing_event_columns}"
        )

        add_check(
            "Poisson raw data required columns",
            len(missing_poisson_columns) == 0,
            f"Missing: {missing_poisson_columns}"
        )

        columns_available = (
            len(missing_markov_columns) == 0
            and len(missing_event_columns) == 0
            and len(missing_poisson_columns) == 0
        )

        if columns_available:

            # Filter Internet target

            raw_markov["target"] = (
                raw_markov["target"]
                .astype(str)
                .str.strip()
                .str.lower()
            )

            raw_markov = raw_markov[
                raw_markov["target"] == "internet"
            ].copy()

            raw_markov["timestamp"] = pd.to_datetime(
                raw_markov["timestamp"],
                errors="coerce"
            )

            raw_markov = raw_markov.dropna(
                subset=[
                    "session_id",
                    "timestamp",
                    "status",
                ]
            )

            raw_markov["session_id"] = (
                raw_markov["session_id"].astype(str)
            )

            raw_events["session_id"] = (
                raw_events["session_id"].astype(str)
            )

            raw_events["start_timestamp"] = pd.to_datetime(
                raw_events["start_timestamp"],
                errors="coerce"
            )

            raw_poisson["session_id"] = (
                raw_poisson["session_id"].astype(str)
            )

            # Actual counts

            actual_sessions = (
                raw_markov["session_id"].nunique()
            )

            actual_locations = (
                raw_markov["location_id"].nunique()
            )

            actual_events = len(raw_events)

            actual_observations = len(raw_markov)

            event_sessions = set(
                raw_events["session_id"].unique()
            )

            markov_sessions = set(
                raw_markov["session_id"].unique()
            )

            poisson_sessions = set(
                raw_poisson["session_id"].unique()
            )

            # Session count

            add_check(
                "Expected session count",
                actual_sessions == EXPECTED_SESSIONS,
                f"Actual: {actual_sessions}; expected: {EXPECTED_SESSIONS}"
            )

            # Location count

            add_check(
                "Expected location count",
                actual_locations == EXPECTED_LOCATIONS,
                f"Actual: {actual_locations}; expected: {EXPECTED_LOCATIONS}"
            )

            # Disconnect episodes

            add_check(
                "Expected disconnect episode count",
                actual_events == EXPECTED_EVENTS,
                f"Actual: {actual_events}; expected: {EXPECTED_EVENTS}"
            )

            # Observation count

            add_check(
                "Expected Markov observation count",
                actual_observations == EXPECTED_OBSERVATIONS,
                f"Actual: {actual_observations}; expected: {EXPECTED_OBSERVATIONS}"
            )

            # Session IDs

            add_check(
                "Event and Markov session IDs match",
                event_sessions == markov_sessions,
                (
                    f"Event-only: {sorted(event_sessions - markov_sessions)}; "
                    f"Markov-only: {sorted(markov_sessions - event_sessions)}"
                )
            )

            add_check(
                "Poisson and Markov session IDs match",
                poisson_sessions == markov_sessions,
                (
                    f"Poisson-only: {sorted(poisson_sessions - markov_sessions)}; "
                    f"Markov-only: {sorted(markov_sessions - poisson_sessions)}"
                )
            )

            # 300 observations per session

            session_audit = (
                raw_markov.groupby("session_id")
                .agg(
                    observations=("timestamp", "size"),
                    unique_timestamps=("timestamp", "nunique"),
                    location_count=("location_id", "nunique"),
                )
                .reset_index()
            )

            all_300 = bool(
                (
                    session_audit["observations"]
                    == EXPECTED_OBSERVATIONS_PER_SESSION
                ).all()
            )

            add_check(
                "All sessions have 300 observations",
                all_300,
                (
                    f"{int((session_audit['observations'] == 300).sum())}/"
                    f"{len(session_audit)} sessions have 300 observations"
                )
            )

            # Unique timestamps

            all_unique = bool(
                (
                    session_audit["observations"]
                    == session_audit["unique_timestamps"]
                ).all()
            )

            duplicate_count = int(
                (
                    session_audit["observations"]
                    - session_audit["unique_timestamps"]
                ).sum()
            )

            add_check(
                "All timestamps are unique within sessions",
                all_unique,
                f"Duplicate timestamps: {duplicate_count}"
            )

            # One location per session

            one_location = bool(
                (
                    session_audit["location_count"] == 1
                ).all()
            )

            add_check(
                "Each session has one location",
                one_location,
                (
                    f"Sessions with one location: "
                    f"{int((session_audit['location_count'] == 1).sum())}/"
                    f"{len(session_audit)}"
                )
            )

            # Timestamp gap audit

            raw_markov = raw_markov.sort_values(
                [
                    "session_id",
                    "timestamp",
                ]
            ).copy()

            raw_markov["previous_timestamp"] = (
                raw_markov.groupby("session_id")["timestamp"].shift(1)
            )
            raw_markov["gap_sec"] = (
                raw_markov
                .groupby("session_id")["timestamp"]
                .diff()
                .dt.total_seconds()
            )

            abnormal_transitions = raw_markov[
                (
                    raw_markov["gap_sec"]
                    > MAX_ACCEPTED_GAP_SECONDS
                )
                |
                (
                    raw_markov["gap_sec"] <= 0
                )
            ].copy()

            total_possible_transitions = int(
                raw_markov["gap_sec"].notna().sum()
            )

            actual_abnormal_gaps = len(
                abnormal_transitions
            )

            actual_valid_transitions = (
                total_possible_transitions
                - actual_abnormal_gaps
            )

            # ----------------------------------------------------
            # Independent timestamp-based event-time audit
            # ----------------------------------------------------
            # Step 17's legacy interarrival_summary.csv is sequence-gap
            # based. It is intentionally NOT used as elapsed seconds.
            # Recompute adjacent event intervals from event timestamps
            # and exclude only intervals crossing an abnormal Markov gap.

            timestamp_interarrival_records = []
            timestamp_excluded_records = []

            valid_event_rows = raw_events.dropna(
                subset=["session_id", "start_timestamp"]
            ).copy()

            for session_id, event_group in valid_event_rows.groupby("session_id"):
                event_group = event_group.sort_values("start_timestamp")
                event_times = event_group["start_timestamp"].tolist()
                event_seqs = event_group["start_seq"].tolist()

                session_abnormal = abnormal_transitions[
                    abnormal_transitions["session_id"].astype(str) == str(session_id)
                ]
                abnormal_right_edges = session_abnormal["timestamp"].tolist()

                for pair_index in range(1, len(event_times)):
                    left_time = event_times[pair_index - 1]
                    right_time = event_times[pair_index]
                    interval_seconds = (right_time - left_time).total_seconds()

                    crossed_gap = any(
                        left_time <= gap_right_edge <= right_time
                        for gap_right_edge in abnormal_right_edges
                    )
                    valid_interval = bool(
                        np.isfinite(interval_seconds)
                        and interval_seconds > 0
                        and not crossed_gap
                    )

                    record = {
                        "session_id": str(session_id),
                        "previous_event_start_seq": event_seqs[pair_index - 1],
                        "current_event_start_seq": event_seqs[pair_index],
                        "previous_event_timestamp": left_time,
                        "current_event_timestamp": right_time,
                        "interarrival_sec": interval_seconds,
                        "crosses_abnormal_timestamp_gap": bool(crossed_gap),
                        "is_valid_interarrival": valid_interval,
                    }
                    timestamp_interarrival_records.append(record)
                    if not valid_interval:
                        timestamp_excluded_records.append(record)

            timestamp_interarrival_audit = pd.DataFrame(
                timestamp_interarrival_records
            )
            timestamp_excluded_interarrivals = pd.DataFrame(
                timestamp_excluded_records
            )

            actual_adjacent_event_pairs = int(
                len(timestamp_interarrival_audit)
            )
            actual_excluded_interarrivals = int(
                len(timestamp_excluded_interarrivals)
            )
            actual_valid_timestamp_interarrivals = (
                actual_adjacent_event_pairs - actual_excluded_interarrivals
            )
            valid_timestamp_intervals = timestamp_interarrival_audit.loc[
                timestamp_interarrival_audit["is_valid_interarrival"],
                "interarrival_sec",
            ].to_numpy(dtype=float)
            actual_mean_interarrival_seconds = (
                float(np.mean(valid_timestamp_intervals))
                if len(valid_timestamp_intervals)
                else np.nan
            )

            positive_gap_mask = (
                raw_markov["gap_sec"].notna()
                & (raw_markov["gap_sec"] > 0)
            )
            valid_exposure_mask = (
                positive_gap_mask
                & (raw_markov["gap_sec"] <= MAX_ACCEPTED_GAP_SECONDS)
            )
            excluded_exposure_mask = (
                raw_markov["gap_sec"] > MAX_ACCEPTED_GAP_SECONDS
            )

            actual_observed_exposure_seconds = float(
                raw_markov.loc[valid_exposure_mask, "gap_sec"].sum()
            )
            actual_excluded_observation_gap_seconds = float(
                raw_markov.loc[excluded_exposure_mask, "gap_sec"].sum()
            )

            add_check(
                "Expected adjacent timestamp event pairs",
                actual_adjacent_event_pairs == EXPECTED_ADJACENT_EVENT_PAIRS,
                (
                    f"Actual: {actual_adjacent_event_pairs}; "
                    f"expected: {EXPECTED_ADJACENT_EVENT_PAIRS}"
                )
            )

            add_check(
                "Expected valid timestamp interarrivals",
                actual_valid_timestamp_interarrivals
                == EXPECTED_VALID_TIMESTAMP_INTERARRIVALS,
                (
                    f"Actual: {actual_valid_timestamp_interarrivals}; "
                    f"expected: {EXPECTED_VALID_TIMESTAMP_INTERARRIVALS}"
                )
            )

            add_check(
                "Expected excluded timestamp interarrivals",
                actual_excluded_interarrivals == EXPECTED_EXCLUDED_INTERARRIVALS,
                (
                    f"Actual: {actual_excluded_interarrivals}; "
                    f"expected: {EXPECTED_EXCLUDED_INTERARRIVALS}"
                )
            )

            add_check(
                "Timestamp interarrival accounting is complete",
                actual_valid_timestamp_interarrivals
                + actual_excluded_interarrivals
                == actual_adjacent_event_pairs,
                (
                    f"Valid {actual_valid_timestamp_interarrivals} + excluded "
                    f"{actual_excluded_interarrivals} = "
                    f"{actual_adjacent_event_pairs} adjacent pairs"
                )
            )

            add_check(
                "Observed exposure matches timestamp audit",
                np.isclose(
                    actual_observed_exposure_seconds,
                    EXPECTED_OBSERVED_EXPOSURE_SECONDS,
                    atol=0.01,
                ),
                (
                    f"Actual: {actual_observed_exposure_seconds:.6f}s; "
                    f"expected: {EXPECTED_OBSERVED_EXPOSURE_SECONDS:.6f}s"
                )
            )

            add_check(
                "Excluded observation gap duration matches audit",
                np.isclose(
                    actual_excluded_observation_gap_seconds,
                    EXPECTED_EXCLUDED_OBSERVATION_GAP_SECONDS,
                    atol=0.01,
                ),
                (
                    f"Actual: {actual_excluded_observation_gap_seconds:.6f}s; "
                    f"expected: {EXPECTED_EXCLUDED_OBSERVATION_GAP_SECONDS:.6f}s"
                )
            )

            # Compare timestamp-based Step 18 and Step 19 source tables
            # with independently reconstructed values from the raw data.
            step18_overall_loaded = data.get("step18_overall")
            if step18_overall_loaded is not None and not step18_overall_loaded.empty:
                s18_intervals = pd.to_numeric(
                    get_first_value(
                        step18_overall_loaded,
                        "total_interarrival_observations",
                        np.nan,
                    ),
                    errors="coerce",
                )
                s18_excluded = pd.to_numeric(
                    get_first_value(
                        step18_overall_loaded,
                        "excluded_interarrival_intervals",
                        np.nan,
                    ),
                    errors="coerce",
                )
                add_check(
                    "Step 18 timestamp interval count matches raw audit",
                    (
                        pd.notna(s18_intervals)
                        and int(s18_intervals) == actual_valid_timestamp_interarrivals
                    ),
                    (
                        f"Step 18: {s18_intervals}; "
                        f"raw audit: {actual_valid_timestamp_interarrivals}"
                    ),
                )
                add_check(
                    "Step 18 excluded interval count matches raw audit",
                    (
                        pd.notna(s18_excluded)
                        and int(s18_excluded) == actual_excluded_interarrivals
                    ),
                    (
                        f"Step 18: {s18_excluded}; "
                        f"raw audit: {actual_excluded_interarrivals}"
                    ),
                )
            else:
                add_check(
                    "Step 18 timestamp overall source available",
                    False,
                    "Timestamp-based Step 18 overall summary is unavailable.",
                )

            step19_overall_loaded = data.get("step19_overall")
            if step19_overall_loaded is not None and not step19_overall_loaded.empty:
                step19_pairs = pd.to_numeric(
                    get_first_value(
                        step19_overall_loaded,
                        "total_expected_adjacent_event_pairs",
                        np.nan,
                    ),
                    errors="coerce",
                )
                step19_valid = pd.to_numeric(
                    get_first_value(
                        step19_overall_loaded,
                        "total_valid_timestamp_interarrivals",
                        np.nan,
                    ),
                    errors="coerce",
                )
                step19_excluded = pd.to_numeric(
                    get_first_value(
                        step19_overall_loaded,
                        "excluded_interarrival_intervals",
                        np.nan,
                    ),
                    errors="coerce",
                )
                step19_exposure = pd.to_numeric(
                    get_first_value(
                        step19_overall_loaded,
                        "total_observed_exposure_sec",
                        np.nan,
                    ),
                    errors="coerce",
                )
                step19_excluded_gap = pd.to_numeric(
                    get_first_value(
                        step19_overall_loaded,
                        "total_excluded_observation_gap_sec",
                        np.nan,
                    ),
                    errors="coerce",
                )

                add_check(
                    "Step 19 adjacent event-pair count matches raw audit",
                    pd.notna(step19_pairs)
                    and int(step19_pairs) == actual_adjacent_event_pairs,
                    f"Step 19: {step19_pairs}; raw audit: {actual_adjacent_event_pairs}",
                )
                add_check(
                    "Step 19 valid interarrival count matches raw audit",
                    pd.notna(step19_valid)
                    and int(step19_valid) == actual_valid_timestamp_interarrivals,
                    f"Step 19: {step19_valid}; raw audit: {actual_valid_timestamp_interarrivals}",
                )
                add_check(
                    "Step 19 excluded interval count matches raw audit",
                    pd.notna(step19_excluded)
                    and int(step19_excluded) == actual_excluded_interarrivals,
                    f"Step 19: {step19_excluded}; raw audit: {actual_excluded_interarrivals}",
                )
                add_check(
                    "Step 19 observed exposure matches raw audit",
                    pd.notna(step19_exposure)
                    and np.isclose(
                        float(step19_exposure),
                        actual_observed_exposure_seconds,
                        atol=0.01,
                    ),
                    (
                        f"Step 19: {step19_exposure}; "
                        f"raw audit: {actual_observed_exposure_seconds:.6f}s"
                    ),
                )
                add_check(
                    "Step 19 excluded gap duration matches raw audit",
                    pd.notna(step19_excluded_gap)
                    and np.isclose(
                        float(step19_excluded_gap),
                        actual_excluded_observation_gap_seconds,
                        atol=0.01,
                    ),
                    (
                        f"Step 19: {step19_excluded_gap}; "
                        f"raw audit: {actual_excluded_observation_gap_seconds:.6f}s"
                    ),
                )
            else:
                add_check(
                    "Step 19 timestamp overall source available",
                    False,
                    "Timestamp-based Step 19 v2 overall summary is unavailable.",
                )

            add_check(
                "Step 19 session exposure table available",
                (
                    step19_exposure_df is not None
                    and len(step19_exposure_df) == EXPECTED_SESSIONS
                ),
                (
                    f"Rows: {len(step19_exposure_df) if step19_exposure_df is not None else 0}; "
                    f"expected: {EXPECTED_SESSIONS}"
                ),
            )

            # Pair-level reconciliation: raw event timestamps vs the
            # timestamp candidates used by Step 18 and Step 19 v2.
            raw_valid_pairs = timestamp_interarrival_audit.loc[
                timestamp_interarrival_audit["is_valid_interarrival"],
                [
                    "session_id",
                    "previous_event_start_seq",
                    "current_event_start_seq",
                    "interarrival_sec",
                ],
            ].rename(
                columns={
                    "previous_event_start_seq": "previous_start_seq",
                    "current_event_start_seq": "current_start_seq",
                    "interarrival_sec": "raw_interarrival_sec",
                }
            ).copy()
            raw_valid_pairs["session_id"] = raw_valid_pairs["session_id"].astype(str)
            raw_valid_pairs["previous_start_seq"] = pd.to_numeric(
                raw_valid_pairs["previous_start_seq"], errors="coerce"
            )
            raw_valid_pairs["current_start_seq"] = pd.to_numeric(
                raw_valid_pairs["current_start_seq"], errors="coerce"
            )

            def check_interval_source(source_df, source_label):
                required_pair_columns = {
                    "session_id",
                    "previous_start_seq",
                    "current_start_seq",
                    "interarrival_sec",
                }
                if (
                    source_df is None
                    or source_df.empty
                    or not required_pair_columns.issubset(source_df.columns)
                ):
                    add_check(
                        f"{source_label} pair-level interval audit available",
                        False,
                        "Missing table or required pair/time columns.",
                    )
                    return

                source_pairs = source_df[
                    [
                        "session_id",
                        "previous_start_seq",
                        "current_start_seq",
                        "interarrival_sec",
                    ]
                ].copy()
                source_pairs["session_id"] = source_pairs["session_id"].astype(str)
                source_pairs["previous_start_seq"] = pd.to_numeric(
                    source_pairs["previous_start_seq"], errors="coerce"
                )
                source_pairs["current_start_seq"] = pd.to_numeric(
                    source_pairs["current_start_seq"], errors="coerce"
                )
                source_pairs["interarrival_sec"] = pd.to_numeric(
                    source_pairs["interarrival_sec"], errors="coerce"
                )

                merged_pairs = raw_valid_pairs.merge(
                    source_pairs,
                    on=["session_id", "previous_start_seq", "current_start_seq"],
                    how="outer",
                    indicator=True,
                    validate="one_to_one",
                )
                matched = merged_pairs["_merge"].eq("both")
                differences = (
                    merged_pairs.loc[matched, "raw_interarrival_sec"]
                    - merged_pairs.loc[matched, "interarrival_sec"]
                ).abs()
                max_difference = (
                    float(differences.max()) if len(differences) else np.inf
                )
                all_pairs_match = bool(
                    len(merged_pairs) == EXPECTED_VALID_TIMESTAMP_INTERARRIVALS
                    and matched.all()
                    and np.isfinite(max_difference)
                    and max_difference <= 1e-6
                )
                add_check(
                    f"{source_label} pair-level intervals match raw timestamps",
                    all_pairs_match,
                    (
                        f"Rows: {len(source_pairs)}; matched: {int(matched.sum())}; "
                        f"max absolute time difference: {max_difference:.9f}s"
                    ),
                )

            check_interval_source(
                data.get("step18_timestamp_candidates"),
                "Step 18 timestamp candidates",
            )
            check_interval_source(
                step19_interarrivals_df,
                "Step 19 timestamp interarrivals",
            )

            # Check the independently reconstructed mean elapsed interval too.
            step18_mean = pd.to_numeric(
                get_first_value(step18_overall_loaded, "overall_mean_interarrival_sec", np.nan)
                if step18_overall_loaded is not None else np.nan,
                errors="coerce",
            )
            add_check(
                "Step 18 mean interarrival matches raw timestamp audit",
                pd.notna(step18_mean)
                and np.isclose(
                    float(step18_mean),
                    actual_mean_interarrival_seconds,
                    atol=1e-6,
                ),
                (
                    f"Step 18: {step18_mean}; "
                    f"raw audit: {actual_mean_interarrival_seconds:.9f}s"
                ),
            )

            # Compare with Step 10 excluded transitions
            add_check(
                "Expected abnormal timestamp gaps",
                actual_abnormal_gaps == EXPECTED_ABNORMAL_GAPS,
                (
                    f"Actual: {actual_abnormal_gaps}; "
                    f"expected: {EXPECTED_ABNORMAL_GAPS}"
                )
            )

            add_check(
                "Expected valid Markov transitions",
                actual_valid_transitions == EXPECTED_VALID_TRANSITIONS,
                (
                    f"Actual: {actual_valid_transitions}; "
                    f"expected: {EXPECTED_VALID_TRANSITIONS}"
                )
            )

            # Compare with Step 10 excluded transitions

            if (
                step10_excluded_df is not None
                and not step10_excluded_df.empty
            ):

                excluded_session_col = find_column(
                    step10_excluded_df,
                    ["session_id"]
                )

                add_check(
                    "Step 10 excluded-transition count matches raw audit",
                    len(step10_excluded_df) == actual_abnormal_gaps,
                    (
                        f"Step 10: {len(step10_excluded_df)}; "
                        f"raw audit: {actual_abnormal_gaps}"
                    )
                )

                if excluded_session_col is not None:

                    excluded_sessions = set(
                        step10_excluded_df[
                            excluded_session_col
                        ].dropna().astype(str)
                    )

                    raw_abnormal_sessions = set(
                        abnormal_transitions[
                            "session_id"
                        ].dropna().astype(str)
                    )

                    add_check(
                        "Abnormal transition session IDs match",
                        excluded_sessions == raw_abnormal_sessions,
                        (
                            f"Step 10: {sorted(excluded_sessions)}; "
                            f"raw audit: {sorted(raw_abnormal_sessions)}"
                        )
                    )

            else:

                add_check(
                    "Step 10 excluded-transition audit available",
                    False,
                    "Step 10 excluded-transition file missing or empty."
                )

            # Print audit

            print("\nACTUAL DATA AUDIT")

            print(f"Sessions: {actual_sessions}")
            print(f"Locations: {actual_locations}")
            print(f"Disconnect episodes: {actual_events}")
            print(f"Markov observations: {actual_observations}")

            print(
                f"Possible transitions: {total_possible_transitions}"
            )

            print(
                f"Abnormal transitions: {actual_abnormal_gaps}"
            )

            print(
                f"Valid transitions: {actual_valid_transitions}"
            )

            print("\nABNORMAL TRANSITION DETAILS")

            if len(abnormal_transitions):

                print(
                    abnormal_transitions[
                        [
                            "session_id",
                            "timestamp",
                            "gap_sec",
                            "status",
                        ]
                    ].to_string(index=False)
                )

            else:

                print("No abnormal transitions found.")

            session_audit.to_csv(
                OUT / "step20_raw_session_audit.csv",
                index=False,
                encoding="utf-8-sig"
            )

            abnormal_transitions.to_csv(
                OUT / "step20_raw_abnormal_transitions.csv",
                index=False,
                encoding="utf-8-sig"
            )

            timestamp_interarrival_audit.to_csv(
                OUT / "step20_timestamp_interarrival_audit.csv",
                index=False,
                encoding="utf-8-sig"
            )

            timestamp_excluded_interarrivals.to_csv(
                OUT / "step20_timestamp_excluded_interarrivals.csv",
                index=False,
                encoding="utf-8-sig"
            )

            print(
                "\n[SAVED] step20_raw_session_audit.csv"
            )

            print(
                "[SAVED] step20_raw_abnormal_transitions.csv"
            )
            print(
                "[SAVED] step20_timestamp_interarrival_audit.csv"
            )
            print(
                "[SAVED] step20_timestamp_excluded_interarrivals.csv"
            )

            print("\nTIMESTAMP EVENT-TIME AUDIT")
            print(f"Adjacent event pairs: {actual_adjacent_event_pairs}")
            print(
                "Valid timestamp interarrivals: "
                f"{actual_valid_timestamp_interarrivals}"
            )
            print(
                "Excluded interarrivals: "
                f"{actual_excluded_interarrivals}"
            )
            print(
                "Mean valid interarrival (seconds): "
                f"{actual_mean_interarrival_seconds:.6f}"
            )
            print(
                "Observed exposure (seconds): "
                f"{actual_observed_exposure_seconds:.3f}"
            )
            print(
                "Excluded observation gap (seconds): "
                f"{actual_excluded_observation_gap_seconds:.3f}"
            )

        else:

            add_check(
                "Raw data validation execution",
                False,
                "Required columns are missing."
            )

    except Exception as exc:

        add_check(
            "Raw data validation execution",
            False,
            str(exc)
        )

        print(
            f"[ERROR] Raw data validation: {exc}"
        )

else:

    add_check(
        "Raw processed data validation",
        False,
        "At least one required raw data file is missing."
    )


# ============================================================
# 12. STEP 19 CONSISTENCY VALIDATION
# ============================================================

print("\n" + "=" * 75)
print("12. STEP 19 CONSISTENCY VALIDATION")
print("=" * 75)

step19_checks_df = data.get("step19_checks")

if (
    step19_checks_df is not None
    and not step19_checks_df.empty
    and {"check", "passed", "detail"}.issubset(
        step19_checks_df.columns
    )
):

    passed_values = (
        step19_checks_df["passed"]
        .astype(str)
        .str.strip()
        .str.lower()
        .isin(["true", "1", "yes"])
    )

    all_step19_passed = bool(
        passed_values.all()
    )

    add_check(
        "Step 19 consistency checks",
        all_step19_passed,
        (
            f"Passed: {int(passed_values.sum())}/"
            f"{len(passed_values)}"
        )
    )

else:

    add_check(
        "Step 19 consistency checks",
        False,
        "Step 19 consistency file missing or invalid."
    )


# Confirm that Step 19's per-session timing tests reflect the timestamp v2 output.
step19_session_checks = data.get("step19_session")
if (
    step19_session_checks is not None
    and not step19_session_checks.empty
    and "holm_adjusted_p_value" in step19_session_checks.columns
):
    adjusted_p = pd.to_numeric(
        step19_session_checks["holm_adjusted_p_value"],
        errors="coerce",
    )
    eligible_count = int(adjusted_p.notna().sum())
    rejected_count = int((adjusted_p < ALPHA).sum())
    add_check(
        "Step 19 Holm conditional-timing result",
        eligible_count == 28 and rejected_count == 0,
        f"Eligible sessions: {eligible_count}; rejected after Holm: {rejected_count}",
    )
else:
    eligible_count = 0
    rejected_count = 0
    add_check(
        "Step 19 Holm conditional-timing result available",
        False,
        "Timestamp-based Step 19 session table or Holm-adjusted p-values missing.",
    )


# ============================================================
# 13. STEP 10 RESULT VALIDATION
# ============================================================

print("\n" + "=" * 75)
print("13. STEP 10 RESULT VALIDATION")
print("=" * 75)


# ------------------------------------------------------------
# 13.1 Markov transition matrix
# ------------------------------------------------------------

if (
    step10_matrix_df is not None
    and not step10_matrix_df.empty
):

    numeric_matrix = step10_matrix_df.copy()

    if numeric_matrix.shape[1] >= 5:

        matrix_values = numeric_matrix.iloc[:, 1:]

        matrix_values = matrix_values.apply(
            pd.to_numeric,
            errors="coerce"
        )

        matrix_array = matrix_values.to_numpy(
            dtype=float
        )

        matrix_finite = bool(
            np.isfinite(matrix_array).all()
        )

        matrix_nonnegative = bool(
            (matrix_values >= 0).all().all()
        )

        row_sums = matrix_values.sum(axis=1)

        matrix_rows_sum_one = bool(
            np.allclose(
                row_sums.to_numpy(dtype=float),
                1.0,
                atol=1e-5
            )
        )

        add_check(
            "Markov matrix contains finite probabilities",
            matrix_finite,
            "All entries must be finite."
        )

        add_check(
            "Markov matrix probabilities nonnegative",
            matrix_nonnegative,
            "All entries must be >= 0."
        )

        add_check(
            "Markov matrix rows sum to one",
            matrix_rows_sum_one,
            f"Row sums: {row_sums.tolist()}"
        )

    else:

        add_check(
            "Markov matrix structure",
            False,
            f"Unexpected matrix shape: {numeric_matrix.shape}"
        )

else:

    add_check(
        "Markov transition matrix available",
        False,
        "Step 10 matrix source unavailable."
    )


# ------------------------------------------------------------
# 13.2 Initial distribution
# ------------------------------------------------------------

if (
    step10_initial_df is not None
    and not step10_initial_df.empty
):

    numeric_cols = []

    for col in step10_initial_df.columns:

        converted = pd.to_numeric(
            step10_initial_df[col],
            errors="coerce"
        )

        if converted.notna().any():
            numeric_cols.append(col)

    if numeric_cols:

        values = pd.to_numeric(
            step10_initial_df[numeric_cols[-1]],
            errors="coerce"
        ).dropna()

        initial_sum = float(values.sum())

        add_check(
            "Markov initial distribution sums to one",
            np.isclose(
                initial_sum,
                1.0,
                atol=1e-5
            ),
            f"Initial distribution sum: {initial_sum:.8f}"
        )

    else:

        add_check(
            "Markov initial distribution numeric values",
            False,
            "No numeric probability column found."
        )

else:

    add_check(
        "Markov initial distribution available",
        False,
        "Step 10 initial distribution source unavailable."
    )


# ------------------------------------------------------------
# 13.3 Probability output
# ------------------------------------------------------------

add_check(
    "Step 10 probability comparison available",
    (
        step10_df is not None
        and not step10_df.empty
    ),
    (
        f"{len(step10_df)} rows loaded."
        if step10_df is not None
        else "Source unavailable."
    )
)


# ------------------------------------------------------------
# 13.4 Bootstrap output
# ------------------------------------------------------------

add_check(
    "Step 9 bootstrap summary available",
    (
        bootstrap_df is not None
        and not bootstrap_df.empty
    ),
    (
        f"{len(bootstrap_df)} rows loaded."
        if bootstrap_df is not None
        else "Source unavailable."
    )
)


# ============================================================
# 14. LOLO COMMON-FOLD VALIDATION
# ============================================================

print("\n" + "=" * 75)
print("14. LOLO COMMON-FOLD VALIDATION")
print("=" * 75)

if (
    step16_df is not None
    and not step16_df.empty
):

    model_col = find_column(
        step16_df,
        ["model"]
    )

    if model_col is not None:

        models = (
            step16_df[model_col]
            .dropna()
            .astype(str)
            .unique()
            .tolist()
        )

        add_check(
            "LOLO common-fold model count",
            len(models) == 3,
            f"Found {len(models)} models: {models}"
        )

        print(
            "Common-fold models:",
            models
        )

    else:

        add_check(
            "LOLO common-fold model column",
            False,
            "Model column not found."
        )

else:

    add_check(
        "LOLO common-fold source",
        False,
        "Common-fold comparison unavailable."
    )


# ============================================================
# 15. KEY FINDINGS
# ============================================================

findings = [

    {
        "category": "Dataset",
        "finding": "Number of sessions",
        "value": "30",
        "interpretation":
            "Thirty five-minute observation sessions."
    },

    {
        "category": "Dataset",
        "finding": "Number of locations",
        "value": "15",
        "interpretation":
            "Two sessions per location."
    },

    {
        "category": "Dataset",
        "finding": "Total observations",
        "value": "9000",
        "interpretation":
            "300 observations in each of 30 sessions."
    },

    {
        "category": "Dataset",
        "finding": "Total disconnect episodes",
        "value": "1322",
        "interpretation":
            "Total recorded disconnect episodes."
    },

    {
        "category": "Poisson",
        "finding": "Mean count per session",
        "value": "44.0667",
        "interpretation":
            "Average disconnect count per five-minute session."
    },

    {
        "category": "Poisson",
        "finding": "Variance",
        "value": "394.6161",
        "interpretation":
            "Variance is substantially larger than the mean."
    },

    {
        "category": "Poisson",
        "finding": "Fano factor",
        "value": "8.954979",
        "interpretation":
            "Strong between-session overdispersion."
    },

    {
        "category": "NB2",
        "finding": "Baseline AIC",
        "value": "280.6913",
        "interpretation":
            "Lower than the Poisson baseline AIC."
    },

    {
        "category": "NB2",
        "finding": "Baseline alpha",
        "value": "0.365006",
        "interpretation":
            "Positive dispersion parameter."
    },

    {
        "category": "NB2",
        "finding": "Regression GOF",
        "value": "Rejected",
        "interpretation":
            "NB2 regression retains goodness-of-fit limitations."
    },

    {
        "category": "Cross-validation",
        "finding": "Predictive candidate",
        "value": "NB2 Time + Crowd",
        "interpretation":
            "Competitive performance on common LOLO folds."
    },

    {
        "category": "Step 18",
        "finding": "Timestamp exponential interarrival GOF",
        "value": (
            f"KS = {format_number(get_first_value(step18_df, 'ks_statistic'))}; "
            f"bootstrap p = {format_number(get_first_value(step18_df, 'bootstrap_p_value'))}"
        ),
        "interpretation":
            "Pooled timestamp-based exponential fit is rejected; intervals crossing the abnormal observation gap are excluded."
    },

    {
        "category": "Step 18/19",
        "finding": "Mean valid timestamp interarrival",
        "value": format_number(actual_mean_interarrival_seconds) + " seconds",
        "interpretation":
            "Arithmetic mean of the 1291 valid elapsed-time intervals reconstructed from raw event timestamps."
    },

    {
        "category": "Step 18/19",
        "finding": "Valid timestamp interarrivals",
        "value": (
            f"{actual_valid_timestamp_interarrivals} valid / "
            f"{actual_excluded_interarrivals} excluded"
        ),
        "interpretation":
            "Adjacent event pairs are recomputed in elapsed seconds from raw timestamps."
    },

    {
        "category": "Step 19",
        "finding": "Conditional uniformity after Holm",
        "value": f"{rejected_count}/{eligible_count} rejected",
        "interpretation":
            "No eligible session rejected after Holm correction in the timestamp-based test."
    },

    {
        "category": "Step 19",
        "finding": "Morning vs Afternoon",
        "value": (
            f"p = {format_number(get_first_value(step19_time_df, 'wilcoxon_p_value'))}; "
            f"morning = {format_number(get_first_value(step19_time_df, 'morning_mean_rate'))}/min; "
            f"afternoon = {format_number(get_first_value(step19_time_df, 'afternoon_mean_rate'))}/min"
        ),
        "interpretation":
            "Exposure-adjusted paired rates differ marginally at the 5% level; treat as exploratory."
    },

    {
        "category": "Step 19",
        "finding": "Location comparison",
        "value": f"p = {format_number(get_first_value(step19_location_test_df, 'p_value'))}",
        "interpretation":
            "No evidence of location-level exposure-adjusted rate differences; only two sessions per location."
    },

    {
        "category": "Step 19",
        "finding": "Total observed exposure",
        "value": format_number(actual_observed_exposure_seconds, 3) + " seconds",
        "interpretation":
            "Exposure is accumulated from valid timestamp intervals; the 44.627-second abnormal gap is excluded."
    },

    {
        "category": "Step 10",
        "finding": "Abnormal timestamp gaps",
        "value": "1",
        "interpretation":
            "One abnormal transition excluded from Markov estimation."
    },

    {
        "category": "Step 10",
        "finding": "Valid Markov transitions",
        "value": "8969",
        "interpretation":
            "Transitions retained after timestamp-gap audit."
    },

]

findings_df = pd.DataFrame(findings)

findings_df.to_csv(
    OUT / "step20_key_findings.csv",
    index=False,
    encoding="utf-8-sig"
)

print(
    f"[SAVED] step20_key_findings.csv: "
    f"{len(findings_df)} findings"
)


# ============================================================
# 16. SAVE CONSISTENCY CHECKS
# ============================================================

checks_df = pd.DataFrame(
    consistency_checks
)

checks_df.to_csv(
    OUT / "step20_consistency_checks.csv",
    index=False,
    encoding="utf-8-sig"
)

passed_count = int(
    checks_df["passed"].sum()
)

failed_count = int(
    (~checks_df["passed"]).sum()
)

print("\nCONSISTENCY CHECK SUMMARY")

print(f"Total: {len(checks_df)}")
print(f"Passed: {passed_count}")
print(f"Failed: {failed_count}")

for _, row in checks_df.iterrows():

    status = (
        "PASS"
        if row["passed"]
        else "FAIL"
    )

    print(
        f"[{status}] {row['check']}: "
        f"{row['detail']}"
    )


# ============================================================
# 17. BUILD FINAL TEXT REPORT
# ============================================================

report = []


def section(title):

    report.append("=" * 75)
    report.append(title)
    report.append("=" * 75)


section(
    "STEP 20 - FINAL MODEL ASSESSMENT "
    "AND STATISTICAL ROBUSTNESS"
)

report.append(
    "UIT WIFI STABILITY RESEARCH - TV3"
)

report.append("Version 3.2 - timestamp-corrected Step 18/19 inputs")

report.append(
    f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
)

report.append(
    f"Project root: {ROOT}"
)

report.append("")


# ------------------------------------------------------------
# Dataset
# ------------------------------------------------------------

section("1. DATASET OVERVIEW")

report.extend([
    f"Sessions: {actual_sessions}",
    f"Locations: {actual_locations}",
    f"Total disconnect episodes: {actual_events}",
    f"Total Markov observations: {actual_observations}",
    "Nominal collection duration: 300 seconds per session",
    "Markov observations per session: 300",
    "SSID scope: UIT Public",
    "Observation unit for count analysis: one nominal five-minute session",
    "Interarrival unit: elapsed timestamp seconds (not sequence-index differences)",
    "",
    "The Markov dataset contains 300 observations per session, "
    "corresponding to 299 within-session transitions. "
    "The first-to-last timestamp span is approximately 299 seconds "
    "in an ordinary session.",
    f"Total valid observed exposure after excluding abnormal gaps: {format_number(actual_observed_exposure_seconds, 3)} seconds.",
    f"Total excluded abnormal observation-gap duration: {format_number(actual_excluded_observation_gap_seconds, 3)} seconds.",
    "",
])


# ------------------------------------------------------------
# Poisson
# ------------------------------------------------------------

section("2. POISSON MODEL")

report.extend([
    "Mean count per nominal five-minute session: 44.0667",
    "Sample variance of session counts: 394.6161",
    "Raw-count Fano factor: 8.954979",
    "Nominal rate (count / 5 minutes): 8.8133 events per minute",
    (
        "Aggregate rate using timestamp-validated exposure: "
        + format_number(
            actual_events / (actual_observed_exposure_seconds / 60.0)
            if pd.notna(actual_observed_exposure_seconds)
            and actual_observed_exposure_seconds > 0
            else np.nan,
            6,
        )
        + " events per observed exposure minute"
    ),
    "",
    "The raw-count variance is substantially larger than its mean. "
    "The Fano factor is descriptive; one session has shorter observed exposure "
    "because its 44.627-second timestamp gap is excluded.",
    "",
    "A single pooled homogeneous Poisson count model is therefore "
    "inadequate as a complete description of the observed counts.",
    "",
])


# ------------------------------------------------------------
# NB2
# ------------------------------------------------------------

section("3. NEGATIVE BINOMIAL MODEL")

report.extend([
    "Baseline NB2 AIC: 280.6913",
    "Baseline NB2 BIC: 283.4937",
    "Baseline NB2 alpha: 0.365006",
    "",
    "NB2 accounts for overdispersion through the quadratic variance:",
    "Var(Y) = mu + alpha * mu^2",
    "",
    "NB2 improves likelihood-based fit relative to the Poisson "
    "baseline. However, the NB2 goodness-of-fit tests were also "
    "rejected.",
    "",
    "NB2 should be presented as an overdispersion-aware alternative, "
    "not as a fully validated final process model.",
    "",
])


# ------------------------------------------------------------
# Regression and cross-validation
# ------------------------------------------------------------

section("4. MODEL PREDICTION - STEP 14 AND STEP 16")

report.append("Step 14 - NB2 regression model comparison:")
report.append(table_to_text(step14_df))
report.append("")

report.append("Step 14 - Likelihood ratio tests:")
report.append(table_to_text(step14_lrt_df))
report.append("")

report.append("Step 16 - LOLO common-fold comparison:")
report.append(table_to_text(step16_df))
report.append("")

report.extend([
    "The common-fold comparison evaluates candidate models using "
    "the same held-out location folds.",
    "",
    "NB2 Time + Crowd is a competitive predictive candidate. "
    "The environmental model does not demonstrate decisive "
    "predictive improvement.",
    "",
    "The environmental model also has limited observations for "
    "the Basement category, so its coefficients should be "
    "interpreted cautiously.",
    "",
    "The Step 14-16 regression and cross-validation outputs are carried "
    "forward from their existing analyses; this Step 20 update changes "
    "the Step 18/19 timestamp inputs and their interpretation, not those fits.",
    "",
])


# ------------------------------------------------------------
# Goodness of fit
# ------------------------------------------------------------

section("5. GOODNESS-OF-FIT VALIDATION")

report.append("Step 12 - Parametric bootstrap GOF:")
report.append(table_to_text(step12_df))
report.append("")

report.append("Step 15 - NB2 regression GOF:")
report.append(table_to_text(step15_df))
report.append("")

report.extend([
    "The goodness-of-fit diagnostics indicate remaining "
    "distributional limitations.",
    "",
    "The fact that NB2 accounts for overdispersion does not "
    "guarantee that its full probability distribution matches "
    "the observed data.",
    "",
])


# ------------------------------------------------------------
# Event-time validation
# ------------------------------------------------------------

section("6. EVENT-TIME VALIDATION")

report.append("Step 17 - Clustering summary (legacy result):")
report.append(table_to_text(data.get("step17_summary")))
report.append("")
report.append(
    "Important unit note: the legacy Step 17 interarrival_summary.csv "
    "was calculated from differences in start_seq. Those values are "
    "sequence gaps, not elapsed seconds, and are not used as timestamp "
    "interarrival times in this updated Step 20."
)
report.append("")

report.append("Step 18 - Timestamp-based exponential interarrival GOF:")
report.append(table_to_text(step18_df))
report.append("")
report.extend([
    "The current Step 18 uses elapsed timestamp seconds. It contains "
    f"{actual_valid_timestamp_interarrivals} valid interarrival intervals "
    f"and excludes {actual_excluded_interarrivals} interval crossing the "
    "abnormal observation gap.",
    (
        "Overall mean interarrival: "
        + format_number(get_first_value(step18_df, "overall_mean_interarrival_sec"))
        + " seconds; CV: "
        + format_number(get_first_value(step18_df, "overall_interarrival_cv"))
        + "; KS: "
        + format_number(get_first_value(step18_df, "ks_statistic"))
        + "; bootstrap p-value: "
        + format_number(get_first_value(step18_df, "bootstrap_p_value"))
        + "."
    ),
    "The pooled exponential fit is rejected at alpha = 0.05. This is "
    "an exploratory pooled interarrival diagnostic and does not, by itself, "
    "identify which mechanism causes the departure.",
    "",
    "Step 19 - Timestamp-based conditional uniformity and exposure:",
])

report.append(table_to_text(step19_df))
report.append("")
report.extend([
    "Conditional uniformity uses timestamp elapsed seconds on the "
    "concatenated observed-time axis, excluding abnormal gaps. "
    f"{eligible_count} sessions had sufficient observations; "
    f"{rejected_count} were rejected after Holm correction.",
    "",
    "The conditional-uniformity result does not establish independent "
    "increments and does not prove that the complete pooled process is "
    "homogeneous Poisson.",
    "",
])


# ------------------------------------------------------------
# Group comparisons
# ------------------------------------------------------------

section("7. MORNING-AFTERNOON AND LOCATION COMPARISON")

report.append("Morning vs Afternoon:")
report.append(table_to_text(step19_time_df))
report.append("")

report.append("Location rate test:")
report.append(table_to_text(step19_location_test_df))
report.append("")

report.extend([
    (
        "Timestamp exposure-adjusted mean rate: morning = "
        + format_number(get_first_value(step19_time_df, "morning_mean_rate"))
        + ", afternoon = "
        + format_number(get_first_value(step19_time_df, "afternoon_mean_rate"))
        + " events per observed exposure minute."
    ),
    (
        "Paired Wilcoxon signed-rank test: W = "
        + format_number(get_first_value(step19_time_df, "wilcoxon_statistic"), 3)
        + "; p = "
        + format_number(get_first_value(step19_time_df, "wilcoxon_p_value"))
        + "."
    ),
    "At alpha = 0.05, the morning-afternoon comparison is marginally "
    "significant in this timestamp-based analysis. Treat it as exploratory "
    "because it is based on only 15 paired locations.",
    "",
    "Location rate comparison (Kruskal-Wallis):",
    (
        "H = "
        + format_number(get_first_value(step19_location_test_df, "statistic"), 6)
        + "; p = "
        + format_number(get_first_value(step19_location_test_df, "p_value"))
        + "."
    ),
    "There is insufficient evidence of location-level rate differences. "
    "This is not proof that locations have identical rates; only two "
    "sessions were collected per location.",
    "",
])


# ------------------------------------------------------------
# Zero disconnect probability
# ------------------------------------------------------------

section("8. PROBABILITY OF ZERO DISCONNECTS")

report.append("Updated Step 9-10 probability comparison:")
report.append(table_to_text(step10_df))
report.append("")

report.append("Updated Step 9-10 bootstrap summary:")
report.append(table_to_text(bootstrap_df))
report.append("")

report.extend([
    "The three model estimates use different probability "
    "definitions and assumptions.",
    "",
    "Poisson: probability of zero events in a five-minute "
    "count model.",
    "",
    "NB2: probability of zero events under an overdispersed "
    "negative binomial count model.",
    "",
    "Markov: probability of remaining outside the Disconnected "
    "state throughout the 300-observation sequence.",
    "",
    "The unconditional Markov estimate uses the observed "
    "initial-state distribution. The conditional Markov estimate "
    "assumes the initial state is Connected.",
    "",
    "These values are complementary model-based estimates. "
    "They should not be interpreted as interchangeable "
    "empirical probabilities.",
    "",
    "For very small Markov survival probabilities, exact "
    "matrix-power calculations are preferred over ordinary "
    "Monte Carlo simulation with a finite number of trajectories.",
    "",
])


# ------------------------------------------------------------
# Markov transition audit
# ------------------------------------------------------------

section("9. MARKOV TRANSITION MATRIX AND TIMESTAMP AUDIT")

report.append("Step 10 transition matrix:")
report.append(table_to_text(step10_matrix_df))
report.append("")

report.append("Step 10 initial distribution:")
report.append(table_to_text(step10_initial_df))
report.append("")

report.extend([
    f"Maximum accepted timestamp gap: {MAX_ACCEPTED_GAP_SECONDS} seconds",
    f"Abnormal transitions identified: {actual_abnormal_gaps}",
    f"Valid transitions retained: {actual_valid_transitions}",
    "",
    "The timestamp audit identified one abnormal interval "
    "of approximately 44.627 seconds in session L08_PUB_MOR.",
    "",
    "The transition spanning this interval was excluded "
    "from Markov transition estimation.",
    "",
    "The original 300 observations in that session were retained. "
    "Only the invalid transition was excluded.",
    "",
    "This correction prevents the Markov estimator from treating "
    "a long observation gap as an ordinary one-second transition.",
    "",
])


# ------------------------------------------------------------
# Final model assessment
# ------------------------------------------------------------

section("10. FINAL MODEL ASSESSMENT")

report.extend([
    "1. Markov Chain: use to analyze transitions among Wi-Fi "
    "quality states and the probability of avoiding the "
    "Disconnected state over a fixed observation horizon.",
    "",
    "2. Poisson: retain as a baseline count model and "
    "theoretical reference.",
    "",
    "3. NB2: use as an overdispersion-aware alternative, "
    "while explicitly reporting its goodness-of-fit limitations.",
    "",
    "4. Conditional uniformity: report as a conditional "
    "timestamp-based event-time diagnostic; none of the 28 eligible "
    "sessions was rejected after Holm correction.",
    "",
    "5. Timestamp interarrival diagnostic: the pooled exponential "
    "fit is rejected; interpret this as evidence against the pooled "
    "exponential waiting-time model, not as proof of a specific alternative.",
    "",
    "6. Bootstrap: use session-level bootstrap to quantify "
    "uncertainty in model-based estimates.",
    "",
    "7. Exact Markov matrix power: use for Markov survival "
    "probabilities. Ordinary Monte Carlo with 100,000 simulations "
    "is insufficient to estimate probabilities around 10^-34.",
    "",
    "Do not conclude that the entire pooled dataset follows "
    "a homogeneous Poisson process.",
    "",
])


# ------------------------------------------------------------
# Limitations
# ------------------------------------------------------------

section("11. LIMITATIONS")

limitations = [

    "Only 30 sessions and 15 locations were observed.",

    "Only two sessions were collected per location.",

    "Each session contains 300 observations over a nominal "
    "five-minute collection window.",

    "The first-to-last timestamp span is approximately "
    "299 seconds for 300 observations.",

    "Some sessions have very few disconnect events.",

    "Location and environment comparisons have limited power.",

    "The Basement environment has very few observations.",

    "Conditional uniformity does not establish independent increments.",

    "The pooled timestamp-based exponential interarrival GOF is rejected; "
    "this diagnostic alone does not establish a complete alternative process model.",

    "Timestamp-based event-time analysis uses 1291 valid adjacent-event "
    "intervals and excludes one interval crossing the 44.627-second gap.",

    "Rejected goodness-of-fit tests indicate remaining "
    "model distributional limitations.",

    "One abnormal 44.627-second timestamp gap was identified "
    "in L08_PUB_MOR.",

    "The corresponding Markov transition was excluded from "
    "transition matrix estimation.",

    "Only 8969 of 8970 possible within-session transitions "
    "were retained after the timestamp-gap audit.",

    "The results represent UIT Public and should not be "
    "generalized to other SSIDs without additional data.",

    "Model-based probabilities depend on model assumptions "
    "and should not be interpreted as direct empirical frequencies.",

]

for item in limitations:
    report.append("- " + item)

report.append("")


# ------------------------------------------------------------
# Consistency checks
# ------------------------------------------------------------

section("12. DATA CONSISTENCY CHECKS")

for item in consistency_checks:

    status = (
        "PASS"
        if item["passed"]
        else "FAIL"
    )

    report.append(
        f"[{status}] {item['check']}: {item['detail']}"
    )

report.append("")

report.append(
    f"Total checks: {len(consistency_checks)}"
)

report.append(
    f"Passed checks: {passed_count}"
)

report.append(
    f"Failed checks: {failed_count}"
)

report.append("")


# ------------------------------------------------------------
# Source file status
# ------------------------------------------------------------

section("13. SOURCE FILE STATUS")

if missing:

    for key, path, reason in missing:

        report.append(
            f"[MISSING] {key}: {reason} - {path}"
        )

else:

    report.append(
        "All configured source files were found."
    )

report.append("")

if read_errors:

    for key, path, error in read_errors:

        report.append(
            f"[READ ERROR] {key}: {error} - {path}"
        )

else:

    report.append(
        "No source-file read errors."
    )

report.append("")


# ------------------------------------------------------------
# Final status
# ------------------------------------------------------------

section("14. FINAL STATUS")

if (
    failed_count == 0
    and len(missing) == 0
    and len(read_errors) == 0
):

    report.append(
        "All configured data integrity checks passed."
    )

    report.append(
        "All configured source files were loaded successfully."
    )

else:

    report.append(
        "Some data integrity checks or source-file checks failed."
    )

    report.append(
        "Inspect step20_consistency_checks.csv and "
        "step20_source_inventory.csv before finalizing."
    )

report.append("")
report.append("STEP 20 COMPLETED")


# ============================================================
# 18. SAVE FINAL REPORT
# ============================================================

report_text = "\n".join(report)

with open(
    OUT / "step20_final_summary.txt",
    "w",
    encoding="utf-8"
) as file:

    file.write(report_text)

print(
    "\n[SAVED] step20_final_summary.txt"
)


# ============================================================
# 19. SOURCE INVENTORY
# ============================================================

inventory = []

for key, path in SOURCES.items():

    inventory.append({

        "source_key": key,
        "file_path": str(path),
        "exists": path.exists(),
        "loaded": key in data,

        "rows": (
            len(data[key])
            if key in data
            else np.nan
        ),

        "columns": (
            " | ".join(
                data[key].columns.astype(str)
            )
            if key in data
            else ""
        ),

        "read_error": next(
            (
                error
                for error_key, _, error in read_errors
                if error_key == key
            ),
            ""
        )

    })


raw_inventory = [
    ("raw_disconnect_events", RAW_EVENT_FILE),
    ("raw_markov_internet", RAW_MARKOV_FILE),
    ("raw_poisson_5min", RAW_POISSON_FILE),
]

for key, path in raw_inventory:

    raw_df = {

        "raw_disconnect_events": raw_events,
        "raw_markov_internet": raw_markov,
        "raw_poisson_5min": raw_poisson,

    }.get(key)

    inventory.append({

        "source_key": key,
        "file_path": str(path),
        "exists": path.exists(),

        "loaded": (
            raw_df is not None
        ),

        "rows": (
            len(raw_df)
            if raw_df is not None
            else np.nan
        ),

        "columns": (
            " | ".join(
                raw_df.columns.astype(str)
            )
            if raw_df is not None
            else ""
        ),

        "read_error": ""

    })


pd.DataFrame(inventory).to_csv(
    OUT / "step20_source_inventory.csv",
    index=False,
    encoding="utf-8-sig"
)

print(
    "[SAVED] step20_source_inventory.csv"
)


# ============================================================
# 20. FINAL CONSISTENCY CHECK OUTPUT
# ============================================================

checks_df = pd.DataFrame(
    consistency_checks
)

checks_df.to_csv(
    OUT / "step20_consistency_checks.csv",
    index=False,
    encoding="utf-8-sig"
)

print(
    "[SAVED] step20_consistency_checks.csv"
)


# ============================================================
# 21. CSV HEADER AUDIT
# ============================================================

headers_ok = audit_csv_headers()


# ============================================================
# 22. COMPLETION
# ============================================================

print("\n" + "=" * 75)
print("STEP 20 COMPLETED - VERSION 3.2 TIMESTAMP-CORRECTED")
print("=" * 75)

print(f"\nOutput directory:\n{OUT}")

print("\nGenerated files:")

for path in sorted(OUT.glob("*")):
    print(f" - {path.name}")

print("\nSOURCE STATUS")

print("Missing source files:", len(missing))
print("Source read errors:", len(read_errors))

print(
    "CSV header audit:",
    "PASSED" if headers_ok else "FAILED"
)

print("\nDATA CONSISTENCY")

print(f"Passed: {passed_count}")
print(f"Failed: {failed_count}")

print("\nFINAL INTERPRETATION")

print(
    "The pooled homogeneous Poisson model is inadequate "
    "due to between-session overdispersion."
)

print(
    "NB2 is an overdispersion-aware alternative but retains "
    "goodness-of-fit limitations."
)

print(
    "Conditional event-time uniformity was not rejected "
    "in sessions with sufficient observations."
)

print(
    "The Markov model excludes the one abnormal timestamp "
    "transition identified in L08_PUB_MOR."
)

print(
    "The updated Markov model retains 8969 valid transitions."
)

if (
    missing
    or read_errors
    or not headers_ok
    or failed_count > 0
):

    print(
        "\n[WARNING] Inspect failed checks and source inventory."
    )

else:

    print(
        "\n[OK] All configured sources loaded, "
        "data checks passed, and CSV headers audited."
    )

print("\n" + "=" * 75)
print("END OF STEP 20")
print("=" * 75)
