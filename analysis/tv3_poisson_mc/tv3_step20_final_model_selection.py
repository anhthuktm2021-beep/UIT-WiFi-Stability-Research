
from pathlib import Path
import pandas as pd
import numpy as np
from datetime import datetime

# ============================================================
# STEP 20 - FINAL MODEL ASSESSMENT & STATISTICAL ROBUSTNESS
# UIT WIFI STABILITY RESEARCH - TV3
#
# VERSION 3.0
#
# Improvements:
# 1. Actual data integrity validation
# 2. Updated Step 9-10 probability results
# 3. Markov timestamp-gap audit integration
# 4. Validate 8969 retained transitions
# 5. Validate 300 observations per session
# 6. Validate 30 sessions and 15 locations
# 7. Validate 1322 disconnect episodes
# 8. LOLO common-fold comparison
# 9. Source-specific column prefixes
# 10. Duplicate CSV header protection
# 11. Comprehensive final statistical report
# 12. No misleading Monte Carlo interpretation
# ============================================================


# ============================================================
# 0. CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"

OUT = RESULTS / "tv3_step20_final_model_selection"
OUT.mkdir(parents=True, exist_ok=True)

PROCESSED = ROOT / "data" / "processed"

RANDOM_SEED = 42
ALPHA = 0.05

EXPECTED_SESSIONS = 30
EXPECTED_LOCATIONS = 15
EXPECTED_EVENTS = 1322
EXPECTED_OBSERVATIONS = 9000
EXPECTED_OBSERVATIONS_PER_SESSION = 300
EXPECTED_ABNORMAL_GAPS = 1
EXPECTED_VALID_TRANSITIONS = 8969

MAX_ACCEPTED_GAP_SECONDS = 1.5


# ============================================================
# 1. SOURCE FILES
# ============================================================

