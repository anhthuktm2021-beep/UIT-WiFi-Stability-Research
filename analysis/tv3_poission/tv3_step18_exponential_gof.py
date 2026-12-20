
from pathlib import Path
import warnings

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats


# ============================================================
# STEP 18 - INTERARRIVAL EXPONENTIAL GOODNESS-OF-FIT
# UIT WIFI STABILITY RESEARCH - TV3
# ============================================================

ROOT = Path(__file__).resolve().parents[1]

EVENT_FILE = ROOT / "data" / "processed" / "wifi_disconnect_events.csv"
MARKOV_FILE = ROOT / "data" / "processed" / "wifi_markov_internet.csv"

OUTPUT_DIR = ROOT / "results" / "tv3_step18_exponential_gof"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

SESSION_DURATION = 300
N_BOOTSTRAP = 5000
RANDOM_SEED = 42


# ============================================================
# 1. EXPONENTIAL KS TEST WITH PARAMETRIC BOOTSTRAP
# ============================================================

def exponential_ks_bootstrap(gaps, n_bootstrap=5000, rng=None):
    """
    KS goodness-of-fit test for an Exponential distribution.

    The scale parameter is estimated from the sample mean.
    Bootstrap samples are generated under the fitted Exponential
    distribution, and the scale parameter is re-estimated for
    every bootstrap sample.

    Returns:
        n
        estimated_mean_gap
        estimated_lambda_per_second
        ks_statistic
        bootstrap_p_value
    """

    gaps = np.asarray(gaps, dtype=float)

    gaps = gaps[
        np.isfinite(gaps) & (gaps > 0)
    ]

    n = len(gaps)

    if n < 3:
        return {
            "n_interarrival": n,
            "estimated_mean_gap": np.nan,
            "estimated_lambda_per_sec": np.nan,
            "ks_statistic": np.nan,
            "bootstrap_p_value": np.nan
        }

    if rng is None:
        rng = np.random.default_rng(RANDOM_SEED)

    # MLE for Exponential scale = sample mean
    estimated_scale = float(np.mean(gaps))

    estimated_lambda = 1.0 / estimated_scale

    # Observed KS statistic
    observed_ks = stats.kstest(
        gaps,
        "expon",
        args=(0, estimated_scale)
    ).statistic

    # Parametric bootstrap
    bootstrap_statistics = []

    for _ in range(n_bootstrap):

        simulated = rng.exponential(
            scale=estimated_scale,
            size=n
        )

        # Re-estimate scale for each simulated sample
        simulated_scale = float(np.mean(simulated))

        simulated_ks = stats.kstest(
            simulated,
            "expon",
            args=(0, simulated_scale)
        ).statistic

        bootstrap_statistics.append(simulated_ks)

    bootstrap_statistics = np.asarray(
        bootstrap_statistics
    )

    # Add-one correction
    p_value = (
        1 + np.sum(bootstrap_statistics >= observed_ks)
    ) / (n_bootstrap + 1)

    return {
        "n_interarrival": n,
        "estimated_mean_gap": estimated_scale,
        "estimated_lambda_per_sec": estimated_lambda,
        "ks_statistic": float(observed_ks),
        "bootstrap_p_value": float(p_value)
    }


# ============================================================
# 2. LOAD DATA
# ============================================================

print("=" * 70)
print("STEP 18 - INTERARRIVAL EXPONENTIAL GOODNESS-OF-FIT")
print("=" * 70)

if not EVENT_FILE.exists():
    raise FileNotFoundError(EVENT_FILE)

if not MARKOV_FILE.exists():
    raise FileNotFoundError(MARKOV_FILE)

events = pd.read_csv(EVENT_FILE)
markov = pd.read_csv(MARKOV_FILE)

required_event_columns = [
    "session_id",
    "location_id",
    "start_seq"
]

required_markov_columns = [
    "session_id",
    "sequence"
]

for col in required_event_columns:
    if col not in events.columns:
        raise ValueError(
            f"Missing event column: {col}"
        )

