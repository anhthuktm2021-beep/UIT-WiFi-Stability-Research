
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats


# ============================================================
# STEP 19 - STRATIFIED POISSON PROCESS VALIDATION
# UIT WIFI STABILITY RESEARCH - TV3
# ============================================================

ROOT = Path(__file__).resolve().parents[1]

EVENT_FILE = ROOT / "data" / "processed" / "wifi_disconnect_events.csv"
MARKOV_FILE = ROOT / "data" / "processed" / "wifi_markov_internet.csv"

OUTPUT_DIR = ROOT / "results" / "tv3_step19_stratified_poisson"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

SESSION_DURATION = 300
SESSION_MINUTES = SESSION_DURATION / 60

N_SIMULATIONS = 9999
RANDOM_SEED = 42
ALPHA = 0.05

WILCOXON_ZERO_METHOD = "wilcox"
WILCOXON_METHOD = "approx"
WILCOXON_CORRECTION = False


# ============================================================
# 1. HELPER FUNCTIONS
# ============================================================

def normalize_time_slot(value):
    value = str(value).strip().lower()

    if value in {"mor", "morning", "am"}:
        return "Morning"

    if value in {"aft", "afternoon", "pm"}:
        return "Afternoon"

    return "Unknown"


def infer_time_slot(session_id):
    token = str(session_id).upper().split("_")[-1]

    if token in {"MOR", "MORNING"}:
        return "Morning"

    if token in {"AFT", "AFTERNOON"}:
        return "Afternoon"

    return "Unknown"


def require_columns(df, columns, label):
    missing = [
        column for column in columns
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            f"{label} is missing required columns: {missing}"
        )


# ============================================================
# 2. CONDITIONAL UNIFORMITY TEST
# ============================================================

def discrete_uniform_ks_statistic(positions, duration):

    x = np.sort(
        np.asarray(positions, dtype=int)
    )

    n = len(x)

    if n == 0:
        return np.nan

    empirical_upper = np.arange(1, n + 1) / n
    empirical_lower = np.arange(0, n) / n

    theoretical = x / duration

    d_plus = np.max(
        empirical_upper - theoretical
    )

    d_minus = np.max(
        theoretical - empirical_lower
    )

    return float(max(d_plus, d_minus))


def conditional_uniformity_test(
    positions,
    duration=300,
    n_simulations=9999,
    rng=None
):

    positions = np.asarray(
        positions,
        dtype=int
    )

    positions = positions[
        (positions >= 1) & (positions <= duration)
    ]

    positions = np.unique(positions)

    n = len(positions)

    if n < 3:
        return {
            "n_events": n,
            "ks_statistic": np.nan,
            "monte_carlo_p_value": np.nan
        }

    if rng is None:
        rng = np.random.default_rng(RANDOM_SEED)

    observed_stat = discrete_uniform_ks_statistic(
        positions,
        duration
    )

    exceedances = 0

    batch_size = 500
    completed = 0

    ticks = np.arange(1, duration + 1)

    empirical_upper = np.arange(1, n + 1) / n
    empirical_lower = np.arange(0, n) / n

    while completed < n_simulations:

        current_batch = min(
            batch_size,
            n_simulations - completed
        )

        simulated = np.empty(
            (current_batch, n),
            dtype=int
        )

        for i in range(current_batch):

            simulated[i] = np.sort(
                rng.choice(
                    ticks,
                    size=n,
                    replace=False
                )
            )

        theoretical = simulated / duration

        d_plus = np.max(
            empirical_upper[None, :] - theoretical,
            axis=1
        )

        d_minus = np.max(
            theoretical - empirical_lower[None, :],
            axis=1
        )

        simulated_stats = np.maximum(
            d_plus,
            d_minus
        )

        exceedances += int(
            np.sum(simulated_stats >= observed_stat)
        )

        completed += current_batch

    p_value = (
        1 + exceedances
    ) / (
        n_simulations + 1
    )

    return {
        "n_events": n,
        "ks_statistic": observed_stat,
        "monte_carlo_p_value": float(p_value)
    }


# ============================================================
# 3. HOLM CORRECTION
# ============================================================