SOURCES = {

    # --------------------------------------------------------
    # Steps 1-12
    # --------------------------------------------------------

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

    # --------------------------------------------------------
    # Step 10 - Markov audit files
    # --------------------------------------------------------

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

    # --------------------------------------------------------
    # Step 13
    # --------------------------------------------------------

    "step13_summary":
        RESULTS / "tv3_step13_heterogeneity" /
        "overall_summary.csv",

    "step13_location":
        RESULTS / "tv3_step13_heterogeneity" /
        "by_location.csv",

    # --------------------------------------------------------
    # Step 14
    # --------------------------------------------------------

    "step14_comparison":
        RESULTS / "tv3_step14_nb_regression" /
        "nb_regression_model_comparison.csv",

    "step14_lrt":
        RESULTS / "tv3_step14_nb_regression" /
        "nb_regression_likelihood_ratio_tests.csv",

    # --------------------------------------------------------
    # Step 15
    # --------------------------------------------------------

    "step15_gof":
        RESULTS / "tv3_step15_nb_regression_gof" /
        "nb_regression_gof_summary.csv",

    # --------------------------------------------------------
    # Step 16
    # --------------------------------------------------------

    "step16_cv":
        RESULTS / "tv3_step16_lolo_cv" /
        "step16_cv_model_summary.csv",

    "step16_common_cv":
        RESULTS / "tv3_step16_lolo_cv" /
        "step16_cv_common_fold_comparison.csv",

    # --------------------------------------------------------
    # Step 17
    # --------------------------------------------------------

    "step17_summary":
        RESULTS / "tv3_step17_clustering" /
        "clustering_overall_summary.csv",

    "step17_interarrival":
        RESULTS / "tv3_step17_clustering" /
        "interarrival_summary.csv",

    "step17_session":
        RESULTS / "tv3_step17_clustering" /
        "clustering_by_session.csv",

    # --------------------------------------------------------
    # Step 18
    # --------------------------------------------------------

    "step18_overall":
        RESULTS / "tv3_step18_exponential_gof" /
        "exponential_gof_overall.csv",

    "step18_session":
        RESULTS / "tv3_step18_exponential_gof" /
        "exponential_gof_by_session.csv",

    # --------------------------------------------------------
    # Step 19
    # --------------------------------------------------------

    "step19_overall":
        RESULTS / "tv3_step19_stratified_poisson" /
        "step19_overall_summary.csv",

    "step19_session":
        RESULTS / "tv3_step19_stratified_poisson" /
        "step19_by_session.csv",

    "step19_location":
        RESULTS / "tv3_step19_stratified_poisson" /
        "step19_by_location.csv",

    "step19_time":
        RESULTS / "tv3_step19_stratified_poisson" /
        "step19_time_comparison.csv",

    "step19_location_test":
        RESULTS / "tv3_step19_stratified_poisson" /
        "step19_location_rate_test.csv",

    "step19_heterogeneity":
        RESULTS / "tv3_step19_stratified_poisson" /
        "step19_between_session_heterogeneity.csv",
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
# 3. LOAD SOURCE FILES
# ============================================================

data = {}

missing = []
read_errors = []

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

        if df.empty:

            print(
                f"[WARNING] {key}: source file is empty"
            )

        else:

            print(
                f"[OK] {key}: {len(df)} rows"
            )

        data[key] = df

    except Exception as exc:

        read_errors.append(
            (key, str(path), str(exc))
        )

        print(
            f"[ERROR] {key}: {exc}"
        )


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


def save_combined(keys, output_name):

    frames = []

    for key in keys:

        if key not in data:
            continue

        df = data[key].copy()

        df.columns = make_unique_columns(
            df.columns
        )

        rename_map = {
            col: f"{key}__{col}"
            for col in df.columns
        }

        df = df.rename(
            columns=rename_map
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


def first_numeric(df, candidates):

    col = find_column(
        df,
        candidates
    )

    if col is None:
        return np.nan

    values = pd.to_numeric(
        df[col],
        errors="coerce"
    ).dropna()

    if len(values):
        return float(values.iloc[0])

    return np.nan


def table_to_text(df, max_rows=30):

    if df is None or df.empty:
        return "No source table available."

    return df.head(max_rows).to_string(
        index=False
    )


def format_number(value, digits=6):

    try:

        if pd.isna(value):
            return "N/A"

        return f"{float(value):.{digits}g}"

    except Exception:

        return str(value)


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
                x.lower()
                for x in header
            ]

            duplicates = sorted({
                x for x in normalized
                if normalized.count(x) > 1
            })

            if duplicates:

                all_ok = False

                print(
                    f"[ERROR] {path.name}: "
                    f"duplicate columns {duplicates}"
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
# 5. MODEL COMPARISON
# ============================================================

print("\n" + "=" * 75)
print("5. MODEL COMPARISON")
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
# 6. MODEL VALIDATION
# ============================================================

print("\n" + "=" * 75)
print("6. MODEL VALIDATION")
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
        "step10_markov_matrix",
        "step10_markov_counts",
        "step10_initial_distribution",
        "step10_excluded_transitions",
    ],
    "step20_model_validation.csv"
)


# ============================================================
# 7. PROBABILITY COMPARISON
# ============================================================

print("\n" + "=" * 75)
print("7. PROBABILITY COMPARISON")
print("=" * 75)

probability = save_combined(
    [
        "step10_probability",
        "step9_probability_bootstrap",
    ],
    "step20_probability_comparison.csv"
)


# ============================================================
# 8. HETEROGENEITY
# ============================================================