for col in required_markov_columns:
    if col not in markov.columns:
        raise ValueError(
            f"Missing Markov column: {col}"
        )

events["start_seq"] = pd.to_numeric(
    events["start_seq"],
    errors="coerce"
)

markov["sequence"] = pd.to_numeric(
    markov["sequence"],
    errors="coerce"
)

events = events.dropna(
    subset=["session_id", "location_id", "start_seq"]
).copy()

markov = markov.dropna(
    subset=["session_id", "sequence"]
).copy()

events["start_seq"] = events["start_seq"].astype(int)
markov["sequence"] = markov["sequence"].astype(int)

print(f"Sessions: {markov['session_id'].nunique()}")
print(f"Locations: {events['location_id'].nunique()}")
print(f"Disconnect episodes: {len(events)}")

# Confirm event session IDs can be matched to Markov sessions.
event_session_ids = set(events["session_id"].astype(str))
markov_session_ids = set(markov["session_id"].astype(str))
unmatched_event_sessions = sorted(event_session_ids - markov_session_ids)
if unmatched_event_sessions:
    warnings.warn(
        "Event sessions not present in Markov data: "
        + ", ".join(unmatched_event_sessions)
    )


# ============================================================
# 3. EXTRACT INTERARRIVAL TIMES BY SESSION
# ============================================================

session_results = []
all_gaps = []
location_gap_data = {}

rng = np.random.default_rng(RANDOM_SEED)

session_ids = sorted(
    markov["session_id"].unique()
)

for session_id in session_ids:

    session_events = events[
        events["session_id"] == session_id
    ].copy()

    session_events = session_events.sort_values(
        "start_seq"
    )

    # Event onset positions are 1-based sequence indices.
    # Interarrival is the difference between consecutive event starts
    # within the same session: gap_k = start_seq[k] - start_seq[k-1].
    event_positions = (
        pd.to_numeric(session_events["start_seq"], errors="coerce")
        .dropna()
        .astype(int)
        .drop_duplicates()
        .sort_values()
        .to_numpy()
    )

    if np.any(event_positions < 1) or np.any(event_positions > SESSION_DURATION):
        raise ValueError(
            f"Invalid start_seq in session {session_id}: {event_positions}"
        )

    n_events = len(event_positions)
    gaps = np.diff(event_positions).astype(float) if n_events >= 2 else np.array([], dtype=float)

    if not session_events.empty:
        location_id = session_events[
            "location_id"
        ].iloc[0]
    else:
        location_id = "Unknown"

    all_gaps.extend(gaps.tolist())

    if location_id not in location_gap_data:
        location_gap_data[location_id] = []

    location_gap_data[location_id].extend(
        gaps.tolist()
    )

    result = exponential_ks_bootstrap(
        gaps,
        n_bootstrap=N_BOOTSTRAP,
        rng=rng
    )

    session_results.append({

        "session_id": session_id,
        "location_id": location_id,

        "disconnect_events": n_events,

        "mean_interarrival_sec": (
            float(np.mean(gaps))
            if len(gaps) > 0 else np.nan
        ),

        "std_interarrival_sec": (
            float(np.std(gaps, ddof=1))
            if len(gaps) >= 2 else np.nan
        ),

        "interarrival_cv": (
            float(
                np.std(gaps, ddof=1) / np.mean(gaps)
            )
            if len(gaps) >= 2 and np.mean(gaps) > 0
            else np.nan
        ),

        **result
    })


# Build the DataFrame with an explicit schema. This prevents a missing
# column / RangeIndex failure if one or more sessions have insufficient gaps.
SESSION_COLUMNS = [
    "session_id",
    "location_id",
    "disconnect_events",
    "mean_interarrival_sec",
    "std_interarrival_sec",
    "interarrival_cv",
    "n_interarrival",
    "estimated_mean_gap",
    "estimated_lambda_per_sec",
    "ks_statistic",
    "bootstrap_p_value",
]

session_df = pd.DataFrame(session_results)

