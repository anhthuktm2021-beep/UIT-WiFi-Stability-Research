from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats


# ============================================================
# STEP 19 - TIMESTAMP-BASED STRATIFIED POISSON VALIDATION
# UIT WIFI STABILITY RESEARCH - TV3
#
# This version keeps event-count analyses but performs timing,
# interarrival, exposure and conditional-uniformity analyses on
# elapsed timestamp seconds. Observation gaps > MAX_GAP_SECONDS
# are excluded from exposure and from interarrival pairs crossing
# those gaps.
# ============================================================

ROOT = Path(__file__).resolve().parents[2]

EVENT_FILE = ROOT / "data" / "processed" / "wifi_disconnect_events.csv"
MARKOV_FILE = ROOT / "data" / "processed" / "wifi_markov_internet.csv"

OUTPUT_DIR = ROOT / "results" / "tv3_figures" / "tv3_step19_stratified_poisson_timestamp_v2"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

SESSION_DURATION_NOMINAL = 300
SESSION_MINUTES_NOMINAL = SESSION_DURATION_NOMINAL / 60

# Keep aligned with the timestamp-based Step 18 audit.
MAX_GAP_SECONDS = 1.5

# Dataset-specific guardrails established by the independent timestamp audit.
# These deliberately fail fast if timestamps are mis-scaled or gaps are missed.
EXPECTED_SESSIONS = 30
EXPECTED_EVENTS = 1322
EXPECTED_ADJACENT_PAIRS = 1292
EXPECTED_VALID_INTERARRIVALS = 1291
EXPECTED_EXCLUDED_INTERARRIVALS = 1
EXPECTED_ABNORMAL_GAPS = 1
EXPECTED_TOTAL_EXPOSURE_SEC = 8946.879
EXPECTED_TOTAL_EXCLUDED_GAP_SEC = 44.627

N_SIMULATIONS = 9999
RANDOM_SEED = 42
ALPHA = 0.05

WILCOXON_ZERO_METHOD = "wilcox"
WILCOXON_METHOD = "approx"
WILCOXON_CORRECTION = False

TIMESTAMP_FORMAT = None  # Let pandas parse the source timestamps.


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
    missing = [column for column in columns if column not in df.columns]
    if missing:
        raise ValueError(
            f"{label} is missing required columns: {missing}"
        )


def holm_correction(p_values):
    p_values = np.asarray(p_values, dtype=float)
    adjusted = np.full(len(p_values), np.nan, dtype=float)

    valid_indices = np.where(np.isfinite(p_values))[0]
    if len(valid_indices) == 0:
        return adjusted

    valid_p = p_values[valid_indices]
    order = np.argsort(valid_p)
    sorted_p = valid_p[order]

    m = len(sorted_p)
    adjusted_sorted = np.empty(m, dtype=float)
    running_max = 0.0

    for i, p_value in enumerate(sorted_p):
        value = min(1.0, (m - i) * p_value)
        running_max = max(running_max, value)
        adjusted_sorted[i] = running_max

    adjusted_valid = np.empty(m, dtype=float)
    adjusted_valid[order] = adjusted_sorted
    adjusted[valid_indices] = adjusted_valid
    return adjusted


def continuous_uniform_ks_statistic(values, exposure_seconds):
    """Two-sided one-sample KS statistic against Uniform(0, exposure)."""
    x = np.sort(np.asarray(values, dtype=float))
    n = len(x)

    if n == 0 or exposure_seconds <= 0:
        return np.nan

    u = np.clip(x / exposure_seconds, 0.0, 1.0)
    empirical_upper = np.arange(1, n + 1, dtype=float) / n
    empirical_lower = np.arange(0, n, dtype=float) / n

    d_plus = np.max(empirical_upper - u)
    d_minus = np.max(u - empirical_lower)
    return float(max(d_plus, d_minus))


def conditional_uniformity_test(
    event_exposure_positions,
    exposure_seconds,
    n_simulations=9999,
    rng=None,
):
    """
    Conditional event-time uniformity test on compressed observed time.

    The observation domain is the union of valid timestamp intervals.
    Gaps > MAX_GAP_SECONDS are removed, and the remaining intervals
    are concatenated into a cumulative exposure-time axis.

    Under a homogeneous Poisson process conditional on N events,
    event times are Uniform over this observed exposure domain.
    Monte Carlo samples are continuous iid Uniform(0, exposure_seconds).
    """
    positions = np.asarray(event_exposure_positions, dtype=float)
    positions = positions[np.isfinite(positions)]

    n = len(positions)
    if n < 3 or exposure_seconds <= 0:
        return {
            "n_events": n,
            "ks_statistic": np.nan,
            "monte_carlo_p_value": np.nan,
        }

    if np.any(positions < -1e-9) or np.any(positions > exposure_seconds + 1e-6):
        raise ValueError("Event exposure positions fall outside observed exposure.")

    if rng is None:
        rng = np.random.default_rng(RANDOM_SEED)

    observed_stat = continuous_uniform_ks_statistic(
        positions,
        exposure_seconds
    )

    exceedances = 0
    batch_size = 500
    completed = 0

    empirical_upper = np.arange(1, n + 1, dtype=float) / n
    empirical_lower = np.arange(0, n, dtype=float) / n

    while completed < n_simulations:
        current_batch = min(batch_size, n_simulations - completed)

        simulated = np.sort(
            rng.uniform(
                low=0.0,
                high=exposure_seconds,
                size=(current_batch, n),
            ),
            axis=1,
        )
        theoretical = simulated / exposure_seconds

        d_plus = np.max(
            empirical_upper[None, :] - theoretical,
            axis=1,
        )
        d_minus = np.max(
            theoretical - empirical_lower[None, :],
            axis=1,
        )
        simulated_stats = np.maximum(d_plus, d_minus)

        exceedances += int(np.sum(simulated_stats >= observed_stat))
        completed += current_batch

    p_value = (1 + exceedances) / (n_simulations + 1)

    return {
        "n_events": n,
        "ks_statistic": observed_stat,
        "monte_carlo_p_value": float(p_value),
    }


