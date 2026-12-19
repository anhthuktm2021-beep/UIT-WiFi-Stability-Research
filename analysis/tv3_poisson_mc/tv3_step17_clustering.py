
from pathlib import Path
import warnings

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats


# ============================================================
# STEP 17 - POISSON CLUSTERING ANALYSIS
# UIT WIFI STABILITY RESEARCH - TV3
# ============================================================

ROOT = Path(__file__).resolve().parents[1]

EVENT_FILE = ROOT / "data" / "processed" / "wifi_disconnect_events.csv"
MARKOV_FILE = ROOT / "data" / "processed" / "wifi_markov_internet.csv"

OUTPUT_DIR = ROOT / "results" / "tv3_step17_clustering"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

SESSION_DURATION = 300       # 5 minutes
BIN_SIZE = 30                # 30-second bins
N_BINS = SESSION_DURATION // BIN_SIZE
MAX_ACF_LAG = 10


# ============================================================
# 1. RUNS TEST
# ============================================================

def runs_test(binary):
    """
    Wald-Wolfowitz runs test.

    Returns:
        observed_runs
        expected_runs
        runs_difference
        z_score
        p_value

    Interpretation:
        difference < 0: fewer runs than expected,
                         suggesting adjacent events / clustering.

        difference > 0: more runs than expected,
                         suggesting separation / regularity.

        p_value < 0.05: sequence differs from random ordering.
        The sign of difference is needed to interpret direction.
    """

    x = np.asarray(binary, dtype=int)

    n1 = int(np.sum(x == 1))
    n0 = int(np.sum(x == 0))

    if n1 == 0 or n0 == 0:
        return np.nan, np.nan, np.nan, np.nan, np.nan

    observed_runs = 1 + int(np.sum(x[1:] != x[:-1]))

    n = n1 + n0

    expected_runs = 1 + (2 * n1 * n0) / n

    variance = (
        2 * n1 * n0 * (2 * n1 * n0 - n)
        / (n ** 2 * (n - 1))
    )

    runs_difference = observed_runs - expected_runs

    if variance <= 0:
        return (
            observed_runs,
            expected_runs,
            runs_difference,
            np.nan,
            np.nan
        )

    # Continuity-corrected two-sided normal approximation
    z_score = (
        np.sign(runs_difference)
        * max(abs(runs_difference) - 0.5, 0)
        / np.sqrt(variance)
    )

    p_value = 2 * stats.norm.sf(abs(z_score))

    return (
        observed_runs,
        expected_runs,
        runs_difference,
        z_score,
        p_value
    )


# ============================================================
# 2. AUTOCORRELATION FUNCTION
# ============================================================

def calculate_acf(binary, max_lag=10):

    x = np.asarray(binary, dtype=float)

    if len(x) < 2 or np.var(x) == 0:
        return [np.nan] * max_lag

    x = x - np.mean(x)

    denominator = np.sum(x ** 2)

    if denominator == 0:
        return [np.nan] * max_lag

    acf_values = []

    for lag in range(1, max_lag + 1):

        if lag >= len(x):
            acf_values.append(np.nan)
            continue

        numerator = np.sum(x[:-lag] * x[lag:])

        acf_values.append(numerator / denominator)

    return acf_values


# ============================================================
# 3. FANO FACTOR
# ============================================================

def calculate_fano(binary, bin_size=30):

    x = np.asarray(binary, dtype=int)

    counts = []

    for start in range(0, len(x), bin_size):

        end = min(start + bin_size, len(x))

        counts.append(int(np.sum(x[start:end])))

    counts = np.asarray(counts, dtype=float)

    mean_count = float(np.mean(counts))

    if len(counts) < 2 or mean_count == 0:
        return np.nan, counts

    variance_count = float(np.var(counts, ddof=1))

    fano = variance_count / mean_count

    return fano, counts


# ============================================================
# 4. LOAD DATA
# ============================================================

print("=" * 65)
print("STEP 17 - POISSON CLUSTERING ANALYSIS")
print("=" * 65)