if session_df.empty:
    raise ValueError(
        "No session-level results were generated. "
        "Check that session IDs in the event and Markov files match."
    )

missing_columns = [c for c in SESSION_COLUMNS if c not in session_df.columns]
if missing_columns:
    raise ValueError(
        "Step 18 did not generate required session result columns: "
        f"{missing_columns}. Available columns: {session_df.columns.tolist()}"
    )

# Keep a predictable column order and validate p-values.
session_df = session_df[SESSION_COLUMNS].copy()
session_df["bootstrap_p_value"] = pd.to_numeric(
    session_df["bootstrap_p_value"], errors="coerce"
)

# ============================================================
# 4. SESSION-LEVEL INTERPRETATION
# ============================================================

def interpret_p_value(p):

    if pd.isna(p):
        return "Insufficient observations"

    if p < 0.05:
        return "Reject Exponential fit"

    return "Fail to reject Exponential fit"


session_df["gof_interpretation"] = (
    session_df["bootstrap_p_value"]
    .apply(interpret_p_value)
)

session_df.to_csv(
    OUTPUT_DIR / "exponential_gof_by_session.csv",
    index=False
)


# ============================================================
# 5. LOCATION-LEVEL ANALYSIS
# ============================================================

location_results = []

for location_id, gaps_list in location_gap_data.items():

    gaps = np.asarray(
        gaps_list,
        dtype=float
    )

    result = exponential_ks_bootstrap(
        gaps,
        n_bootstrap=N_BOOTSTRAP,
        rng=rng
    )

    location_results.append({

        "location_id": location_id,

        **result,

        "interarrival_cv": (
            float(
                np.std(gaps, ddof=1) / np.mean(gaps)
            )
            if len(gaps) >= 2 and np.mean(gaps) > 0
            else np.nan
        ),

        "gof_interpretation": interpret_p_value(
            result["bootstrap_p_value"]
        )
    })


location_df = pd.DataFrame(location_results)

if location_df.empty:
    raise ValueError("No location-level interarrival results were generated.")

required_location_columns = [
    "location_id",
    "n_interarrival",
    "estimated_mean_gap",
    "interarrival_cv",
    "ks_statistic",
    "bootstrap_p_value",
    "gof_interpretation",
]
missing_location_columns = [
    c for c in required_location_columns if c not in location_df.columns
]
if missing_location_columns:
    raise ValueError(
        "Missing location result columns: "
        f"{missing_location_columns}. Available: {location_df.columns.tolist()}"
    )

location_df = location_df.sort_values("location_id")

location_df.to_csv(
    OUTPUT_DIR / "exponential_gof_by_location.csv",
    index=False
)


# ============================================================
# 6. OVERALL DESCRIPTIVE ANALYSIS
# ============================================================

all_gaps = np.asarray(
    all_gaps,
    dtype=float
)

overall_result = exponential_ks_bootstrap(
    all_gaps,
    n_bootstrap=N_BOOTSTRAP,
    rng=rng
)

overall_cv = (
    float(
        np.std(all_gaps, ddof=1) / np.mean(all_gaps)
    )
    if len(all_gaps) >= 2 and np.mean(all_gaps) > 0
    else np.nan
)

overall_summary = pd.DataFrame([{

    "number_of_sessions": len(session_df),

    "number_of_locations": len(location_df),

    "total_disconnect_events": int(
        session_df["disconnect_events"].sum()
    ),

    "total_interarrival_observations": len(all_gaps),

    "overall_mean_interarrival_sec": (
        float(np.mean(all_gaps))
        if len(all_gaps) > 0 else np.nan
    ),

    "overall_interarrival_cv": overall_cv,

    **overall_result,

    "gof_interpretation": interpret_p_value(
        overall_result["bootstrap_p_value"]
    )
}])

overall_summary.to_csv(
    OUTPUT_DIR / "exponential_gof_overall.csv",
    index=False
)


# ============================================================
# 7. PLOT 1 - OVERALL EXPONENTIAL Q-Q PLOT
# ============================================================