# ============================================================
# 2. LOAD AND VALIDATE INPUTS
# ============================================================

print("=" * 76)
print("STEP 19 - TIMESTAMP-BASED STRATIFIED POISSON VALIDATION")
print("=" * 76)

if not EVENT_FILE.exists():
    raise FileNotFoundError(EVENT_FILE)
if not MARKOV_FILE.exists():
    raise FileNotFoundError(MARKOV_FILE)

events = pd.read_csv(EVENT_FILE)
markov = pd.read_csv(MARKOV_FILE)

require_columns(
    events,
    ["session_id", "location_id", "start_seq", "start_timestamp"],
    "Event data",
)
require_columns(
    markov,
    ["session_id", "sequence", "timestamp"],
    "Markov data",
)

events["start_seq"] = pd.to_numeric(events["start_seq"], errors="coerce")
markov["sequence"] = pd.to_numeric(markov["sequence"], errors="coerce")

events = events.dropna(
    subset=["session_id", "location_id", "start_seq", "start_timestamp"]
).copy()
markov = markov.dropna(
    subset=["session_id", "sequence", "timestamp"]
).copy()

events["session_id"] = events["session_id"].astype(str).str.strip()
markov["session_id"] = markov["session_id"].astype(str).str.strip()
events["location_id"] = events["location_id"].astype(str).str.strip()

if (events["start_seq"] % 1 != 0).any():
    raise ValueError("Non-integer event start_seq detected.")
if (markov["sequence"] % 1 != 0).any():
    raise ValueError("Non-integer Markov sequence detected.")

events["start_seq"] = events["start_seq"].astype(int)
markov["sequence"] = markov["sequence"].astype(int)

events["event_timestamp"] = pd.to_datetime(
    events["start_timestamp"],
    errors="coerce",
)
markov["markov_timestamp"] = pd.to_datetime(
    markov["timestamp"],
    errors="coerce",
)

if events["event_timestamp"].isna().any():
    raise ValueError("Unparseable event start_timestamp values found.")
if markov["markov_timestamp"].isna().any():
    raise ValueError("Unparseable Markov timestamp values found.")

if events.empty or markov.empty:
    raise ValueError("Event or Markov input has no usable rows.")

duplicate_event_keys = events.duplicated(
    subset=["session_id", "start_seq"],
    keep=False,
)
if duplicate_event_keys.any():
    raise ValueError(
        "Duplicate event session/sequence keys found:\n"
        + events.loc[
            duplicate_event_keys, ["session_id", "start_seq"]
        ].head(10).to_string(index=False)
    )

duplicate_markov_keys = markov.duplicated(
    subset=["session_id", "sequence"],
    keep=False,
)
if duplicate_markov_keys.any():
    raise ValueError(
        "Duplicate Markov session/sequence keys found:\n"
        + markov.loc[
            duplicate_markov_keys, ["session_id", "sequence"]
        ].head(10).to_string(index=False)
    )

invalid_positions = events[
    (events["start_seq"] < 1)
    | (events["start_seq"] > SESSION_DURATION_NOMINAL)
]
if not invalid_positions.empty:
    raise ValueError("Event positions outside sequence 1..300 detected.")

if "time_slot" in events.columns:
    events["time_slot"] = events["time_slot"].map(normalize_time_slot)
else:
    events["time_slot"] = events["session_id"].map(infer_time_slot)

events.loc[
    events["time_slot"].eq("Unknown"), "time_slot"
] = events.loc[
    events["time_slot"].eq("Unknown"), "session_id"
].map(infer_time_slot)

event_sessions = set(events["session_id"].unique())
markov_sessions = set(markov["session_id"].unique())

if event_sessions != markov_sessions:
    raise ValueError(
        "Event and Markov session IDs do not match. "
        f"Event-only={sorted(event_sessions - markov_sessions)}, "
        f"Markov-only={sorted(markov_sessions - event_sessions)}"
    )