if not EVENT_FILE.exists():
    raise FileNotFoundError(f"Missing file: {EVENT_FILE}")

if not MARKOV_FILE.exists():
    raise FileNotFoundError(f"Missing file: {MARKOV_FILE}")

events = pd.read_csv(EVENT_FILE)
markov = pd.read_csv(MARKOV_FILE)

required_event_columns = [
    "session_id",
    "location_id",
    "start_seq"
]

for col in required_event_columns:
    if col not in events.columns:
        raise ValueError(f"Missing column in event file: {col}")

required_markov_columns = [
    "session_id",
    "sequence"
]

for col in required_markov_columns:
    if col not in markov.columns:
        raise ValueError(f"Missing column in Markov file: {col}")

events["start_seq"] = pd.to_numeric(
    events["start_seq"], errors="coerce"
)

markov["sequence"] = pd.to_numeric(
    markov["sequence"], errors="coerce"
)

events = events.dropna(
    subset=["session_id", "location_id", "start_seq"]
).copy()

markov = markov.dropna(
    subset=["session_id", "sequence"]
).copy()

events["start_seq"] = events["start_seq"].astype(int)
markov["sequence"] = markov["sequence"].astype(int)

session_ids = sorted(markov["session_id"].unique())

print(f"Number of sessions: {len(session_ids)}")
print(f"Number of locations: {events['location_id'].nunique()}")
print(f"Total disconnect episodes: {len(events)}")


# ============================================================
# 5. BUILD EVENT-ONSET BINARY SEQUENCES
# ============================================================

session_results = []
acf_rows = []
location_results = []
all_session_counts = {}

for session_id in session_ids:

    session_markov = markov[
        markov["session_id"] == session_id
    ].copy()

    session_events = events[
        events["session_id"] == session_id
    ].copy()

    # Use observed sequence range to create the 300-second timeline.
    sequence_values = session_markov["sequence"].sort_values().unique()

    if len(sequence_values) != SESSION_DURATION:
        warnings.warn(
            f"{session_id}: expected {SESSION_DURATION} ticks, "
            f"found {len(sequence_values)}. "
            "Check whether this session is complete."
        )

    binary = np.zeros(SESSION_DURATION, dtype=int)

    # start_seq is assumed to be 1-based.
    valid_positions = (
        session_events["start_seq"].to_numpy() - 1
    )

    valid_positions = valid_positions[
        (valid_positions >= 0)
        & (valid_positions < SESSION_DURATION)
    ]

    for position in valid_positions:
        binary[position] = 1

    n_events = int(np.sum(binary))

    all_session_counts[session_id] = binary

    # --------------------------------------------------------
    # Interarrival time analysis
    # --------------------------------------------------------

    if n_events >= 2:

        gaps = np.diff(np.where(binary == 1)[0]).astype(float)

        mean_gap = float(np.mean(gaps))
        min_gap = float(np.min(gaps))
        max_gap = float(np.max(gaps))

        # Sample variance and CV require at least 2 gaps.
        if len(gaps) >= 2:

            variance_gap = float(np.var(gaps, ddof=1))

            cv_gap = float(
                np.std(gaps, ddof=1) / mean_gap
            ) if mean_gap > 0 else np.nan

        else:

            variance_gap = np.nan
            cv_gap = np.nan

    else:

        mean_gap = np.nan
        min_gap = np.nan
        max_gap = np.nan
        variance_gap = np.nan
        cv_gap = np.nan

    # --------------------------------------------------------
    # Fano factor
    # --------------------------------------------------------

    fano, bin_counts = calculate_fano(
        binary,
        bin_size=BIN_SIZE
    )

    # --------------------------------------------------------
    # Runs test
    # --------------------------------------------------------

    (
        observed_runs,
        expected_runs,
        runs_difference,
        runs_z,
        runs_p
    ) = runs_test(binary)

    # --------------------------------------------------------
    # Autocorrelation
    # --------------------------------------------------------

    acf_values = calculate_acf(
        binary,
        max_lag=MAX_ACF_LAG
    )

    acf_dict = {
        f"acf_lag{i + 1}": acf_values[i]
        for i in range(MAX_ACF_LAG)
    }

    # --------------------------------------------------------
    # Session metadata
    # --------------------------------------------------------

    location_id = (
        session_events["location_id"].iloc[0]
        if not session_events.empty
        else session_markov["session_id"].iloc[0]
    )

    session_results.append({

        "session_id": session_id,
        "location_id": location_id,

        "disconnect_events": n_events,

        "mean_interarrival_sec": mean_gap,
        "min_interarrival_sec": min_gap,
        "max_interarrival_sec": max_gap,
        "variance_interarrival": variance_gap,
        "interarrival_cv": cv_gap,

        "fano_factor_30sec": fano,

        "observed_runs": observed_runs,
        "expected_runs": expected_runs,
        "runs_difference": runs_difference,
        "runs_z": runs_z,
        "runs_p_value": runs_p,

        **acf_dict
    })

    for lag, value in enumerate(acf_values, start=1):

        acf_rows.append({
            "session_id": session_id,
            "location_id": location_id,
            "lag": lag,
            "acf": value
        })