def holm_correction(p_values):

    p_values = np.asarray(
        p_values,
        dtype=float
    )

    adjusted = np.full(
        len(p_values),
        np.nan,
        dtype=float
    )

    valid_indices = np.where(
        np.isfinite(p_values)
    )[0]

    if len(valid_indices) == 0:
        return adjusted

    valid_p = p_values[valid_indices]

    order = np.argsort(valid_p)
    sorted_p = valid_p[order]

    m = len(sorted_p)

    adjusted_sorted = np.empty(m)

    running_max = 0.0

    for i, p in enumerate(sorted_p):

        value = min(
            1.0,
            (m - i) * p
        )

        running_max = max(
            running_max,
            value
        )

        adjusted_sorted[i] = running_max

    adjusted_valid = np.empty(m)

    adjusted_valid[order] = adjusted_sorted

    adjusted[valid_indices] = adjusted_valid

    return adjusted


# ============================================================
# 4. LOAD DATA
# ============================================================

print("=" * 70)
print("STEP 19 - STRATIFIED POISSON PROCESS VALIDATION")
print("=" * 70)

if not EVENT_FILE.exists():
    raise FileNotFoundError(EVENT_FILE)

if not MARKOV_FILE.exists():
    raise FileNotFoundError(MARKOV_FILE)

events = pd.read_csv(EVENT_FILE)
markov = pd.read_csv(MARKOV_FILE)

require_columns(
    events,
    ["session_id", "location_id", "start_seq"],
    "Event data"
)