markov_coverage = markov.groupby("session_id")["sequence"].agg(
    observed_ticks="nunique",
    min_sequence="min",
    max_sequence="max",
)
invalid_coverage = markov_coverage[
    (markov_coverage["observed_ticks"] != SESSION_DURATION_NOMINAL)
    | (markov_coverage["min_sequence"] != 1)
    | (markov_coverage["max_sequence"] != SESSION_DURATION_NOMINAL)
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
# 3. BUILD OBSERVED EXPOSURE AXIS AND EVENT-TIME MAPPING
# ============================================================

session_ids = sorted(markov_sessions)
session_results = []
location_gap_data = {}
all_interarrival_records = []
excluded_intervals = []
observation_gap_records = []
exposure_records = []
event_axis_records = []
all_markov_edge_gaps = []

rng = np.random.default_rng(RANDOM_SEED)

for session_index, session_id in enumerate(session_ids, start=1):
    session_markov = (
        markov.loc[markov["session_id"].eq(session_id)]
        .sort_values("sequence")
        .copy()
    )
    session_events = (
        events.loc[events["session_id"].eq(session_id)]
        .sort_values("start_seq")
        .copy()
    )

    seq = session_markov["sequence"].to_numpy(dtype=int)
    timestamps = pd.DatetimeIndex(session_markov["markov_timestamp"])
    # Do not divide pandas datetime integer storage by 1e9: the
    # underlying unit may be milliseconds, microseconds, or nanoseconds.
    # Subtract Timestamp objects first, then convert timedeltas to seconds.
    timestamp_origin = timestamps[0]
    timestamp_seconds = np.fromiter(
        ((ts - timestamp_origin).total_seconds() for ts in timestamps),
        dtype=np.float64,
        count=len(timestamps),
    )

    if len(seq) != SESSION_DURATION_NOMINAL:
        raise ValueError(f"{session_id}: expected 300 Markov rows, found {len(seq)}.")
    if not np.array_equal(seq, np.arange(1, SESSION_DURATION_NOMINAL + 1)):
        raise ValueError(f"{session_id}: sequence must be exactly 1..300.")
    if np.any(np.diff(timestamp_seconds) <= 0):
        raise ValueError(f"{session_id}: Markov timestamps are not strictly increasing.")

    edge_gaps = np.diff(timestamp_seconds)
    all_markov_edge_gaps.extend(edge_gaps.tolist())
    valid_edges = (edge_gaps > 0) & (edge_gaps <= MAX_GAP_SECONDS)
    abnormal_edges = edge_gaps > MAX_GAP_SECONDS

    # Cumulative observed-time coordinate. Long observation gaps add
    # zero exposure; valid adjacent intervals add their elapsed seconds.
    cumulative_exposure = np.zeros(len(seq), dtype=float)
    segment_id = np.zeros(len(seq), dtype=int)

    for i, gap in enumerate(edge_gaps, start=1):
        if valid_edges[i - 1]:
            cumulative_exposure[i] = cumulative_exposure[i - 1] + gap
            segment_id[i] = segment_id[i - 1]
        elif abnormal_edges[i - 1]:
            cumulative_exposure[i] = cumulative_exposure[i - 1]
            segment_id[i] = segment_id[i - 1] + 1
            observation_gap_records.append({
                "session_id": session_id,
                "previous_sequence": int(seq[i - 1]),
                "current_sequence": int(seq[i]),
                "previous_timestamp": timestamps[i - 1],
                "current_timestamp": timestamps[i],
                "gap_seconds": float(gap),
                "threshold_seconds": MAX_GAP_SECONDS,
                "reason": "Observation gap exceeds threshold",
            })
        else:
            raise ValueError(
                f"{session_id}: non-positive timestamp interval at "
                f"{seq[i - 1]}->{seq[i]}."
            )

    exposure_seconds = float(np.sum(edge_gaps[valid_edges]))
    wall_span_seconds = float(timestamp_seconds[-1] - timestamp_seconds[0])
    excluded_gap_seconds = float(np.sum(edge_gaps[abnormal_edges]))

    # Fail fast on a millisecond/second scaling error. Each measurement
    # session is about five minutes; observed exposure must be in seconds.
    if not (250.0 <= exposure_seconds <= 330.0):
        raise ValueError(
            f"{session_id}: impossible observed exposure {exposure_seconds:.6f} s. "
            "Expected approximately 276-299 seconds; verify timestamp unit conversion."
        )
    if not np.isclose(
        exposure_seconds + excluded_gap_seconds,
        wall_span_seconds,
        atol=1e-6,
    ):
        raise ValueError(
            f"{session_id}: exposure decomposition does not equal wall span."
        )

    sequence_to_index = {int(s): i for i, s in enumerate(seq)}
    sequence_to_timestamp = {
        int(s): timestamps[i] for i, s in enumerate(seq)
    }
    sequence_to_exposure = {
        int(s): float(cumulative_exposure[i]) for i, s in enumerate(seq)
    }
    sequence_to_segment = {
        int(s): int(segment_id[i]) for i, s in enumerate(seq)
    }

    # Map event onsets to Markov timestamps and compressed observed time.
    event_axes = []
    for row in session_events.itertuples(index=False):
        event_seq = int(row.start_seq)
        if event_seq not in sequence_to_index:
            raise ValueError(
                f"{session_id}: event sequence {event_seq} is absent from Markov data."
            )

        markov_time = sequence_to_timestamp[event_seq]
        event_time = pd.Timestamp(row.event_timestamp)
        timestamp_difference = abs(
            (event_time - markov_time).total_seconds()
        )
        if timestamp_difference > 0.002:
            raise ValueError(
                f"{session_id} sequence {event_seq}: event and Markov timestamps "
                f"differ by {timestamp_difference:.6f} seconds."
            )

        event_axes.append({
            "session_id": session_id,
            "location_id": str(row.location_id),
            "time_slot": str(row.time_slot),
            "start_seq": event_seq,
            "event_timestamp": event_time,
            "exposure_time_sec": sequence_to_exposure[event_seq],
            "observation_segment": sequence_to_segment[event_seq],
        })

    event_axis_df = pd.DataFrame(event_axes)
    if not event_axis_df.empty:
        event_axis_records.extend(event_axes)

    event_positions = (
        event_axis_df["exposure_time_sec"].to_numpy(dtype=float)
        if not event_axis_df.empty
        else np.array([], dtype=float)
    )

    # Extract timestamp interarrivals only within the same observed segment.
    session_interarrivals = []
    event_rows = list(event_axis_df.itertuples(index=False))

    for pair_index in range(1, len(event_rows)):
        previous = event_rows[pair_index - 1]
        current = event_rows[pair_index]

        elapsed_seconds = (
            current.event_timestamp - previous.event_timestamp
        ).total_seconds()

        if previous.observation_segment != current.observation_segment:
            excluded_intervals.append({
                "session_id": session_id,
                "location_id": current.location_id,
                "time_slot": current.time_slot,
                "previous_start_seq": int(previous.start_seq),
                "current_start_seq": int(current.start_seq),
                "previous_timestamp": previous.event_timestamp,
                "current_timestamp": current.event_timestamp,
                "elapsed_wall_seconds": float(elapsed_seconds),
                "reason": "Interval crosses observation gap",
            })
            continue

        if not np.isfinite(elapsed_seconds) or elapsed_seconds <= 0:
            raise ValueError(
                f"{session_id}: invalid timestamp interarrival "
                f"{previous.start_seq}->{current.start_seq}: {elapsed_seconds}"
            )

        interval_record = {
            "session_id": session_id,
            "location_id": current.location_id,
            "time_slot": current.time_slot,
            "previous_start_seq": int(previous.start_seq),
            "current_start_seq": int(current.start_seq),
            "previous_timestamp": previous.event_timestamp,
            "current_timestamp": current.event_timestamp,
            "interarrival_sec": float(elapsed_seconds),
        }
        session_interarrivals.append(float(elapsed_seconds))
        all_interarrival_records.append(interval_record)

    location_id = (
        str(session_events["location_id"].iloc[0])
        if not session_events.empty
        else "Unknown"
    )
    time_slot = (
        str(session_events["time_slot"].iloc[0])
        if not session_events.empty
        else infer_time_slot(session_id)
    )

    test_result = conditional_uniformity_test(
        event_positions,
        exposure_seconds=exposure_seconds,
        n_simulations=N_SIMULATIONS,
        rng=rng,
    )

    n_events = int(len(session_events))
    intervals_array = np.asarray(session_interarrivals, dtype=float)
    n_intervals = int(len(intervals_array))

    mean_gap = (
        float(np.mean(intervals_array))
        if n_intervals > 0
        else np.nan
    )
    std_gap = (
        float(np.std(intervals_array, ddof=1))
        if n_intervals >= 2
        else np.nan
    )
    cv_gap = (
        float(std_gap / mean_gap)
        if n_intervals >= 2 and mean_gap > 0
        else np.nan
    )

    rate_per_min_exposure = (
        n_events / (exposure_seconds / 60.0)
        if exposure_seconds > 0
        else np.nan
    )
    rate_per_min_nominal = n_events / SESSION_MINUTES_NOMINAL

    session_results.append({
        "session_id": session_id,
        "location_id": location_id,
        "time_slot": time_slot,
        "observed_ticks": int(len(session_markov)),
        "wall_span_sec": wall_span_seconds,
        "observed_exposure_sec": exposure_seconds,
        "excluded_gap_sec": excluded_gap_seconds,
        "excluded_gap_count": int(np.sum(abnormal_edges)),
        "disconnect_events": n_events,
        "rate_per_min": rate_per_min_exposure,
        "rate_per_min_exposure_adjusted": rate_per_min_exposure,
        "rate_per_min_nominal_5min": rate_per_min_nominal,
        "n_interarrival": n_intervals,
        "mean_interarrival_sec": mean_gap,
        "std_interarrival_sec": std_gap,
        "interarrival_cv": cv_gap,
        "ks_statistic": test_result["ks_statistic"],
        "monte_carlo_p_value": test_result["monte_carlo_p_value"],
        "conditional_uniformity_n_events": test_result["n_events"],
        "timing_basis": "Timestamp elapsed seconds on compressed observed-time axis",
    })

    exposure_records.append({
        "session_id": session_id,
        "location_id": location_id,
        "time_slot": time_slot,
        "observations": int(len(session_markov)),
        "start_timestamp": timestamps[0],
        "end_timestamp": timestamps[-1],
        "wall_span_sec": wall_span_seconds,
        "observed_exposure_sec": exposure_seconds,
        "excluded_gap_sec": excluded_gap_seconds,
        "excluded_gap_count": int(np.sum(abnormal_edges)),
    })

    print(
        f"[{session_index:02d}/{len(session_ids)}] {session_id}: "
        f"events={n_events}, exposure={exposure_seconds:.3f}s, "
        f"valid_interarrivals={n_intervals}, "
        f"conditional_p={test_result['monte_carlo_p_value']}"
    )


# ============================================================
# 4. BUILD AND SAVE INTERARRIVAL / EXPOSURE AUDITS
# ============================================================

session_df = pd.DataFrame(session_results)
exposure_df = pd.DataFrame(exposure_records)
event_axis_df = pd.DataFrame(event_axis_records)
interarrival_df = pd.DataFrame(all_interarrival_records)
excluded_interval_df = pd.DataFrame(excluded_intervals)
observation_gap_df = pd.DataFrame(observation_gap_records)

session_df["holm_adjusted_p_value"] = holm_correction(
    session_df["monte_carlo_p_value"].to_numpy(dtype=float)
)
session_df["session_interpretation"] = np.where(
    session_df["holm_adjusted_p_value"].isna(),
    "Insufficient observations",
    np.where(
        session_df["holm_adjusted_p_value"] < ALPHA,
        "Reject homogeneous timing",
        "Fail to reject homogeneous timing",
    ),
)

session_df.to_csv(OUTPUT_DIR / "step19_by_session.csv", index=False)
exposure_df.to_csv(OUTPUT_DIR / "step19_observation_exposure_by_session.csv", index=False)
event_axis_df.to_csv(OUTPUT_DIR / "step19_event_times_on_observed_axis.csv", index=False)
interarrival_df.to_csv(OUTPUT_DIR / "step19_timestamp_interarrival_observations.csv", index=False)
excluded_interval_df.to_csv(OUTPUT_DIR / "step19_excluded_interarrival_intervals.csv", index=False)
observation_gap_df.to_csv(OUTPUT_DIR / "step19_abnormal_observation_gaps.csv", index=False)


# ============================================================
# 5. SESSION-LEVEL MULTIPLE TESTING AND LOCATION SUMMARY
# ============================================================

location_df = (
    session_df.groupby("location_id")
    .agg(
        sessions=("session_id", "count"),
        total_disconnects=("disconnect_events", "sum"),
        mean_disconnects=("disconnect_events", "mean"),
        mean_observed_exposure_sec=("observed_exposure_sec", "mean"),
        mean_rate_per_min=("rate_per_min", "mean"),
        mean_rate_per_min_nominal_5min=("rate_per_min_nominal_5min", "mean"),
        mean_interarrival_sec=("mean_interarrival_sec", "mean"),
        mean_interarrival_cv=("interarrival_cv", "mean"),
        mean_ks_statistic=("ks_statistic", "mean"),
    )
    .reset_index()
)
location_df.to_csv(OUTPUT_DIR / "step19_by_location.csv", index=False)


# ============================================================
# 6. MORNING VS AFTERNOON
# ============================================================

time_results = {}

time_df = session_df[
    session_df["time_slot"].str.lower().isin(["morning", "afternoon"])
].copy()

rate_pivot = time_df.pivot_table(
    index="location_id",
    columns="time_slot",
    values="rate_per_min",
    aggfunc="mean",
)
rate_pivot.columns = [str(col).lower() for col in rate_pivot.columns]

if "morning" in rate_pivot.columns and "afternoon" in rate_pivot.columns:
    paired = rate_pivot.dropna(subset=["morning", "afternoon"]).copy()
    morning = paired["morning"].to_numpy(dtype=float)
    afternoon = paired["afternoon"].to_numpy(dtype=float)
    differences = morning - afternoon

    if len(paired) >= 2 and not np.allclose(differences, 0):
        wilcoxon_result = stats.wilcoxon(
            morning,
            afternoon,
            zero_method=WILCOXON_ZERO_METHOD,
            correction=WILCOXON_CORRECTION,
            alternative="two-sided",
            method=WILCOXON_METHOD,
        )
        wilcoxon_statistic = float(wilcoxon_result.statistic)
        wilcoxon_p = float(wilcoxon_result.pvalue)
    else:
        wilcoxon_statistic = np.nan
        wilcoxon_p = np.nan

    time_results = {
        "paired_locations": len(paired),
        "morning_mean_rate": float(np.mean(morning)) if len(morning) else np.nan,
        "afternoon_mean_rate": float(np.mean(afternoon)) if len(afternoon) else np.nan,
        "mean_rate_difference_morning_minus_afternoon": (
            float(np.mean(differences)) if len(differences) else np.nan
        ),
        "wilcoxon_statistic": wilcoxon_statistic,
        "wilcoxon_p_value": wilcoxon_p,
        "wilcoxon_zero_method": WILCOXON_ZERO_METHOD,
        "wilcoxon_method": WILCOXON_METHOD,
        "wilcoxon_continuity_correction": WILCOXON_CORRECTION,
        "rate_basis": "Events per observed exposure minute",
        "test_note": (
            "Two-sided approximate Wilcoxon signed-rank test on paired "
            "exposure-adjusted event rates; zero_method=wilcox; "
            "continuity correction disabled."
        ),
    }
    paired.to_csv(OUTPUT_DIR / "step19_morning_afternoon_paired.csv")
else:
    time_results = {"note": "Morning or Afternoon paired data unavailable"}

pd.DataFrame([time_results]).to_csv(
    OUTPUT_DIR / "step19_time_comparison.csv",
    index=False,
)


# ============================================================
# 7. BETWEEN-SESSION COUNT HETEROGENEITY
# ============================================================

counts = session_df["disconnect_events"].to_numpy(dtype=float)
mean_count = float(np.mean(counts))
variance_count = float(np.var(counts, ddof=1))
fano_session = variance_count / mean_count if mean_count > 0 else np.nan

heterogeneity_summary = pd.DataFrame([{
    "number_of_sessions": len(counts),
    "mean_events_per_session": mean_count,
    "variance_events_per_session": variance_count,
    "fano_factor_between_sessions": fano_session,
    "interpretation": (
        "Between-session count overdispersion"
        if fano_session > 1
        else "No observed between-session count overdispersion"
    ),
    "note": (
        "Descriptive Fano factor on event counts. Session exposure is "
        "reported separately; L08_PUB_MOR has reduced observed exposure."
    ),
}])
heterogeneity_summary.to_csv(
    OUTPUT_DIR / "step19_between_session_heterogeneity.csv",
    index=False,
)


# ============================================================
# 8. LOCATION RATE HETEROGENEITY TEST
# ============================================================

location_groups = []
for location_id, group in session_df.groupby("location_id"):
    values = group["rate_per_min"].dropna().to_numpy(dtype=float)
    if len(values) > 0:
        location_groups.append(values)

if len(location_groups) >= 2:
    kruskal_result = stats.kruskal(*location_groups)
    location_test = {
        "test": "Kruskal-Wallis",
        "number_of_locations": len(location_groups),
        "statistic": float(kruskal_result.statistic),
        "p_value": float(kruskal_result.pvalue),
        "interpretation": (
            "Evidence of location-level exposure-adjusted rate differences"
            if kruskal_result.pvalue < ALPHA
            else "Insufficient evidence of location-level exposure-adjusted rate differences"
        ),
        "note": (
            "Exploratory comparison of exposure-adjusted event rates; "
            "only two sessions per location."
        ),
        "rate_basis": "Events per observed exposure minute",
    }
else:
    location_test = {
        "test": "Kruskal-Wallis",
        "number_of_locations": len(location_groups),
        "statistic": np.nan,
        "p_value": np.nan,
        "interpretation": "Insufficient groups",
    }

pd.DataFrame([location_test]).to_csv(
    OUTPUT_DIR / "step19_location_rate_test.csv",
    index=False,
)


# ============================================================
# 9. OVERALL SUMMARY
# ============================================================

valid_tests = session_df.dropna(subset=["holm_adjusted_p_value"])
rejected_sessions = int(
    (valid_tests["holm_adjusted_p_value"] < ALPHA).sum()
)

total_event_pairs = int(
    sum(max(int(n) - 1, 0) for n in session_df["disconnect_events"])
)
total_valid_interarrivals = int(len(interarrival_df))
total_excluded_intervals = int(len(excluded_interval_df))
total_exposure_seconds = float(session_df["observed_exposure_sec"].sum())
total_excluded_gap_seconds = float(session_df["excluded_gap_sec"].sum())

overall_summary = pd.DataFrame([{
    "sessions": len(session_df),
    "locations": session_df["location_id"].nunique(),
    "total_disconnect_events": int(session_df["disconnect_events"].sum()),
    "total_expected_adjacent_event_pairs": total_event_pairs,
    "total_valid_timestamp_interarrivals": total_valid_interarrivals,
    "excluded_interarrival_intervals": total_excluded_intervals,
    "total_observed_exposure_sec": total_exposure_seconds,
    "total_excluded_observation_gap_sec": total_excluded_gap_seconds,
    "sessions_with_abnormal_observation_gaps": int(
        (session_df["excluded_gap_count"] > 0).sum()
    ),
    "sessions_with_valid_test": len(valid_tests),
    "sessions_rejecting_homogeneous_timing_after_holm": rejected_sessions,
    "sessions_not_rejecting_after_holm": len(valid_tests) - rejected_sessions,
    "mean_events_per_5min_nominal_session": mean_count,
    "variance_events_per_5min_nominal_session": variance_count,
    "between_session_fano_factor": fano_session,
    "location_rate_test_p_value": location_test["p_value"],
    "conditional_uniformity_time_basis": (
        "Timestamp elapsed seconds on concatenated observed exposure; "
        f"gaps > {MAX_GAP_SECONDS} seconds excluded"
    ),
    "rate_basis": "Events per observed exposure minute",
}])
overall_summary.to_csv(
    OUTPUT_DIR / "step19_overall_summary.csv",
    index=False,
)


# ============================================================
# 10. CONSISTENCY CHECKS
# ============================================================

event_axis_match_count = int(len(event_axis_df))
timestamp_mismatches = 0
if not event_axis_df.empty:
    event_key_check = events.merge(
        event_axis_df[["session_id", "start_seq"]],
        on=["session_id", "start_seq"],
        how="left",
        indicator=True,
    )
    timestamp_mismatches = int((event_key_check["_merge"] != "both").sum())

checks = [
    (
        "Timestamp unit sanity: median Markov interval is approximately one second",
        bool(
            np.isfinite(np.asarray(all_markov_edge_gaps, dtype=float)).all()
            and 0.95 <= float(np.median(all_markov_edge_gaps)) <= 1.05
        ),
        f"median_positive_sampling_interval={np.median(all_markov_edge_gaps):.6f} seconds",
    ),
    (
        "Expected project session count",
        len(session_df) == EXPECTED_SESSIONS,
        f"observed={len(session_df)}; expected={EXPECTED_SESSIONS}",
    ),
    (
        "Expected project disconnect event count",
        int(session_df["disconnect_events"].sum()) == EXPECTED_EVENTS,
        f"observed={int(session_df['disconnect_events'].sum())}; expected={EXPECTED_EVENTS}",
    ),
    (
        "Expected timestamp interarrival accounting",
        total_event_pairs == EXPECTED_ADJACENT_PAIRS
        and total_valid_interarrivals == EXPECTED_VALID_INTERARRIVALS
        and total_excluded_intervals == EXPECTED_EXCLUDED_INTERARRIVALS,
        (
            f"pairs={total_event_pairs}; valid={total_valid_interarrivals}; "
            f"excluded={total_excluded_intervals}"
        ),
    ),
    (
        "Expected observation-gap count",
        len(observation_gap_df) == EXPECTED_ABNORMAL_GAPS,
        f"observed={len(observation_gap_df)}; expected={EXPECTED_ABNORMAL_GAPS}",
    ),
    (
        "Expected total observed exposure in seconds",
        np.isclose(total_exposure_seconds, EXPECTED_TOTAL_EXPOSURE_SEC, atol=0.01),
        f"observed={total_exposure_seconds:.6f}; expected={EXPECTED_TOTAL_EXPOSURE_SEC:.6f}",
    ),
    (
        "Expected total excluded observation gap in seconds",
        np.isclose(total_excluded_gap_seconds, EXPECTED_TOTAL_EXCLUDED_GAP_SEC, atol=0.01),
        f"observed={total_excluded_gap_seconds:.6f}; expected={EXPECTED_TOTAL_EXCLUDED_GAP_SEC:.6f}",
    ),
    (
        "Event and Markov session IDs match",
        event_sessions == markov_sessions,
        f"events={len(event_sessions)}, markov={len(markov_sessions)}",
    ),
    (
        "Exactly 300 Markov observations per session",
        invalid_coverage.empty,
        f"invalid_sessions={len(invalid_coverage)}",
    ),
    (
        "All event positions within sequence 1..300",
        invalid_positions.empty,
        f"invalid_rows={len(invalid_positions)}",
    ),
    (
        "No duplicate event session/sequence keys",
        not duplicate_event_keys.any(),
        f"duplicate_rows={int(duplicate_event_keys.sum())}",
    ),
    (
        "No duplicate Markov session/sequence keys",
        not duplicate_markov_keys.any(),
        f"duplicate_rows={int(duplicate_markov_keys.sum())}",
    ),
    (
        "All event onsets match Markov timestamps",
        timestamp_mismatches == 0 and event_axis_match_count == len(events),
        f"mapped={event_axis_match_count}/{len(events)}, unmatched={timestamp_mismatches}",
    ),
    (
        "Observed exposure plus excluded gaps equals wall-clock span",
        np.allclose(
            exposure_df["observed_exposure_sec"] + exposure_df["excluded_gap_sec"],
            exposure_df["wall_span_sec"],
            atol=1e-6,
        ),
        (
            f"total_exposure={total_exposure_seconds:.6f}; "
            f"total_excluded={total_excluded_gap_seconds:.6f}; "
            f"total_wall_span={exposure_df['wall_span_sec'].sum():.6f}"
        ),
    ),
    (
        "All retained timestamp interarrivals are finite and positive",
        (
            np.isfinite(interarrival_df["interarrival_sec"]).all()
            and (interarrival_df["interarrival_sec"] > 0).all()
        ) if not interarrival_df.empty else False,
        f"valid_interarrivals={total_valid_interarrivals}",
    ),
    (
        "Valid plus excluded intervals equal adjacent event pairs",
        total_valid_interarrivals + total_excluded_intervals == total_event_pairs,
        (
            f"valid={total_valid_interarrivals}; excluded={total_excluded_intervals}; "
            f"adjacent_pairs={total_event_pairs}"
        ),
    ),
    (
        "Session output count matches Markov sessions",
        len(session_df) == len(markov_sessions),
        f"output={len(session_df)}, input={len(markov_sessions)}",
    ),
    (
        "Session event total matches event rows",
        int(session_df["disconnect_events"].sum()) == len(events),
        f"session_total={int(session_df['disconnect_events'].sum())}, event_rows={len(events)}",
    ),
    (
        "Session interarrival total matches interval audit",
        int(session_df["n_interarrival"].sum()) == total_valid_interarrivals,
        (
            f"session_total={int(session_df['n_interarrival'].sum())}; "
            f"interval_file={total_valid_interarrivals}"
        ),
    ),
]

checks_df = pd.DataFrame(checks, columns=["check", "passed", "detail"])
checks_df.to_csv(
    OUTPUT_DIR / "step19_consistency_checks.csv",
    index=False,
)


# ============================================================
# 11. PLOTS
# ============================================================

plot_location = location_df.sort_values("location_id")

plt.figure(figsize=(11, 6))
plt.bar(plot_location["location_id"], plot_location["mean_rate_per_min"])
plt.xlabel("Location")
plt.ylabel("Disconnect events per observed minute")
plt.title("Mean Exposure-Adjusted Disconnect Rate by Location")
plt.tight_layout()
plt.savefig(OUTPUT_DIR / "disconnect_rate_by_location.png", dpi=300)
plt.close()

plot_session = session_df.sort_values("session_id")

plt.figure(figsize=(14, 6))
plt.bar(plot_session["session_id"], plot_session["rate_per_min"])
plt.xticks(rotation=90)
plt.xlabel("Session")
plt.ylabel("Disconnect events per observed minute")
plt.title("Exposure-Adjusted Disconnect Rate by Session")
plt.tight_layout()
plt.savefig(OUTPUT_DIR / "disconnect_rate_by_session.png", dpi=300)
plt.close()

plt.figure(figsize=(14, 6))
plt.bar(plot_session["session_id"], plot_session["holm_adjusted_p_value"])
plt.axhline(
    y=ALPHA,
    linestyle="--",
    label="Holm-adjusted alpha = 0.05",
)
plt.xticks(rotation=90)
plt.xlabel("Session")
plt.ylabel("Holm-adjusted Monte Carlo p-value")
plt.title("Conditional Event-Time Uniformity on Observed Exposure")
plt.legend()
plt.tight_layout()
plt.savefig(OUTPUT_DIR / "conditional_uniformity_pvalues.png", dpi=300)
plt.close()

if not interarrival_df.empty:
    plt.figure(figsize=(9, 6))
    plt.hist(
        interarrival_df["interarrival_sec"].to_numpy(dtype=float),
        bins=30,
        density=True,
        alpha=0.75,
        edgecolor="black",
        linewidth=0.4,
    )
    plt.xlabel("Timestamp interarrival (seconds)")
    plt.ylabel("Density")
    plt.title("Timestamp-Based Interarrival Distribution")
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "timestamp_interarrival_histogram.png", dpi=300)
    plt.close()