# ============================================================
# 6. SAVE SESSION RESULTS
# ============================================================

session_df = pd.DataFrame(session_results)

session_df.to_csv(
    OUTPUT_DIR / "clustering_by_session.csv",
    index=False
)

acf_df = pd.DataFrame(acf_rows)

acf_df.to_csv(
    OUTPUT_DIR / "autocorrelation_by_session.csv",
    index=False
)


# ============================================================
# 7. LOCATION SUMMARY
# ============================================================

for location_id, group in session_df.groupby("location_id"):

    location_results.append({

        "location_id": location_id,

        "sessions": len(group),

        "total_disconnects": int(
            group["disconnect_events"].sum()
        ),

        "mean_disconnects": float(
            group["disconnect_events"].mean()
        ),

        "mean_rate_per_min": float(
            group["disconnect_events"].mean() / 5
        ),

        "mean_interarrival_sec": float(
            group["mean_interarrival_sec"].mean()
        ),

        "mean_interarrival_cv": float(
            group["interarrival_cv"].mean()
        ),

        "mean_fano_30sec": float(
            group["fano_factor_30sec"].mean()
        ),

        "mean_acf_lag1": float(
            group["acf_lag1"].mean()
        ),

        "mean_acf_lag5": float(
            group["acf_lag5"].mean()
        )
    })

location_df = pd.DataFrame(location_results)

location_df.to_csv(
    OUTPUT_DIR / "clustering_by_location.csv",
    index=False
)


# ============================================================
# 8. OVERALL SUMMARY
# ============================================================

total_events = int(session_df["disconnect_events"].sum())

overall_summary = pd.DataFrame([{

    "number_of_sessions": len(session_df),

    "number_of_locations": session_df["location_id"].nunique(),

    "total_disconnect_events": total_events,

    "mean_events_per_session": session_df[
        "disconnect_events"
    ].mean(),

    "variance_events_per_session": session_df[
        "disconnect_events"
    ].var(ddof=1),

    "fano_factor_session_counts": (
        session_df["disconnect_events"].var(ddof=1)
        / session_df["disconnect_events"].mean()
    ),

    "sessions_with_cv_below_1": int(
        (session_df["interarrival_cv"] < 1).sum()
    ),

    "sessions_with_cv_above_1": int(
        (session_df["interarrival_cv"] > 1).sum()
    ),

    "sessions_with_fano_below_1": int(
        (session_df["fano_factor_30sec"] < 1).sum()
    ),

    "sessions_with_fano_above_1": int(
        (session_df["fano_factor_30sec"] > 1).sum()
    ),

    "sessions_runs_p_below_005": int(
        (session_df["runs_p_value"] < 0.05).sum()
    )

}])

overall_summary.to_csv(
    OUTPUT_DIR / "clustering_overall_summary.csv",
    index=False
)