require_columns(
    markov,
    ["session_id", "sequence"],
    "Markov data"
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

events["session_id"] = (
    events["session_id"].astype(str).str.strip()
)

markov["session_id"] = (
    markov["session_id"].astype(str).str.strip()
)

events["location_id"] = (
    events["location_id"].astype(str).str.strip()
)

if (events["start_seq"] % 1 != 0).any():
    raise ValueError("Non-integer event start_seq detected.")

if (markov["sequence"] % 1 != 0).any():
    raise ValueError("Non-integer Markov sequence detected.")

events["start_seq"] = events["start_seq"].astype(int)
markov["sequence"] = markov["sequence"].astype(int)

if events.empty or markov.empty:
    raise ValueError(
        "Event or Markov input has no usable rows."
    )

# Check duplicate event keys.

duplicate_event_keys = events.duplicated(
    subset=["session_id", "start_seq"],
    keep=False
)

if duplicate_event_keys.any():

    raise ValueError(
        "Duplicate event session/sequence keys found:\n"
        + events.loc[
            duplicate_event_keys,
            ["session_id", "start_seq"]
        ].head(10).to_string(index=False)
    )

# Check duplicate Markov keys.

duplicate_markov_keys = markov.duplicated(
    subset=["session_id", "sequence"],
    keep=False
)

if duplicate_markov_keys.any():

    raise ValueError(
        "Duplicate Markov session/sequence keys found:\n"
        + markov.loc[
            duplicate_markov_keys,
            ["session_id", "sequence"]
        ].head(10).to_string(index=False)
    )

invalid_positions = events[
    (events["start_seq"] < 1)
    | (events["start_seq"] > SESSION_DURATION)
]

if not invalid_positions.empty:

    raise ValueError(
        "Event positions outside 1..300 detected."
    )

if "time_slot" in events.columns:

    events["time_slot"] = (
        events["time_slot"].map(normalize_time_slot)
    )

else:

    events["time_slot"] = (
        events["session_id"].map(infer_time_slot)
    )

event_sessions = set(
    events["session_id"].unique()
)

markov_sessions = set(
    markov["session_id"].unique()
)

if event_sessions != markov_sessions:

    raise ValueError(
        "Event and Markov session IDs do not match."
    )

markov_coverage = markov.groupby(
    "session_id"
)["sequence"].agg(
    observed_ticks="nunique",
    min_sequence="min",
    max_sequence="max"
)

invalid_coverage = markov_coverage[
    (markov_coverage["observed_ticks"] != SESSION_DURATION)
    | (markov_coverage["min_sequence"] != 1)
    | (markov_coverage["max_sequence"] != SESSION_DURATION)
]

if not invalid_coverage.empty:

    raise ValueError(
        "Markov sessions must contain exactly sequence 1..300:\n"
        + invalid_coverage.to_string()
    )

print(f"Sessions: {len(markov_sessions)}")
print(f"Locations: {events['location_id'].nunique()}")
print(f"Disconnect episodes: {len(events)}")


# ============================================================
# 5. BUILD SESSION TABLE
# ============================================================

session_ids = sorted(markov["session_id"].unique())

session_results = []

rng = np.random.default_rng(RANDOM_SEED)

for index, session_id in enumerate(
    session_ids,
    start=1
):

    session_events = events[
        events["session_id"] == session_id
    ].copy()

    session_markov = markov[
        markov["session_id"] == session_id
    ].copy()

    positions = np.sort(
        session_events["start_seq"].to_numpy()
    )

    n_events = len(positions)

    if not session_events.empty:

        location_id = str(
            session_events["location_id"].iloc[0]
        )

        time_slot = str(
            session_events["time_slot"].iloc[0]
        )

    else:

        location_id = "Unknown"
        time_slot = infer_time_slot(session_id)

    if time_slot == "Unknown":
        time_slot = infer_time_slot(session_id)

    observed_ticks = session_markov["sequence"].nunique()

    test_result = conditional_uniformity_test(
        positions,
        duration=SESSION_DURATION,
        n_simulations=N_SIMULATIONS,
        rng=rng
    )

    gaps = np.diff(positions).astype(float)

    if len(gaps) >= 2:

        mean_gap = float(np.mean(gaps))

        cv_gap = (
            float(np.std(gaps, ddof=1) / mean_gap)
            if mean_gap > 0
            else np.nan
        )

    else:

        mean_gap = np.nan
        cv_gap = np.nan

    session_results.append({

        "session_id": session_id,
        "location_id": location_id,
        "time_slot": time_slot,
        "observed_ticks": observed_ticks,
        "disconnect_events": n_events,
        "rate_per_min": n_events / SESSION_MINUTES,
        "mean_interarrival_sec": mean_gap,
        "interarrival_cv": cv_gap,
        "ks_statistic": test_result["ks_statistic"],
        "monte_carlo_p_value": test_result["monte_carlo_p_value"]

    })

    print(
        f"[{index:02d}/{len(session_ids)}] "
        f"{session_id}: events={n_events}, "
        f"p={test_result['monte_carlo_p_value']}"
    )


session_df = pd.DataFrame(session_results)


# ============================================================
# 6. SESSION-LEVEL MULTIPLE TESTING
# ============================================================

session_df["holm_adjusted_p_value"] = holm_correction(
    session_df["monte_carlo_p_value"].to_numpy()
)

session_df["session_interpretation"] = np.where(
    session_df["holm_adjusted_p_value"].isna(),
    "Insufficient observations",
    np.where(
        session_df["holm_adjusted_p_value"] < ALPHA,
        "Reject homogeneous timing",
        "Fail to reject homogeneous timing"
    )
)

session_df.to_csv(
    OUTPUT_DIR / "step19_by_session.csv",
    index=False
)


# ============================================================
# 7. LOCATION-LEVEL SUMMARY
# ============================================================

location_df = (
    session_df.groupby("location_id")
    .agg(
        sessions=("session_id", "count"),
        total_disconnects=("disconnect_events", "sum"),
        mean_disconnects=("disconnect_events", "mean"),
        mean_rate_per_min=("rate_per_min", "mean"),
        mean_interarrival_cv=("interarrival_cv", "mean"),
        mean_ks_statistic=("ks_statistic", "mean")
    )
    .reset_index()
)

location_df.to_csv(
    OUTPUT_DIR / "step19_by_location.csv",
    index=False
)


# ============================================================
# 8. MORNING VS AFTERNOON
# ============================================================

time_results = {}

time_df = session_df[
    session_df["time_slot"].str.lower().isin(
        ["morning", "afternoon"]
    )
].copy()

rate_pivot = time_df.pivot_table(
    index="location_id",
    columns="time_slot",
    values="rate_per_min",
    aggfunc="mean"
)

rate_pivot.columns = [
    str(col).lower()
    for col in rate_pivot.columns
]

if (
    "morning" in rate_pivot.columns
    and "afternoon" in rate_pivot.columns
):

    paired = rate_pivot.dropna(
        subset=["morning", "afternoon"]
    )

    morning = paired["morning"].to_numpy()
    afternoon = paired["afternoon"].to_numpy()

    differences = morning - afternoon

    if len(paired) >= 2:

        wilcoxon_result = stats.wilcoxon(
            morning,
            afternoon,
            zero_method=WILCOXON_ZERO_METHOD,
            correction=WILCOXON_CORRECTION,
            alternative="two-sided",
            method=WILCOXON_METHOD
        )

        wilcoxon_statistic = float(
            wilcoxon_result.statistic
        )

        wilcoxon_p = float(
            wilcoxon_result.pvalue
        )

    else:

        wilcoxon_statistic = np.nan
        wilcoxon_p = np.nan

    time_results = {

        "paired_locations": len(paired),

        "morning_mean_rate": float(np.mean(morning)),

        "afternoon_mean_rate": float(np.mean(afternoon)),

        "mean_rate_difference_morning_minus_afternoon": (
            float(np.mean(differences))
        ),

        "wilcoxon_statistic": wilcoxon_statistic,

        "wilcoxon_p_value": wilcoxon_p,

        "wilcoxon_zero_method": WILCOXON_ZERO_METHOD,

        "wilcoxon_method": WILCOXON_METHOD,

        "wilcoxon_continuity_correction": WILCOXON_CORRECTION,

        "test_note": (
            "Two-sided approximate Wilcoxon signed-rank test; "
            "zero_method=wilcox; continuity correction disabled."
        )

    }

    paired.to_csv(
        OUTPUT_DIR / "step19_morning_afternoon_paired.csv"
    )

else:

    time_results = {
        "note": "Morning or Afternoon paired data unavailable"
    }

pd.DataFrame([time_results]).to_csv(
    OUTPUT_DIR / "step19_time_comparison.csv",
    index=False
)


# ============================================================
# 9. BETWEEN-SESSION HETEROGENEITY
# ============================================================

counts = session_df[
    "disconnect_events"
].to_numpy(dtype=float)

mean_count = float(np.mean(counts))

variance_count = float(
    np.var(counts, ddof=1)
)

fano_session = (
    variance_count / mean_count
    if mean_count > 0
    else np.nan
)

heterogeneity_summary = pd.DataFrame([{

    "number_of_sessions": len(counts),

    "mean_events_per_session": mean_count,

    "variance_events_per_session": variance_count,

    "fano_factor_between_sessions": fano_session,

    "interpretation": (
        "Between-session overdispersion"
        if fano_session > 1
        else "No observed between-session overdispersion"
    )

}])

heterogeneity_summary.to_csv(
    OUTPUT_DIR / "step19_between_session_heterogeneity.csv",
    index=False
)


# ============================================================
# 10. LOCATION RATE HETEROGENEITY TEST
# ============================================================

location_groups = []

for location_id, group in session_df.groupby("location_id"):

    values = group["rate_per_min"].dropna().to_numpy()

    if len(values) > 0:
        location_groups.append(values)

if len(location_groups) >= 2:

    kruskal_result = stats.kruskal(
        *location_groups
    )

    location_test = {

        "test": "Kruskal-Wallis",

        "number_of_locations": len(location_groups),

        "statistic": float(kruskal_result.statistic),

        "p_value": float(kruskal_result.pvalue),

        "interpretation": (
            "Evidence of location-level rate differences"
            if kruskal_result.pvalue < ALPHA
            else "Insufficient evidence of location-level rate differences"
        ),

        "note": (
            "Exploratory comparison: only two sessions per location; "
            "interpret cautiously."
        )

    }

else:

    location_test = {

        "test": "Kruskal-Wallis",

        "number_of_locations": len(location_groups),

        "statistic": np.nan,

        "p_value": np.nan,

        "interpretation": "Insufficient groups"

    }

pd.DataFrame([location_test]).to_csv(
    OUTPUT_DIR / "step19_location_rate_test.csv",
    index=False
)


# ============================================================
# 11. OVERALL SUMMARY
# ============================================================

valid_tests = session_df.dropna(
    subset=["holm_adjusted_p_value"]
)

rejected_sessions = int(
    (
        valid_tests["holm_adjusted_p_value"] < ALPHA
    ).sum()
)

overall_summary = pd.DataFrame([{

    "sessions": len(session_df),

    "locations": session_df["location_id"].nunique(),

    "total_disconnect_events": int(
        session_df["disconnect_events"].sum()
    ),

    "sessions_with_valid_test": len(valid_tests),

    "sessions_rejecting_homogeneous_timing_after_holm": (
        rejected_sessions
    ),

    "sessions_not_rejecting_after_holm": (
        len(valid_tests) - rejected_sessions
    ),

    "mean_events_per_5min_session": mean_count,

    "variance_events_per_5min_session": variance_count,

    "between_session_fano_factor": fano_session,

    "location_rate_test_p_value": location_test["p_value"]

}])

overall_summary.to_csv(
    OUTPUT_DIR / "step19_overall_summary.csv",
    index=False
)


# ============================================================
# 12. CONSISTENCY CHECKS
# ============================================================

checks = [

    (
        "Event and Markov session IDs match",
        event_sessions == markov_sessions,
        f"events={len(event_sessions)}, markov={len(markov_sessions)}"
    ),

    (
        "Exactly 300 Markov ticks per session",
        invalid_coverage.empty,
        f"invalid_sessions={len(invalid_coverage)}"
    ),

    (
        "All event positions within 1..300",
        invalid_positions.empty,
        f"invalid_rows={len(invalid_positions)}"
    ),

    (
        "No duplicate event session/sequence keys",
        not duplicate_event_keys.any(),
        f"duplicate_rows={int(duplicate_event_keys.sum())}"
    ),

    (
        "Session output count matches Markov sessions",
        len(session_df) == len(markov_sessions),
        f"output={len(session_df)}, input={len(markov_sessions)}"
    ),

    (
        "Session event total matches event rows",
        int(session_df["disconnect_events"].sum()) == len(events),
        f"session_total={int(session_df['disconnect_events'].sum())}, "
        f"event_rows={len(events)}"
    ),

    (
        "No duplicate Markov session/sequence keys",
        not duplicate_markov_keys.any(),
        f"duplicate_rows={int(duplicate_markov_keys.sum())}"
    )

]

checks_df = pd.DataFrame(
    checks,
    columns=["check", "passed", "detail"]
)

checks_df.to_csv(
    OUTPUT_DIR / "step19_consistency_checks.csv",
    index=False
)


# ============================================================
# 13. PLOT - EVENT RATE BY LOCATION
# ============================================================

plot_location = location_df.sort_values(
    "location_id"
)

plt.figure(figsize=(11, 6))

plt.bar(
    plot_location["location_id"],
    plot_location["mean_rate_per_min"]
)

plt.xlabel("Location")
plt.ylabel("Mean disconnect events per minute")
plt.title("Mean Disconnect Rate by Location")

plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "disconnect_rate_by_location.png",
    dpi=300
)