if len(all_gaps) >= 3:

    sorted_gaps = np.sort(all_gaps)

    n = len(sorted_gaps)

    probabilities = (
        np.arange(1, n + 1) - 0.5
    ) / n

    theoretical_quantiles = stats.expon.ppf(
        probabilities,
        scale=np.mean(all_gaps)
    )

    plt.figure(figsize=(8, 7))

    plt.scatter(
        theoretical_quantiles,
        sorted_gaps,
        alpha=0.6
    )

    max_value = max(
        np.max(theoretical_quantiles),
        np.max(sorted_gaps)
    )

    plt.plot(
        [0, max_value],
        [0, max_value],
        linestyle="--"
    )

    plt.xlabel(
        "Theoretical Exponential Quantiles (seconds)"
    )

    plt.ylabel(
        "Observed Interarrival Quantiles (seconds)"
    )

    plt.title(
        "Exponential Q-Q Plot - All Sessions"
    )

    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / "exponential_qq_overall.png",
        dpi=300
    )

    plt.close()


# ============================================================
# 8. PLOT 2 - OVERALL INTERARRIVAL HISTOGRAM
# ============================================================

if len(all_gaps) > 0:

    x = np.linspace(
        0,
        max(all_gaps) * 1.1,
        300
    )

    fitted_pdf = stats.expon.pdf(
        x,
        scale=np.mean(all_gaps)
    )

    plt.figure(figsize=(9, 6))

    plt.hist(
        all_gaps,
        bins=30,
        density=True,
        alpha=0.65,
        label="Observed interarrival times"
    )

    plt.plot(
        x,
        fitted_pdf,
        linewidth=2,
        label="Fitted Exponential distribution"
    )

    plt.xlabel("Interarrival time (seconds)")

    plt.ylabel("Density")

    plt.title(
        "Observed vs Fitted Exponential Distribution"
    )

    plt.legend()

    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / "exponential_histogram_overall.png",
        dpi=300
    )

    plt.close()


# ============================================================
# 9. PLOT 3 - LOCATION-LEVEL P VALUES
# ============================================================

plot_location = location_df.dropna(
    subset=["bootstrap_p_value"]
).copy()

if not plot_location.empty:

    plt.figure(figsize=(11, 6))

    plt.bar(
        plot_location["location_id"],
        plot_location["bootstrap_p_value"]
    )

    plt.axhline(
        y=0.05,
        linestyle="--",
        label="Significance level = 0.05"
    )

    plt.ylabel("Parametric Bootstrap p-value")

    plt.xlabel("Location")

    plt.title(
        "Exponential Goodness-of-Fit by Location"
    )

    plt.legend()

    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / "exponential_gof_pvalues_by_location.png",
        dpi=300
    )

    plt.close()


# ============================================================
# 10. PRINT RESULTS
# ============================================================

print("\n" + "=" * 70)
print("SESSION-LEVEL EXPONENTIAL GOF")
print("=" * 70)

print(
    session_df[
        [
            "session_id",
            "disconnect_events",
            "n_interarrival",
            "estimated_mean_gap",
            "estimated_lambda_per_sec",
            "ks_statistic",
            "bootstrap_p_value",
            "gof_interpretation"
        ]
    ].to_string(index=False)
)

print("\n" + "=" * 70)
print("LOCATION-LEVEL EXPONENTIAL GOF")
print("=" * 70)

print(
    location_df[
        [
            "location_id",
            "n_interarrival",
            "estimated_mean_gap",
            "interarrival_cv",
            "ks_statistic",
            "bootstrap_p_value",
            "gof_interpretation"
        ]
    ].to_string(index=False)
)

print("\n" + "=" * 70)
print("OVERALL EXPONENTIAL GOF")
print("=" * 70)

print(overall_summary.to_string(index=False))

print("\n" + "=" * 70)
print("STEP 18 COMPLETED")
print("=" * 70)

print(f"Output directory: {OUTPUT_DIR}")