# ============================================================
# 12. PRINT RESULTS AND FINAL VALIDATION
# ============================================================

print("\n" + "=" * 76)
print("OBSERVATION EXPOSURE SUMMARY")
print("=" * 76)
print(exposure_df.to_string(index=False))

print("\n" + "=" * 76)
print("SESSION-LEVEL TIMESTAMP CONDITIONAL UNIFORMITY")
print("=" * 76)
print(
    session_df[
        [
            "session_id",
            "location_id",
            "time_slot",
            "disconnect_events",
            "observed_exposure_sec",
            "rate_per_min",
            "n_interarrival",
            "mean_interarrival_sec",
            "interarrival_cv",
            "ks_statistic",
            "monte_carlo_p_value",
            "holm_adjusted_p_value",
            "session_interpretation",
        ]
    ].to_string(index=False)
)

print("\n" + "=" * 76)
print("LOCATION-LEVEL SUMMARY")
print("=" * 76)
print(location_df.to_string(index=False))

print("\n" + "=" * 76)
print("MORNING VS AFTERNOON")
print("=" * 76)
print(pd.DataFrame([time_results]).to_string(index=False))

print("\n" + "=" * 76)
print("BETWEEN-SESSION COUNT HETEROGENEITY")
print("=" * 76)
print(heterogeneity_summary.to_string(index=False))

print("\n" + "=" * 76)
print("LOCATION RATE TEST")
print("=" * 76)
print(pd.DataFrame([location_test]).to_string(index=False))

print("\n" + "=" * 76)
print("OVERALL SUMMARY")
print("=" * 76)
print(overall_summary.to_string(index=False))

print("\n" + "=" * 76)
print("CONSISTENCY CHECKS")
print("=" * 76)
print(checks_df.to_string(index=False))

if not checks_df["passed"].all():
    failed = checks_df.loc[~checks_df["passed"]]
    raise RuntimeError(
        "One or more Step 19 timestamp-based consistency checks failed:\n"
        + failed.to_string(index=False)
    )

print("\n" + "=" * 76)
print("STEP 19 TIMESTAMP-BASED COMPLETED - ALL CHECKS PASSED")
print("=" * 76)
print(f"Output directory: {OUTPUT_DIR}")