plt.close()


# ============================================================
# 14. PLOT - SESSION EVENT RATE
# ============================================================

plot_session = session_df.sort_values(
    "session_id"
)

plt.figure(figsize=(14, 6))

plt.bar(
    plot_session["session_id"],
    plot_session["rate_per_min"]
)

plt.xticks(rotation=90)

plt.xlabel("Session")
plt.ylabel("Disconnect events per minute")
plt.title("Disconnect Rate by Session")

plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "disconnect_rate_by_session.png",
    dpi=300
)

plt.close()


# ============================================================
# 15. PLOT - CONDITIONAL UNIFORMITY P VALUES
# ============================================================

plt.figure(figsize=(14, 6))

plt.bar(
    plot_session["session_id"],
    plot_session["holm_adjusted_p_value"]
)

plt.axhline(
    y=ALPHA,
    linestyle="--",
    label="Holm-adjusted alpha = 0.05"
)

plt.xticks(rotation=90)

plt.xlabel("Session")
plt.ylabel("Holm-adjusted Monte Carlo p-value")
plt.title("Conditional Event-Time Uniformity Test")

plt.legend()
plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "conditional_uniformity_pvalues.png",
    dpi=300
)

plt.close()


# ============================================================
# 16. PRINT RESULTS AND FINAL VALIDATION
# ============================================================