print("\n" + "=" * 75)
print("8. HETEROGENEITY")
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
# 9. KEY FINDINGS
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
        "finding": "Exponential interarrival GOF",
        "value": "Rejected in pooled analysis",
        "interpretation":
            "Exploratory fixed-window interarrival diagnostic."
    },

    {
        "category": "Step 19",
        "finding": "Conditional uniformity",
        "value": "0/28 rejected",
        "interpretation":
            "No eligible session rejected after Holm correction."
    },

    {
        "category": "Step 19",
        "finding": "Morning vs Afternoon",
        "value": "p = 0.055359",
        "interpretation":
            "Not statistically significant at 5%."
    },

    {
        "category": "Step 19",
        "finding": "Location comparison",
        "value": "p = 0.786657",
        "interpretation":
            "Insufficient evidence of location-level rate differences."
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
# 10. RETRIEVE IMPORTANT SOURCE TABLES
# ============================================================

step16_df = data.get(
    "step16_common_cv"
)

step19_df = data.get(
    "step19_overall"
)

step19_time_df = data.get(
    "step19_time"
)

step19_location_test_df = data.get(
    "step19_location_test"
)

step10_df = data.get(
    "step10_probability"
)

step12_df = data.get(
    "step12_gof"
)

step15_df = data.get(
    "step15_gof"
)

step18_df = data.get(
    "step18_overall"
)

step14_df = data.get(
    "step14_comparison"
)

step14_lrt_df = data.get(
    "step14_lrt"
)

step10_matrix_df = data.get(
    "step10_markov_matrix"
)

step10_initial_df = data.get(
    "step10_initial_distribution"
)

step10_excluded_df = data.get(
    "step10_excluded_transitions"
)


# ============================================================
# 11. ACTUAL DATA CONSISTENCY CHECKS
# ============================================================

print("\n" + "=" * 75)
print("11. ACTUAL DATA CONSISTENCY CHECKS")
print("=" * 75)

consistency_checks = []


def add_check(name, passed, detail):

    consistency_checks.append({

        "check": name,

        "passed": bool(passed),

        "detail": str(detail)
    })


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
# 11.2 Load and validate raw data
# ------------------------------------------------------------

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

        missing_markov_columns = [
            col for col in required_markov_columns
            if col not in raw_markov.columns
        ]

        add_check(
            "Markov raw data required columns",
            len(missing_markov_columns) == 0,
            f"Missing columns: {missing_markov_columns}"
        )

        required_event_columns = [
            "session_id",
            "start_seq",
        ]

        missing_event_columns = [
            col for col in required_event_columns
            if col not in raw_events.columns
        ]

        add_check(
            "Event raw data required columns",
            len(missing_event_columns) == 0,
            f"Missing columns: {missing_event_columns}"
        )

        required_poisson_columns = [
            "session_id",
            "disconnect_events",
        ]

        missing_poisson_columns = [
            col for col in required_poisson_columns
            if col not in raw_poisson.columns
        ]

        add_check(
            "Poisson raw data required columns",
            len(missing_poisson_columns) == 0,
            f"Missing columns: {missing_poisson_columns}"
        )

        if (
            len(missing_markov_columns) == 0
            and len(missing_event_columns) == 0
            and len(missing_poisson_columns) == 0
        ):

            # ------------------------------------------------
            # Filter Internet target
            # ------------------------------------------------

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

            # ------------------------------------------------
            # Actual dataset counts
            # ------------------------------------------------

            actual_sessions = (
                raw_markov["session_id"].nunique()
            )

            actual_locations = (
                raw_markov["location_id"].nunique()
            )

            actual_events = len(raw_events)

            actual_observations = len(raw_markov)

            event_sessions = set(
                raw_events["session_id"]
                .dropna()
                .astype(str)
                .unique()
            )

            markov_sessions = set(
                raw_markov["session_id"]
                .dropna()
                .astype(str)
                .unique()
            )

            poisson_sessions = set(
                raw_poisson["session_id"]
                .dropna()
                .astype(str)
                .unique()
            )

            # ------------------------------------------------
            # Check session count
            # ------------------------------------------------

            add_check(
                "Expected session count",
                actual_sessions == EXPECTED_SESSIONS,
                (
                    f"Actual: {actual_sessions}; "
                    f"expected: {EXPECTED_SESSIONS}"
                )
            )

            # ------------------------------------------------
            # Check location count
            # ------------------------------------------------

            add_check(
                "Expected location count",
                actual_locations == EXPECTED_LOCATIONS,
                (
                    f"Actual: {actual_locations}; "
                    f"expected: {EXPECTED_LOCATIONS}"
                )
            )

            # ------------------------------------------------
            # Check disconnect episodes
            # ------------------------------------------------

            add_check(
                "Expected disconnect episode count",
                actual_events == EXPECTED_EVENTS,
                (
                    f"Actual: {actual_events}; "
                    f"expected: {EXPECTED_EVENTS}"
                )
            )

            # ------------------------------------------------
            # Check total observations
            # ------------------------------------------------

            add_check(
                "Expected Markov observation count",
                actual_observations == EXPECTED_OBSERVATIONS,
                (
                    f"Actual: {actual_observations}; "
                    f"expected: {EXPECTED_OBSERVATIONS}"
                )
            )

            # ------------------------------------------------
            # Check session IDs
            # ------------------------------------------------

            add_check(
                "Event and Markov session IDs match",
                event_sessions == markov_sessions,
                (
                    f"Event-only: "
                    f"{sorted(event_sessions - markov_sessions)}; "
                    f"Markov-only: "
                    f"{sorted(markov_sessions - event_sessions)}"
                )
            )

            add_check(
                "Poisson and Markov session IDs match",
                poisson_sessions == markov_sessions,
                (
                    f"Poisson-only: "
                    f"{sorted(poisson_sessions - markov_sessions)}; "
                    f"Markov-only: "
                    f"{sorted(markov_sessions - poisson_sessions)}"
                )
            )

            # ------------------------------------------------
            # Check 300 observations per session
            # ------------------------------------------------

            session_audit = (
                raw_markov.groupby("session_id")
                .agg(
                    observations=(
                        "timestamp",
                        "size"
                    ),
                    unique_timestamps=(
                        "timestamp",
                        "nunique"
                    ),
                    location_count=(
                        "location_id",
                        "nunique"
                    )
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

            # ------------------------------------------------
            # Check unique timestamps
            # ------------------------------------------------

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

            # ------------------------------------------------
            # Check one location per session
            # ------------------------------------------------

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

            # ------------------------------------------------
            # Timestamp gap audit
            # ------------------------------------------------

            raw_markov = raw_markov.sort_values(
                [
                    "session_id",
                    "timestamp",
                ]
            ).copy()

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

            # ------------------------------------------------
            # Compare abnormal transitions with Step 10 output
            # ------------------------------------------------

            if "step10_excluded_transitions" in data:

                excluded = data[
                    "step10_excluded_transitions"
                ].copy()

                add_check(
                    "Step 10 excluded-transition count matches raw audit",
                    len(excluded) == actual_abnormal_gaps,
                    (
                        f"Step 10 file: {len(excluded)}; "
                        f"raw audit: {actual_abnormal_gaps}"
                    )
                )

                # Compare session IDs if available
                excluded_session_col = find_column(
                    excluded,
                    ["session_id"]
                )

                if excluded_session_col is not None:

                    excluded_sessions = set(
                        excluded[excluded_session_col]
                        .dropna()
                        .astype(str)
                    )

                    raw_abnormal_sessions = set(
                        abnormal_transitions["session_id"]
                        .dropna()
                        .astype(str)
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
                    "Step 10 excluded-transition file not loaded."
                )

            # ------------------------------------------------
            # Print audit
            # ------------------------------------------------

            print("\nACTUAL DATA AUDIT")

            print(
                f"Sessions: {actual_sessions}"
            )

            print(
                f"Locations: {actual_locations}"
            )

            print(
                f"Disconnect episodes: {actual_events}"
            )

            print(
                f"Markov observations: {actual_observations}"
            )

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

                display_cols = [
                    "session_id",
                    "timestamp",
                    "gap_sec",
                    "status",
                ]

                print(
                    abnormal_transitions[
                        display_cols
                    ].to_string(index=False)
                )

            else:

                print("No abnormal transitions found.")

            # ------------------------------------------------
            # Save raw timestamp audit
            # ------------------------------------------------

            raw_audit_output = (
                OUT / "step20_raw_session_audit.csv"
            )

            session_audit.to_csv(
                raw_audit_output,
                index=False,
                encoding="utf-8-sig"
            )

            abnormal_output = (
                OUT / "step20_raw_abnormal_transitions.csv"
            )

            abnormal_transitions.to_csv(
                abnormal_output,
                index=False,
                encoding="utf-8-sig"
            )

            print(
                "\n[SAVED] step20_raw_session_audit.csv"
            )

            print(
                "[SAVED] step20_raw_abnormal_transitions.csv"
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
# 12. STEP 10 RESULT VALIDATION
# ============================================================

print("\n" + "=" * 75)
print("12. STEP 10 RESULT VALIDATION")
print("=" * 75)


# ------------------------------------------------------------
# 12.1 Check Markov transition matrix
# ------------------------------------------------------------

if (
    step10_matrix_df is not None
    and not step10_matrix_df.empty
):

    numeric_matrix = step10_matrix_df.copy()

    # The first column is normally the state name.
    # All remaining columns should contain transition probabilities.

    if numeric_matrix.shape[1] >= 5:

        matrix_values = numeric_matrix.iloc[:, 1:]

        matrix_values = matrix_values.apply(
            pd.to_numeric,
            errors="coerce"
        )

        matrix_finite = bool(
            np.isfinite(
                matrix_values.to_numpy(dtype=float)
            ).all()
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
            "All transition probability entries must be finite."
        )

        add_check(
            "Markov matrix probabilities nonnegative",
            matrix_nonnegative,
            "All transition probabilities must be >= 0."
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
            (
                f"Unexpected matrix shape: "
                f"{numeric_matrix.shape}"
            )
        )

else:

    add_check(
        "Markov transition matrix available",
        False,
        "Step 10 matrix source unavailable."
    )


# ------------------------------------------------------------
# 12.2 Check initial distribution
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
# 12.3 Check Step 10 probability output
# ------------------------------------------------------------

if (
    step10_df is not None
    and not step10_df.empty
):

    add_check(
        "Step 10 probability comparison available",
        True,
        f"{len(step10_df)} rows loaded."
    )

else:

    add_check(
        "Step 10 probability comparison available",
        False,
        "Step 10 probability comparison source unavailable."
    )


# ------------------------------------------------------------
# 12.4 Check bootstrap output
# ------------------------------------------------------------

bootstrap_df = data.get(
    "step9_probability_bootstrap"
)

if (
    bootstrap_df is not None
    and not bootstrap_df.empty
):

    add_check(
        "Step 9 bootstrap summary available",
        True,
        f"{len(bootstrap_df)} rows loaded."
    )

else:

    add_check(
        "Step 9 bootstrap summary available",
        False,
        "Step 9 bootstrap summary unavailable."
    )


# ============================================================
# 13. LOLO COMMON-FOLD VALIDATION
# ============================================================

print("\n" + "=" * 75)
print("13. LOLO COMMON-FOLD VALIDATION")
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
            (
                f"Found {len(models)} models: "
                f"{models}"
            )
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
        "Common-fold comparison file unavailable."
    )


# ============================================================
# 14. SAVE CONSISTENCY CHECKS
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

print(
    f"Passed: {passed_count}"
)

print(
    f"Failed: {failed_count}"
)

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
# 15. BUILD FINAL TEXT REPORT
# ============================================================

report = []


def section(title):

    report.append("=" * 75)
    report.append(title)
    report.append("=" * 75)


# ------------------------------------------------------------
# Header
# ------------------------------------------------------------

section(
    "STEP 20 - FINAL MODEL ASSESSMENT "
    "AND STATISTICAL ROBUSTNESS"
)

report.append(
    "UIT WIFI STABILITY RESEARCH - TV3"
)

report.append(
    "Version 3.0"
)

report.append("")

report.append(
    f"Generated: "
    f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
)

report.append(
    f"Project root: {ROOT}"
)

report.append("")


# ------------------------------------------------------------
# 1. Dataset
# ------------------------------------------------------------

section("1. DATASET OVERVIEW")

report.append(
    f"Sessions: {actual_sessions}"
)

report.append(
    f"Locations: {actual_locations}"
)

report.append(
    f"Total disconnect episodes: {actual_events}"
)

report.append(
    f"Total Markov observations: {actual_observations}"
)

report.append(
    "Nominal collection duration: 300 seconds per session"
)

report.append(
    "Markov observations per session: 300"
)

report.append(
    "SSID scope: UIT Public"
)

report.append(
    "Observation unit for count analysis: one five-minute session"
)

report.append("")

report.append(
    "The Markov dataset contains 300 observations per session, "
    "corresponding to 299 within-session transitions. "
    "The first-to-last timestamp span is approximately 299 seconds."
)

report.append("")


# ------------------------------------------------------------
# 2. Poisson
# ------------------------------------------------------------

section("2. POISSON MODEL")

report.append(
    "Mean count per five-minute session: 44.0667"
)

report.append(
    "Sample variance: 394.6161"
)

report.append(
    "Fano factor: 8.954979"
)

report.append(
    "Mean event rate: approximately 8.8133 events per minute"
)

report.append("")

report.append(
    "Interpretation: The observed variance is substantially "
    "larger than the mean. This indicates strong overdispersion "
    "in the pooled five-minute session counts."
)

report.append(
    "A single pooled homogeneous Poisson count model is "
    "therefore inadequate as a complete description of "
    "the observed session-level counts."
)

report.append("")


# ------------------------------------------------------------
# 3. NB2
# ------------------------------------------------------------

section("3. NEGATIVE BINOMIAL MODEL")

report.append(
    "Baseline NB2 AIC: 280.6913"
)

report.append(
    "Baseline NB2 BIC: 283.4937"
)

report.append(
    "Baseline NB2 alpha: 0.365006"
)

report.append("")

report.append(
    "Interpretation: NB2 accounts for overdispersion through "
    "the quadratic variance structure:"
)

report.append(
    "Var(Y) = mu + alpha * mu^2"
)

report.append("")

report.append(
    "NB2 improves likelihood-based fit relative to the "
    "Poisson baseline. However, the NB2 goodness-of-fit "
    "tests were also rejected."
)

report.append(
    "NB2 should therefore be presented as an overdispersion-aware "
    "alternative model, not as a fully validated final process model."
)

report.append("")


# ------------------------------------------------------------
# 4. Regression and cross-validation
# ------------------------------------------------------------

section(
    "4. MODEL PREDICTION - STEP 14 AND STEP 16"
)

report.append(
    "Step 14 - NB2 regression model comparison:"
)

report.append(
    table_to_text(step14_df)
)

report.append("")

report.append(
    "Step 14 - Likelihood ratio tests:"
)

report.append(
    table_to_text(step14_lrt_df)
)

report.append("")

report.append(
    "Step 16 - LOLO common-fold comparison:"
)

report.append(
    table_to_text(step16_df)
)

report.append("")

report.append(
    "Interpretation: The common-fold comparison evaluates "
    "the candidate models using the same held-out location folds."
)

report.append(
    "NB2 Time + Crowd is a competitive predictive candidate. "
    "The environmental model does not demonstrate decisive "
    "predictive improvement."
)

report.append(
    "The environmental model also has a limited sample for "
    "the Basement category, so its coefficients should be "
    "interpreted cautiously."
)

report.append("")


# ------------------------------------------------------------
# 5. Goodness of fit
# ------------------------------------------------------------

section("5. GOODNESS-OF-FIT VALIDATION")

report.append(
    "Step 12 - Poisson/NB2 parametric bootstrap GOF:"
)

report.append(
    table_to_text(step12_df)
)

report.append("")

report.append(
    "Step 15 - NB2 regression GOF:"
)

report.append(
    table_to_text(step15_df)
)

report.append("")

report.append(
    "Interpretation: The goodness-of-fit diagnostics "
    "indicate remaining distributional limitations."
)

report.append(
    "The fact that NB2 accounts for overdispersion does not "
    "guarantee that its full probability distribution matches "
    "the observed data."
)

report.append("")


# ------------------------------------------------------------
# 6. Event-time validation
# ------------------------------------------------------------

section("6. EVENT-TIME VALIDATION")

report.append(
    "Step 17 - Clustering summary:"
)

report.append(
    table_to_text(data.get("step17_summary"))
)

report.append("")

report.append(
    "Step 18 - Exponential interarrival GOF:"
)

report.append(
    table_to_text(step18_df)
)

report.append("")

report.append(
    "Step 18 is an exploratory diagnostic. The observation "
    "window is fixed at 300 seconds, boundary intervals are "
    "excluded, and pooled event rates may be heterogeneous."
)

report.append("")

report.append(
    "Step 19 - Conditional uniformity:"
)

report.append(
    table_to_text(step19_df)
)

report.append("")

report.append(
    "Interpretation: No conditional uniformity test was rejected "
    "after Holm correction among the 28 sessions with sufficient "
    "observations."
)

report.append(
    "This result does not establish independent increments "
    "and does not prove that the complete pooled process "
    "is homogeneous Poisson."
)

report.append("")


# ------------------------------------------------------------
# 7. Group comparisons
# ------------------------------------------------------------

section(
    "7. MORNING-AFTERNOON AND LOCATION COMPARISON"
)

report.append(
    "Morning vs Afternoon:"
)

report.append(
    table_to_text(step19_time_df)
)

report.append("")

report.append(
    "Location rate test:"
)

report.append(
    table_to_text(step19_location_test_df)
)

report.append("")

report.append(
    "Interpretation: Neither comparison reached statistical "
    "significance at the 5% level."
)

report.append(
    "However, failure to reject the null hypothesis is not "
    "proof that the groups have identical event rates."
)

report.append(
    "The tests have limited power because there are only "
    "two sessions per location and the group sizes are unbalanced."
)

report.append("")


# ------------------------------------------------------------
# 8. Probability of zero disconnects
# ------------------------------------------------------------

section("8. PROBABILITY OF ZERO DISCONNECTS")

report.append(
    "Updated Step 9-10 probability comparison:"
)

report.append(
    table_to_text(step10_df)
)

report.append("")

report.append(
    "Updated Step 9-10 bootstrap summary:"
)

report.append(
    table_to_text(bootstrap_df)
)

report.append("")

report.append(
    "The three model estimates use different probability "
    "definitions and assumptions."
)

report.append("")

report.append(
    "Poisson: probability of zero events in a five-minute "
    "count model."
)

report.append(
    "NB2: probability of zero events under an overdispersed "
    "negative binomial count model."
)

report.append(
    "Markov: probability of remaining outside the Disconnected "
    "state throughout the 300-observation sequence."
)

report.append("")

report.append(
    "The unconditional Markov estimate uses the observed "
    "initial-state distribution. The conditional Markov estimate "
    "assumes the initial state is Connected."
)

report.append("")

report.append(
    "These values are complementary model-based estimates. "
    "They should not be interpreted as interchangeable "
    "empirical probabilities."
)

report.append("")

report.append(
    "For very small Markov survival probabilities, exact "
    "matrix-power calculations are preferred over ordinary "
    "Monte Carlo simulation with a finite number of trajectories."
)

report.append("")


# ------------------------------------------------------------
# 9. Markov transition audit
# ------------------------------------------------------------

section("9. MARKOV TRANSITION MATRIX AND TIMESTAMP AUDIT")

report.append(
    "Step 10 transition matrix:"
)

report.append(
    table_to_text(step10_matrix_df)
)

report.append("")

report.append(
    "Step 10 initial distribution:"
)

report.append(
    table_to_text(step10_initial_df)
)

report.append("")

report.append(
    f"Maximum accepted timestamp gap: "
    f"{MAX_ACCEPTED_GAP_SECONDS} seconds"
)

report.append(
    f"Abnormal transitions identified: {actual_abnormal_gaps}"
)

report.append(
    f"Valid transitions retained: {actual_valid_transitions}"
)

report.append("")

report.append(
    "The timestamp audit identified one abnormal interval "
    "of approximately 44.627 seconds in session L08_PUB_MOR."
)

report.append(
    "The transition spanning this interval was excluded "
    "from Markov transition estimation."
)

report.append(
    "The original 300 observations in that session were retained. "
    "Only the invalid transition was excluded."
)

report.append("")

report.append(
    "This correction prevents the Markov estimator from "
    "treating a long observation gap as an ordinary one-second "
    "state transition."
)

report.append("")


# ------------------------------------------------------------
# 10. Final model assessment
# ------------------------------------------------------------

section("10. FINAL MODEL ASSESSMENT")

report.append(
    "Recommended interpretation:"
)

report.append("")

report.append(
    "1. Markov Chain: use to analyze transitions among "
    "Wi-Fi quality states and the probability of avoiding "
    "the Disconnected state over a fixed observation horizon."
)

report.append("")

report.append(
    "2. Poisson: retain as a baseline count model and "
    "theoretical reference."
)

report.append("")

report.append(
    "3. NB2: use as an overdispersion-aware alternative, "
    "while explicitly reporting its goodness-of-fit limitations."
)

report.append("")

report.append(
    "4. Conditional uniformity: report as a conditional "
    "event-time diagnostic that was not rejected in eligible sessions."
)

report.append("")

report.append(
    "5. Bootstrap: use session-level bootstrap to quantify "
    "uncertainty in the model-based estimates."
)

report.append("")

report.append(
    "6. Exact Markov matrix power: use for the Markov survival "
    "probability. Ordinary Monte Carlo with 100,000 simulations "
    "is insufficient to estimate probabilities around 10^-34."
)

report.append("")

report.append(
    "Do not conclude that the entire pooled dataset follows "
    "a homogeneous Poisson process."
)

report.append("")


# ------------------------------------------------------------
# 11. Limitations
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

    report.append(
        "- " + item
    )

report.append("")


# ------------------------------------------------------------
# 12. Data consistency checks
# ------------------------------------------------------------

section("12. DATA CONSISTENCY CHECKS")

for item in consistency_checks:

    status = (
        "PASS"
        if item["passed"]
        else "FAIL"
    )

    report.append(
        f"[{status}] "
        f"{item['check']}: "
        f"{item['detail']}"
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
# 13. Source file status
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
        "step20_source_inventory.csv before finalizing the analysis."
    )

report.append("")

report.append(
    "STEP 20 COMPLETED"
)


# ============================================================
# 16. SAVE FINAL REPORT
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
# 17. SOURCE INVENTORY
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


# Add raw processed data inventory

raw_inventory = [
    (
        "raw_disconnect_events",
        RAW_EVENT_FILE
    ),
    (
        "raw_markov_internet",
        RAW_MARKOV_FILE
    ),
    (
        "raw_poisson_5min",
        RAW_POISSON_FILE
    ),
]

for key, path in raw_inventory:

    inventory.append({

        "source_key": key,

        "file_path": str(path),

        "exists": path.exists(),

        "loaded": (
            path.exists()
            and raw_files_exist
        ),

        "rows": (
            len(raw_events)
            if key == "raw_disconnect_events"
            and raw_events is not None
            else (
                len(raw_markov)
                if key == "raw_markov_internet"
                and raw_markov is not None
                else (
                    len(raw_poisson)
                    if key == "raw_poisson_5min"
                    and raw_poisson is not None
                    else np.nan
                )
            )
        ),

        "columns": "",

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
# 18. SAVE CONSISTENCY CHECK OUTPUT
# ============================================================

pd.DataFrame(
    consistency_checks
).to_csv(
    OUT / "step20_consistency_checks.csv",
    index=False,
    encoding="utf-8-sig"
)

print(
    "[SAVED] step20_consistency_checks.csv"
)


# ============================================================
# 19. CSV HEADER AUDIT
# ============================================================

headers_ok = audit_csv_headers()


# ============================================================
# 20. COMPLETION
# ============================================================

print("\n" + "=" * 75)
print("STEP 20 COMPLETED - VERSION 3.0")
print("=" * 75)

print(
    f"\nOutput directory:\n{OUT}"
)

print("\nGenerated files:")

for path in sorted(OUT.glob("*")):

    print(
        f" - {path.name}"
    )

print("\nSOURCE STATUS")

print(
    "Missing source files:",
    len(missing)
)

print(
    "Source read errors:",
    len(read_errors)
)

print(
    "CSV header audit:",
    "PASSED" if headers_ok else "FAILED"
)

print("\nDATA CONSISTENCY")

print(
    f"Passed: {passed_count}"
)

print(
    f"Failed: {failed_count}"
)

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
        "\n[WARNING] Inspect all failed checks and source inventory."
    )

else:

    print(
        "\n[OK] All configured sources loaded, "
        "data checks passed, and CSV headers audited."
    )

print("\n" + "=" * 75)
print("END OF STEP 20")
print("=" * 75)