# ============================================================
# 9. PLOT 1 - INTERARRIVAL CV BY SESSION
# ============================================================

plot_df = session_df.sort_values("session_id")

plt.figure(figsize=(14, 6))

plt.bar(
    plot_df["session_id"],
    plot_df["interarrival_cv"]
)

plt.axhline(
    y=1,
    linestyle="--",
    label="CV = 1 (Poisson reference)"
)

plt.xticks(rotation=90)

plt.ylabel("Interarrival time CV")

plt.xlabel("Session")

plt.title("Interarrival Time Coefficient of Variation")

plt.legend()

plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "interarrival_cv_by_session.png",
    dpi=300
)

plt.close()


# ============================================================
# 10. PLOT 2 - FANO FACTOR BY SESSION
# ============================================================

plt.figure(figsize=(14, 6))

plt.bar(
    plot_df["session_id"],
    plot_df["fano_factor_30sec"]
)

plt.axhline(
    y=1,
    linestyle="--",
    label="Fano = 1 (Poisson reference)"
)

plt.xticks(rotation=90)

plt.ylabel("Fano factor")

plt.xlabel("Session")

plt.title("Fano Factor of Disconnect Events (30-second bins)")

plt.legend()

plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "fano_factor_by_session.png",
    dpi=300
)

plt.close()


# ============================================================
# 11. PLOT 3 - RUNS DIFFERENCE
# ============================================================

plt.figure(figsize=(14, 6))

plt.bar(
    plot_df["session_id"],
    plot_df["runs_difference"]
)

plt.axhline(
    y=0,
    linestyle="--"
)

plt.xticks(rotation=90)

plt.ylabel("Observed runs - Expected runs")

plt.xlabel("Session")

plt.title("Runs Test: Direction of Event-Sequence Pattern")

plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "runs_difference_by_session.png",
    dpi=300
)

plt.close()


# ============================================================
# 12. PLOT 4 - AUTOCORRELATION
# ============================================================

acf_location = (
    acf_df.groupby("lag")["acf"]
    .mean()
    .reset_index()
)

plt.figure(figsize=(9, 5))

plt.bar(
    acf_location["lag"],
    acf_location["acf"]
)

plt.axhline(
    y=0,
    linestyle="--"
)

plt.xlabel("Lag (seconds)")

plt.ylabel("Mean autocorrelation")

plt.title("Average Event-Onset Autocorrelation")

plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "mean_autocorrelation.png",
    dpi=300
)

plt.close()


# ============================================================
# 13. PLOT 5 - MEAN DISCONNECTS BY LOCATION
# ============================================================

location_plot = location_df.sort_values("location_id")

plt.figure(figsize=(11, 6))

plt.bar(
    location_plot["location_id"],
    location_plot["mean_disconnects"]
)

plt.ylabel("Mean disconnect episodes per 5-minute session")

plt.xlabel("Location")

plt.title("Mean Disconnect Events by Location")

plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "mean_disconnects_by_location.png",
    dpi=300
)

plt.close()


# ============================================================
# 14. PRINT RESULTS
# ============================================================

print("\n" + "=" * 65)
print("SESSION-LEVEL CLUSTERING RESULTS")
print("=" * 65)

print(
    session_df[
        [
            "session_id",
            "disconnect_events",
            "interarrival_cv",
            "fano_factor_30sec",
            "observed_runs",
            "expected_runs",
            "runs_difference",
            "runs_p_value",
            "acf_lag1"
        ]
    ].to_string(index=False)
)

print("\n" + "=" * 65)
print("LOCATION-LEVEL SUMMARY")
print("=" * 65)

print(location_df.to_string(index=False))

print("\n" + "=" * 65)
print("OVERALL SUMMARY")
print("=" * 65)

print(overall_summary.to_string(index=False))

print("\n" + "=" * 65)
print("STEP 17 COMPLETED")
print("=" * 65)

print(f"Output directory: {OUTPUT_DIR}")