print("\n" + "=" * 70)
print("SESSION-LEVEL CONDITIONAL UNIFORMITY")
print("=" * 70)

print(
    session_df[
        [
            "session_id",
            "location_id",
            "time_slot",
            "disconnect_events",
            "rate_per_min",
            "ks_statistic",
            "monte_carlo_p_value",
            "holm_adjusted_p_value",
            "session_interpretation"
        ]
    ].to_string(index=False)
)

print("\n" + "=" * 70)
print("LOCATION-LEVEL SUMMARY")
print("=" * 70)

print(location_df.to_string(index=False))

print("\n" + "=" * 70)
print("MORNING VS AFTERNOON")
print("=" * 70)

print(pd.DataFrame([time_results]).to_string(index=False))

print("\n" + "=" * 70)
print("BETWEEN-SESSION HETEROGENEITY")
print("=" * 70)

print(heterogeneity_summary.to_string(index=False))

print("\n" + "=" * 70)
print("LOCATION RATE TEST")
print("=" * 70)

print(pd.DataFrame([location_test]).to_string(index=False))

print("\n" + "=" * 70)
print("OVERALL SUMMARY")
print("=" * 70)

print(overall_summary.to_string(index=False))

print("\n" + "=" * 70)
print("CONSISTENCY CHECKS")
print("=" * 70)

print(checks_df.to_string(index=False))

if not checks_df["passed"].all():

    raise RuntimeError(
        "One or more Step 19 consistency checks failed. "
        "Inspect step19_consistency_checks.csv."
    )

print("\n" + "=" * 70)
print("STEP 19 COMPLETED - ALL CONSISTENCY CHECKS PASSED")
print("=" * 70)

print(f"Output directory: {OUTPUT_DIR}")
