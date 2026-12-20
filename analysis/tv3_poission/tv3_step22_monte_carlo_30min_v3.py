from __future__ import annotations

"""
STEP 22 - MONTE CARLO SIMULATION OF 30-MINUTE WIFI CONTINUITY (V3)
UIT WIFI STABILITY RESEARCH - TV3

Version 3.0 improvements:
- Uses leave-one-location-out pooled transition rows as prior centers.
- Applies Dirichlet partial pooling instead of replacing an empty location row
  with a pooled row while leaving all other rows as raw MLEs.
- Uses a transparent prior concentration (tau=20 outgoing transitions per row).
- Performs sensitivity analysis at tau = 5, 20, and 50.
- Calculates exact survival probabilities on a scaled/log domain.
- Draws transition matrices from Dirichlet posteriors for 95% uncertainty
  intervals on the log10 probability scale.
- Retains 100,000 path simulations per location and start scenario as a
  simulation-resolution diagnostic; tiny probabilities will generally yield
  zero observed survivors and must be interpreted using exact Markov values.

The result is model-based extrapolation from two 5-minute sessions per
location, not direct observation of a 30-minute session.
"""

from pathlib import Path
import math
import sys
import traceback

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


# ============================================================
# 1. CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parents[1]
INPUT_FILE = ROOT / "data" / "processed" / "wifi_markov_internet.csv"
OUTPUT_DIR = ROOT / "results" / "tv3_step22_monte_carlo_30min_v3"

STATES = ["Good", "Fair", "Weak", "Disconnected"]
STATE_TO_INDEX = {state: i for i, state in enumerate(STATES)}
CONNECTED_STATES = STATES[:3]
DISCONNECTED_INDEX = STATE_TO_INDEX["Disconnected"]

DURATION_SECONDS = 1800
N_SIMULATIONS = 100_000
N_POSTERIOR_DRAWS = 1_000
RANDOM_SEED = 42
MAX_GAP_SECONDS = 1.5
EXPECTED_ROWS = 9000
EXPECTED_SESSIONS = 30
EXPECTED_LOCATIONS = 15
EXPECTED_ROWS_PER_SESSION = 300
EXPECTED_VALID_TRANSITIONS = 8969
EXPECTED_ABNORMAL_CONSECUTIVE_GAPS = 1
EXPECTED_SESSIONS_PER_LOCATION = 2

# Primary shrinkage strength and sensitivity values.
# tau represents the effective number of pooled prior transitions per source row.
PRIMARY_TAU = 20.0
TAU_SENSITIVITY = [5.0, 20.0, 50.0]
JEFFREYS_PSEUDOCOUNT = 0.5


# ============================================================
# 2. HELPERS
# ============================================================

def add_check(checks: list[dict], name: str, passed: bool, detail: str) -> None:
    checks.append({"check": name, "passed": bool(passed), "detail": str(detail)})


def normalize_probability_row(row: np.ndarray) -> np.ndarray:
    row = np.asarray(row, dtype=float)
    if row.ndim != 1 or not np.isfinite(row).all() or (row < 0).any():
        raise ValueError(f"Invalid probability row: {row}")
    total = float(row.sum())
    if total <= 0:
        raise ValueError(f"Cannot normalize zero-sum probability row: {row}")
    return row / total


def exact_log_survival_probability(
    transition_matrix: np.ndarray,
    initial_distribution: np.ndarray,
    duration_seconds: int,
) -> float:
    """Return ln P(no Disconnected during t=0,...,duration) via scaled powers."""
    q = np.asarray(
        transition_matrix[:DISCONNECTED_INDEX, :DISCONNECTED_INDEX],
        dtype=np.float64,
    ).copy()
    alpha = np.asarray(initial_distribution[:DISCONNECTED_INDEX], dtype=np.float64).copy()

    if duration_seconds < 0:
        raise ValueError("duration_seconds must be non-negative")
    if not np.isfinite(q).all() or not np.isfinite(alpha).all():
        raise ValueError("Non-finite transition matrix or initial distribution")
    if (q < 0).any() or (alpha < 0).any():
        raise ValueError("Negative probability encountered")
    if alpha.size == 0 or float(alpha.max()) <= 0:
        return -math.inf

    alpha_scale = float(alpha.max())
    alpha = alpha / alpha_scale
    alpha_log_scale = math.log(alpha_scale)

    base_scale = float(q.max()) if q.size else 0.0
    if base_scale <= 0.0:
        if duration_seconds == 0:
            return alpha_log_scale + math.log(float(alpha.sum()))
        return -math.inf
    base = q / base_scale
    base_log_scale = math.log(base_scale)

    result = np.eye(DISCONNECTED_INDEX, dtype=np.float64)
    result_log_scale = 0.0
    exponent = int(duration_seconds)

    while exponent > 0:
        if exponent & 1:
            product = result @ base
            scale = float(product.max())
            if scale <= 0.0:
                return -math.inf
            result = product / scale
            result_log_scale += base_log_scale + math.log(scale)

        exponent >>= 1
        if exponent:
            product = base @ base
            scale = float(product.max())
            if scale <= 0.0:
                return -math.inf
            base = product / scale
            base_log_scale = 2.0 * base_log_scale + math.log(scale)

    scaled_probability = float(alpha @ result @ np.ones(DISCONNECTED_INDEX))
    if scaled_probability <= 0.0:
        return -math.inf

    log_probability = (
        alpha_log_scale + result_log_scale + math.log(scaled_probability)
    )
    return min(0.0, float(log_probability))


def log10_probability(log_probability: float) -> float:
    return float(log_probability / math.log(10.0)) if np.isfinite(log_probability) else -math.inf


def safe_probability_from_log10(log10_probability_value: float) -> float:
    """Represent as float where possible; otherwise return 0 while retaining log10."""
    if not np.isfinite(log10_probability_value):
        return 0.0
    smallest_log10 = math.log10(np.nextafter(0.0, 1.0))
    if log10_probability_value < smallest_log10:
        return 0.0
    return float(10.0 ** log10_probability_value)


def wilson_interval(successes: int, trials: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if trials <= 0:
        return np.nan, np.nan
    p_hat = successes / trials
    z2 = z * z
    denom = 1.0 + z2 / trials
    center = (p_hat + z2 / (2.0 * trials)) / denom
    half = z * math.sqrt(
        (p_hat * (1.0 - p_hat) / trials) + z2 / (4.0 * trials * trials)
    ) / denom
    return max(0.0, center - half), min(1.0, center + half)


def simulate_survival(
    transition_matrix: np.ndarray,
    initial_distribution: np.ndarray,
    duration_seconds: int,
    n_simulations: int,
    rng: np.random.Generator,
) -> tuple[int, int]:
    """Simulate paths; a path fails if Disconnected occurs at t=0 or any later tick."""
    initial_states = rng.choice(len(STATES), size=n_simulations, p=initial_distribution)
    active_states = initial_states[initial_states != DISCONNECTED_INDEX]
    cumulative = np.cumsum(transition_matrix, axis=1)
    cumulative[:, -1] = 1.0

    for _ in range(duration_seconds):
        if active_states.size == 0:
            break
        uniforms = rng.random(active_states.size)
        row_cdf = cumulative[active_states]
        next_states = (uniforms[:, None] > row_cdf).sum(axis=1).astype(np.int8)
        active_states = next_states[next_states != DISCONNECTED_INDEX]

    survived = int(active_states.size)
    return survived, int(n_simulations - survived)


def build_pooled_prior(
    pooled_counts: np.ndarray,
    location_counts: np.ndarray,
    tau: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Create LOO pooled prior and Dirichlet posterior-mean rows for one location.

    For source state r, the prior center is calculated from all other locations:
      p_pool(-loc,r) = (counts_other + Jeffreys) / sum(counts_other + Jeffreys)
    Posterior mean row:
      (local_counts + tau * p_pool) / (local_n + tau)

    Returns matrix, prior-center matrix and local-data weights by source row.
    """
    n_states = len(STATES)
    matrix = np.zeros((n_states, n_states), dtype=float)
    prior_center = np.zeros((n_states, n_states), dtype=float)
    local_weights = np.zeros(n_states, dtype=float)

    for i in range(n_states):
        local_row = location_counts[i].astype(float)
        other_row = (pooled_counts[i].astype(float) - local_row)
        if (other_row < 0).any():
            raise ValueError("Leave-one-location-out pooled counts became negative")
        prior = normalize_probability_row(
            other_row + JEFFREYS_PSEUDOCOUNT
        )
        n_local = float(local_row.sum())
        alpha = local_row + tau * prior
        matrix[i] = normalize_probability_row(alpha)
        prior_center[i] = prior
        local_weights[i] = n_local / (n_local + tau)

    return matrix, prior_center, local_weights


def posterior_probability_intervals(
    location_count_matrix: np.ndarray,
    prior_center: np.ndarray,
    observed_state_counts: np.ndarray,
    tau: float,
    n_draws: int,
    duration_seconds: int,
    rng: np.random.Generator,
) -> dict[str, tuple[float, float, float]]:
    """Draw Markov rows from Dirichlet posteriors and return log10 percentile intervals."""
    n_states = len(STATES)
    good_start = np.array([1.0, 0.0, 0.0, 0.0])
    initial_alpha = observed_state_counts.astype(float) + JEFFREYS_PSEUDOCOUNT
    initial_mean = normalize_probability_row(initial_alpha)

    good_values = np.empty(n_draws, dtype=float)
    mix_values = np.empty(n_draws, dtype=float)

    alpha_rows = [
        location_count_matrix[i].astype(float) + tau * prior_center[i]
        for i in range(n_states)
    ]

    for b in range(n_draws):
        draw_matrix = np.vstack([
            rng.dirichlet(alpha_rows[i]) for i in range(n_states)
        ])
        draw_initial_mix = rng.dirichlet(initial_alpha)

        good_log = exact_log_survival_probability(
            draw_matrix, good_start, duration_seconds
        )
        mix_log = exact_log_survival_probability(
            draw_matrix, draw_initial_mix, duration_seconds
        )
        good_values[b] = log10_probability(good_log)
        mix_values[b] = log10_probability(mix_log)

    def interval(values: np.ndarray) -> tuple[float, float, float]:
        return (
            float(np.quantile(values, 0.50)),
            float(np.quantile(values, 0.025)),
            float(np.quantile(values, 0.975)),
        )

    return {
        "start_good": interval(good_values),
        "start_observed_state_mix": interval(mix_values),
    }


def save_csv(frame: pd.DataFrame, filename: str) -> Path:
    path = OUTPUT_DIR / filename
    frame.to_csv(path, index=False, encoding="utf-8-sig")
    return path


# ============================================================
# 3. LOAD AND VALIDATE DATA
# ============================================================

def main() -> int:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    checks: list[dict] = []
    rng = np.random.default_rng(RANDOM_SEED)

    print("=" * 76)
    print("STEP 22 - MONTE CARLO SIMULATION OF 30-MINUTE WIFI CONTINUITY (V3)")
    print("UIT WIFI STABILITY RESEARCH - TV3")
    print("=" * 76)

    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Input file not found: {INPUT_FILE}")

    df = pd.read_csv(INPUT_FILE)
    required_columns = ["timestamp", "session_id", "location_id", "sequence", "status", "ssid"]
    missing_columns = [column for column in required_columns if column not in df.columns]
    add_check(checks, "Required input columns exist", not missing_columns,
              f"Missing columns: {missing_columns if missing_columns else 'none'}")
    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")

    add_check(checks, "Raw observation count", len(df) == EXPECTED_ROWS,
              f"Observed={len(df)}; expected={EXPECTED_ROWS}")

    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df["sequence"] = pd.to_numeric(df["sequence"], errors="coerce")
    df["status"] = df["status"].astype("string").str.strip()
    df["ssid"] = df["ssid"].astype("string").str.strip()

    add_check(checks, "Timestamps parse", bool(df["timestamp"].notna().all()),
              f"Unparseable timestamps={int(df['timestamp'].isna().sum())}")
    add_check(checks, "Sequence values parse", bool(df["sequence"].notna().all()),
              f"Missing/unparseable sequence={int(df['sequence'].isna().sum())}")
    ssid_values = set(df["ssid"].dropna().unique())
    add_check(checks, "Only UIT Public SSID", ssid_values == {"UIT Public"},
              f"SSID values={sorted(ssid_values)}")

    unexpected_states = sorted(set(df["status"].dropna().unique()) - set(STATES))
    missing_states = sorted(set(STATES) - set(df["status"].dropna().unique()))
    add_check(checks, "Four expected states present", not unexpected_states and not missing_states,
              f"Unexpected={unexpected_states}; absent={missing_states}")
    if unexpected_states or missing_states:
        raise ValueError(f"Unexpected/missing states: {unexpected_states}/{missing_states}")
    if df[required_columns].isna().any().any():
        raise ValueError("Required fields contain missing values; inspect source CSV")

    df["sequence"] = df["sequence"].astype(int)
    df = df.sort_values(["session_id", "sequence"]).reset_index(drop=True)
    n_sessions = int(df["session_id"].nunique())
    n_locations = int(df["location_id"].nunique())
    locations = sorted(df["location_id"].astype(str).unique())

    add_check(checks, "Expected session count", n_sessions == EXPECTED_SESSIONS,
              f"Observed={n_sessions}; expected={EXPECTED_SESSIONS}")
    add_check(checks, "Expected location count", n_locations == EXPECTED_LOCATIONS,
              f"Observed={n_locations}; expected={EXPECTED_LOCATIONS}")

    rows_per_session = df.groupby("session_id").size()
    add_check(checks, "300 observations per session",
              bool((rows_per_session == EXPECTED_ROWS_PER_SESSION).all()),
              f"Min={int(rows_per_session.min())}; max={int(rows_per_session.max())}; sessions={len(rows_per_session)}")
    sessions_per_location = df.groupby("location_id")["session_id"].nunique()
    add_check(checks, "Two sessions per location",
              bool((sessions_per_location == EXPECTED_SESSIONS_PER_LOCATION).all()),
              f"Counts={sessions_per_location.to_dict()}")
    duplicate_keys = int(df.duplicated(["session_id", "sequence"]).sum())
    add_check(checks, "Unique sequence within session", duplicate_keys == 0,
              f"Duplicate session-sequence keys={duplicate_keys}")
    if duplicate_keys:
        raise ValueError("Duplicate (session_id, sequence) observations found")

    # ========================================================
    # 4. WITHIN-SESSION TRANSITION EXTRACTION
    # ========================================================

    grouped = df.groupby("session_id", sort=False)
    df["previous_status"] = grouped["status"].shift(1)
    df["previous_sequence"] = grouped["sequence"].shift(1)
    df["previous_timestamp"] = grouped["timestamp"].shift(1)
    df["sequence_gap"] = df["sequence"] - df["previous_sequence"]
    df["timestamp_gap_sec"] = (df["timestamp"] - df["previous_timestamp"]).dt.total_seconds()

    candidate_pairs = df[df["previous_status"].notna()].copy()
    consecutive_sequence = candidate_pairs["sequence_gap"].eq(1)
    valid_time_gap = (
        candidate_pairs["timestamp_gap_sec"].gt(0)
        & candidate_pairs["timestamp_gap_sec"].le(MAX_GAP_SECONDS)
    )
    valid_mask = consecutive_sequence & valid_time_gap
    valid_transitions = candidate_pairs.loc[valid_mask].copy()
    abnormal_consecutive = candidate_pairs.loc[consecutive_sequence & ~valid_time_gap].copy()
    nonconsecutive_pairs = candidate_pairs.loc[~consecutive_sequence].copy()

    add_check(checks, "Valid transition count", len(valid_transitions) == EXPECTED_VALID_TRANSITIONS,
              f"Observed={len(valid_transitions)}; expected={EXPECTED_VALID_TRANSITIONS}")
    add_check(checks, "One abnormal consecutive timestamp gap",
              len(abnormal_consecutive) == EXPECTED_ABNORMAL_CONSECUTIVE_GAPS,
              f"Observed={len(abnormal_consecutive)}; expected={EXPECTED_ABNORMAL_CONSECUTIVE_GAPS}")
    if len(valid_transitions) == 0:
        raise ValueError("No valid transitions remain")

    if "prev_status" in df.columns:
        source_prev = candidate_pairs["prev_status"].astype("string").str.strip()
        derived_prev = candidate_pairs["previous_status"].astype("string").str.strip()
        comparable = source_prev.notna() & source_prev.ne("")
        prev_mismatches = int((source_prev[comparable] != derived_prev[comparable]).sum())
    else:
        prev_mismatches = 0
    add_check(checks, "Stored prev_status agrees with prior row", prev_mismatches == 0,
              f"Mismatches among comparable pairs={prev_mismatches}")

    valid_transitions["from_state"] = valid_transitions["previous_status"].astype(str)
    valid_transitions["to_state"] = valid_transitions["status"].astype(str)

    # ========================================================
    # 5. COUNTS AND LEAVE-ONE-LOCATION-OUT POOLED COUNTS
    # ========================================================

    pooled_counts_df = pd.crosstab(
        valid_transitions["from_state"], valid_transitions["to_state"]
    ).reindex(index=STATES, columns=STATES, fill_value=0)
    pooled_counts = pooled_counts_df.to_numpy(dtype=int)

    location_counts: dict[str, np.ndarray] = {}
    location_state_counts: dict[str, np.ndarray] = {}
    count_records: list[dict] = []
    matrix_records: list[dict] = []
    source_records: list[dict] = []
    sensitivity_records: list[dict] = []
    primary_matrices: dict[str, np.ndarray] = {}
    prior_centers: dict[str, np.ndarray] = {}
    local_weights_by_location: dict[str, np.ndarray] = {}

    for location in locations:
        loc_trans = valid_transitions[valid_transitions["location_id"].astype(str) == location]
        counts_df = pd.crosstab(
            loc_trans["from_state"], loc_trans["to_state"]
        ).reindex(index=STATES, columns=STATES, fill_value=0)
        counts = counts_df.to_numpy(dtype=int)
        location_counts[location] = counts

        loc_status = df.loc[df["location_id"].astype(str) == location, "status"]
        state_counts = loc_status.value_counts().reindex(STATES, fill_value=0).to_numpy(dtype=int)
        location_state_counts[location] = state_counts

        for i, from_state in enumerate(STATES):
            local_n = int(counts[i].sum())
            for j, to_state in enumerate(STATES):
                count_records.append({
                    "location_id": location,
                    "from_state": from_state,
                    "to_state": to_state,
                    "transition_count": int(counts[i, j]),
                    "outgoing_transitions_from_state": local_n,
                })

        # Store prior and posterior mean rows for all tau values.
        primary_matrix, primary_prior, primary_local_weights = build_pooled_prior(
            pooled_counts=pooled_counts,
            location_counts=counts,
            tau=PRIMARY_TAU,
        )
        primary_matrices[location] = primary_matrix
        prior_centers[location] = primary_prior
        local_weights_by_location[location] = primary_local_weights

        for i, from_state in enumerate(STATES):
            local_n = int(counts[i].sum())
            row_source = "partial_pooling_local_plus_loo_prior" if local_n > 0 else "loo_pooled_prior_only_no_local_transitions"
            source_records.append({
                "location_id": location,
                "from_state": from_state,
                "n_outgoing_transitions_location": local_n,
                "prior_concentration_tau": PRIMARY_TAU,
                "local_data_weight": float(primary_local_weights[i]),
                "loo_pooled_prior_weight": float(1.0 - primary_local_weights[i]),
                "row_source": row_source,
            })
            for j, to_state in enumerate(STATES):
                matrix_records.append({
                    "location_id": location,
                    "from_state": from_state,
                    "to_state": to_state,
                    "transition_count": int(counts[i, j]),
                    "transition_probability": float(primary_matrix[i, j]),
                    "loo_pooled_prior_probability": float(primary_prior[i, j]),
                    "n_outgoing_transitions_location": local_n,
                    "prior_concentration_tau": PRIMARY_TAU,
                    "local_data_weight": float(primary_local_weights[i]),
                    "row_source": row_source,
                })

        for tau in TAU_SENSITIVITY:
            tau_matrix, _, _ = build_pooled_prior(
                pooled_counts=pooled_counts,
                location_counts=counts,
                tau=tau,
            )
            good_start = np.array([1.0, 0.0, 0.0, 0.0])
            observed_mix = state_counts.astype(float) / state_counts.sum()
            for scenario, initial in [
                ("start_good", good_start),
                ("start_observed_state_mix", observed_mix),
            ]:
                lp = exact_log_survival_probability(tau_matrix, initial, DURATION_SECONDS)
                sensitivity_records.append({
                    "location_id": location,
                    "start_scenario": scenario,
                    "tau": tau,
                    "log10_exact_probability_no_disconnect": log10_probability(lp),
                })

    # Matrix and prior diagnostics.
    valid_matrix_flags = []
    positive_alpha_flags = []
    for location in locations:
        matrix = primary_matrices[location]
        valid_matrix_flags.append(
            np.isfinite(matrix).all()
            and (matrix >= 0).all()
            and np.allclose(matrix.sum(axis=1), 1.0, atol=1e-10)
        )
        for i in range(len(STATES)):
            alpha = location_counts[location][i].astype(float) + PRIMARY_TAU * prior_centers[location][i]
            positive_alpha_flags.append(bool((alpha > 0).all()))

    add_check(checks, "All partially pooled transition matrices valid",
              all(valid_matrix_flags),
              f"Valid={sum(valid_matrix_flags)}/{len(valid_matrix_flags)}; finite, nonnegative, row sums=1")
    add_check(checks, "All Dirichlet posterior parameters positive",
              all(positive_alpha_flags),
              f"Positive rows={sum(positive_alpha_flags)}/{len(positive_alpha_flags)}")
    add_check(checks, "Partial-pooling source weights valid",
              all(0 <= w <= 1 for arr in local_weights_by_location.values() for w in arr),
              "Local-data weights are between 0 and 1")

    transition_counts_df = pd.DataFrame(count_records)
    transition_matrices_df = pd.DataFrame(matrix_records)
    row_sources_df = pd.DataFrame(source_records)
    sensitivity_df = pd.DataFrame(sensitivity_records)
    save_csv(transition_counts_df, "step22_v3_transition_counts_by_location.csv")
    save_csv(transition_matrices_df, "step22_v3_transition_matrices_by_location.csv")
    save_csv(row_sources_df, "step22_v3_transition_row_sources.csv")
    save_csv(sensitivity_df, "step22_v3_tau_sensitivity.csv")

    # Observed state distribution table.
    observed_records = []
    for location in locations:
        counts = location_state_counts[location]
        probabilities = counts / counts.sum()
        for state, count, probability in zip(STATES, counts, probabilities):
            observed_records.append({
                "location_id": location,
                "state": state,
                "observed_count": int(count),
                "observed_state_probability": float(probability),
            })
    observed_df = pd.DataFrame(observed_records)
    save_csv(observed_df, "step22_v3_observed_state_distribution_by_location.csv")

    # ========================================================
    # 6. MAIN SCENARIOS: EXACT MARKOV, MONTE CARLO, POSTERIOR INTERVALS
    # ========================================================

    simulation_records: list[dict] = []
    scenario_names = ["start_good", "start_observed_state_mix"]

    for location in locations:
        matrix = primary_matrices[location]
        state_counts = location_state_counts[location]
        observed_mix = state_counts.astype(float) / state_counts.sum()
        scenarios = {
            "start_good": np.array([1.0, 0.0, 0.0, 0.0]),
            "start_observed_state_mix": observed_mix,
        }

        posterior_intervals = posterior_probability_intervals(
            location_count_matrix=location_counts[location],
            prior_center=prior_centers[location],
            observed_state_counts=state_counts,
            tau=PRIMARY_TAU,
            n_draws=N_POSTERIOR_DRAWS,
            duration_seconds=DURATION_SECONDS,
            rng=rng,
        )

        for scenario in scenario_names:
            initial_distribution = scenarios[scenario]
            survived, failed = simulate_survival(
                transition_matrix=matrix,
                initial_distribution=initial_distribution,
                duration_seconds=DURATION_SECONDS,
                n_simulations=N_SIMULATIONS,
                rng=rng,
            )
            mc_probability = survived / N_SIMULATIONS
            wilson_lower, wilson_upper = wilson_interval(survived, N_SIMULATIONS)

            exact_log = exact_log_survival_probability(
                matrix, initial_distribution, DURATION_SECONDS
            )
            exact_log10 = log10_probability(exact_log)
            median_log10, lower_log10, upper_log10 = posterior_intervals[scenario]

            fallback_or_prior_only_rows = int(sum(
                1 for i in range(len(STATES))
                if location_counts[location][i].sum() == 0
            ))

            simulation_records.append({
                "location_id": location,
                "start_scenario": scenario,
                "duration_seconds": DURATION_SECONDS,
                "duration_minutes": DURATION_SECONDS / 60.0,
                "n_simulations": N_SIMULATIONS,
                "n_dirichlet_posterior_draws": N_POSTERIOR_DRAWS,
                "prior_concentration_tau": PRIMARY_TAU,
                "simulated_no_disconnect_sessions": survived,
                "simulated_sessions_with_disconnect": failed,
                "monte_carlo_probability_no_disconnect": mc_probability,
                "monte_carlo_ci95_lower_wilson": wilson_lower,
                "monte_carlo_ci95_upper_wilson": wilson_upper,
                "exact_markov_probability_no_disconnect": safe_probability_from_log10(exact_log10),
                "exact_markov_log10_probability_no_disconnect": exact_log10,
                "dirichlet_posterior_median_log10": median_log10,
                "dirichlet_posterior_ci95_lower_log10": lower_log10,
                "dirichlet_posterior_ci95_upper_log10": upper_log10,
                "rows_with_zero_local_outgoing_transitions": fallback_or_prior_only_rows,
                "uses_prior_only_row": fallback_or_prior_only_rows > 0,
                "mc_resolution_1_over_n": 1.0 / N_SIMULATIONS,
                "monte_carlo_zero_successes": survived == 0,
            })

            print(
                f"{location} | {scenario}: log10_exact={exact_log10:.8g}, "
                f"MC={mc_probability:.8g}, survivors={survived}/{N_SIMULATIONS}, "
                f"posterior95=[{lower_log10:.6g}, {upper_log10:.6g}]"
            )

    summary_df = pd.DataFrame(simulation_records)
    summary_df["rank_by_exact_probability"] = (
        summary_df.groupby("start_scenario")["exact_markov_log10_probability_no_disconnect"]
        .rank(method="min", ascending=False)
        .astype(int)
    )
    summary_df = summary_df.sort_values(
        ["start_scenario", "rank_by_exact_probability", "location_id"]
    ).reset_index(drop=True)
    save_csv(summary_df, "step22_v3_monte_carlo_summary.csv")

    # One row per location, paired scenarios.
    start_good = summary_df[summary_df["start_scenario"] == "start_good"].copy()
    start_mix = summary_df[summary_df["start_scenario"] == "start_observed_state_mix"].copy()
    probability_by_location = start_good.merge(
        start_mix,
        on="location_id",
        suffixes=("_start_good", "_observed_state_mix"),
        validate="one_to_one",
    )
    save_csv(probability_by_location, "step22_v3_probability_by_location.csv")

    # ========================================================
    # 7. PLOTS
    # ========================================================

    ordered_good = start_good.sort_values("rank_by_exact_probability").copy()
    fig, ax = plt.subplots(figsize=(14, 7))
    x = np.arange(len(ordered_good))
    bars = ax.bar(
        x,
        ordered_good["exact_markov_log10_probability_no_disconnect"].to_numpy(),
    )
    ax.set_xticks(x)
    ax.set_xticklabels(ordered_good["location_id"].tolist(), rotation=45, ha="right")
    ax.set_ylabel("log10 probability of no Disconnected state for 30 minutes")
    ax.set_xlabel("Location (ordered by point estimate)")
    ax.set_title(f"30-minute continuity by location (Dirichlet partial pooling, tau={PRIMARY_TAU:g})")
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "step22_v3_location_comparison.png", dpi=220)
    plt.close(fig)

    # Posterior intervals on log10 scale for the start_good scenario.
    fig, ax = plt.subplots(figsize=(14, 7))
    ordered_good = ordered_good.reset_index(drop=True)
    y = ordered_good["exact_markov_log10_probability_no_disconnect"].to_numpy(dtype=float)
    lower = ordered_good["dirichlet_posterior_ci95_lower_log10"].to_numpy(dtype=float)
    upper = ordered_good["dirichlet_posterior_ci95_upper_log10"].to_numpy(dtype=float)
    yerr_lower = np.maximum(0.0, y - lower)
    yerr_upper = np.maximum(0.0, upper - y)
    ax.errorbar(np.arange(len(y)), y, yerr=np.vstack([yerr_lower, yerr_upper]), fmt="o", capsize=3)
    ax.set_xticks(np.arange(len(y)))
    ax.set_xticklabels(ordered_good["location_id"].tolist(), rotation=45, ha="right")
    ax.set_ylabel("log10 probability (95% Dirichlet posterior interval)")
    ax.set_xlabel("Location")
    ax.set_title("30-minute continuity uncertainty: start from Good")
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "step22_v3_posterior_intervals_start_good.png", dpi=220)
    plt.close(fig)

    # Sensitivity plot, start_good.
    sens_good = sensitivity_df[sensitivity_df["start_scenario"] == "start_good"].copy()
    sens_pivot = sens_good.pivot(
        index="location_id", columns="tau", values="log10_exact_probability_no_disconnect"
    ).reindex(locations)
    fig, ax = plt.subplots(figsize=(14, 7))
    for tau in TAU_SENSITIVITY:
        ax.plot(locations, sens_pivot[tau].to_numpy(dtype=float), marker="o", label=f"tau={tau:g}")
    ax.set_ylabel("log10 probability of no Disconnected state")
    ax.set_xlabel("Location")
    ax.set_title("Sensitivity of 30-minute continuity estimates to partial-pooling strength")
    ax.tick_params(axis="x", rotation=45)
    ax.grid(axis="y", alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "step22_v3_tau_sensitivity_start_good.png", dpi=220)
    plt.close(fig)

    # ========================================================
    # 8. AUDIT OUTPUTS AND CONSISTENCY CHECKS
    # ========================================================

    abnormal_columns = [
        "session_id", "location_id", "sequence", "timestamp",
        "previous_sequence", "previous_timestamp", "timestamp_gap_sec",
        "previous_status", "status",
    ]
    abnormal_export = abnormal_consecutive.reindex(columns=abnormal_columns).copy()
    abnormal_export.to_csv(
        OUTPUT_DIR / "step22_v3_excluded_abnormal_transitions.csv",
        index=False,
        encoding="utf-8-sig",
    )

    all_matrix_rows_valid = all(valid_matrix_flags)
    zero_local_rows = [
        record for record in source_records
        if record["row_source"] == "loo_pooled_prior_only_no_local_transitions"
    ]
    locations_with_zero_rows = sorted({record["location_id"] for record in zero_local_rows})

    audit_records = [
        {"item": "input_file", "value": str(INPUT_FILE)},
        {"item": "raw_observations", "value": len(df)},
        {"item": "sessions", "value": n_sessions},
        {"item": "locations", "value": n_locations},
        {"item": "states", "value": ", ".join(STATES)},
        {"item": "candidate_within_session_pairs", "value": len(candidate_pairs)},
        {"item": "valid_transitions", "value": len(valid_transitions)},
        {"item": "excluded_abnormal_consecutive_gaps", "value": len(abnormal_consecutive)},
        {"item": "excluded_nonconsecutive_sequence_pairs", "value": len(nonconsecutive_pairs)},
        {"item": "maximum_allowed_timestamp_gap_seconds", "value": MAX_GAP_SECONDS},
        {"item": "duration_seconds", "value": DURATION_SECONDS},
        {"item": "n_simulations_per_location_per_scenario", "value": N_SIMULATIONS},
        {"item": "dirichlet_posterior_draws_per_location", "value": N_POSTERIOR_DRAWS},
        {"item": "primary_tau", "value": PRIMARY_TAU},
        {"item": "tau_sensitivity_values", "value": ", ".join(map(str, TAU_SENSITIVITY))},
        {"item": "jeffreys_pseudocount_for_loo_prior", "value": JEFFREYS_PSEUDOCOUNT},
        {"item": "transition_estimator", "value": "Dirichlet partial pooling: (local counts + tau * leave-one-location-out pooled prior) / (local row total + tau)"},
        {"item": "zero_local_transition_rows", "value": len(zero_local_rows)},
        {"item": "locations_with_prior_only_rows", "value": ", ".join(locations_with_zero_rows)},
        {"item": "initial_scenario_1", "value": "Start in Good at t=0"},
        {"item": "initial_scenario_2", "value": "Draw t=0 state from observed location-specific marginal state proportions"},
        {"item": "simulation_definition", "value": "Check t=0 and after each of 1,800 one-second transitions; any Disconnected state is a failure"},
        {"item": "exact_probability_definition", "value": "Initial connected-state vector multiplied by Q^1800 and a vector of ones; Q is the Good/Fair/Weak submatrix"},
        {"item": "uncertainty_interval", "value": "95% Dirichlet posterior interval using local transition counts plus leave-one-location-out pooled prior"},
    ]
    pd.DataFrame(audit_records).to_csv(
        OUTPUT_DIR / "step22_v3_simulation_audit.csv", index=False, encoding="utf-8-sig"
    )

    # Additional data checks for sparse rows and all outputs.
    add_check(checks, "Expected locations have transition count rows",
              len(location_counts) == EXPECTED_LOCATIONS,
              f"Locations with count matrices={len(location_counts)}")
    add_check(checks, "Primary tau is included in sensitivity grid",
              PRIMARY_TAU in TAU_SENSITIVITY,
              f"Primary tau={PRIMARY_TAU}; sensitivity={TAU_SENSITIVITY}")
    add_check(checks, "No pooled full-row replacement is used",
              all(record["row_source"] != "pooled_fallback_no_location_transitions" for record in source_records),
              "All rows use the partial-pooling estimator; zero-local rows are explicitly marked prior-only")
    add_check(checks, "Posterior intervals are finite",
              bool(np.isfinite(summary_df[[
                  "dirichlet_posterior_ci95_lower_log10",
                  "dirichlet_posterior_ci95_upper_log10",
              ]].to_numpy(dtype=float)).all()),
              "All posterior log10 interval endpoints are finite")
    add_check(checks, "Sensitivity grid complete",
              len(sensitivity_df) == EXPECTED_LOCATIONS * 2 * len(TAU_SENSITIVITY),
              f"Rows={len(sensitivity_df)}; expected={EXPECTED_LOCATIONS * 2 * len(TAU_SENSITIVITY)}")

    checks_df = pd.DataFrame(checks)
    checks_df.to_csv(
        OUTPUT_DIR / "step22_v3_consistency_checks.csv", index=False, encoding="utf-8-sig"
    )
    n_pass = int(checks_df["passed"].sum())
    n_fail = int((~checks_df["passed"]).sum())

    # Human-readable summary.
    top_rows = start_good.sort_values(
        "exact_markov_log10_probability_no_disconnect", ascending=False
    ).head(5)
    summary_lines = [
        "STEP 22 V3 - 30-MINUTE WIFI CONTINUITY WITH DIRICHLET PARTIAL POOLING",
        "UIT WIFI STABILITY RESEARCH - TV3",
        "=" * 76,
        f"Input observations: {len(df)}",
        f"Sessions: {n_sessions}",
        f"Locations: {n_locations}",
        f"Valid one-second transitions: {len(valid_transitions)}",
        f"Excluded abnormal consecutive timestamp gaps: {len(abnormal_consecutive)}",
        f"Duration: {DURATION_SECONDS} seconds ({DURATION_SECONDS / 60:.0f} minutes)",
        f"Simulations per location/scenario: {N_SIMULATIONS:,}",
        f"Dirichlet posterior draws per location: {N_POSTERIOR_DRAWS:,}",
        f"Primary tau: {PRIMARY_TAU:g}",
        f"Sensitivity tau values: {TAU_SENSITIVITY}",
        f"Jeffreys pseudocount: {JEFFREYS_PSEUDOCOUNT}",
        f"Rows with zero local outgoing transitions: {len(zero_local_rows)}",
        f"Locations with prior-only rows: {locations_with_zero_rows}",
        "",
        "INTERPRETATION",
        "- The primary transition estimator is a Dirichlet posterior mean centered on leave-one-location-out pooled transitions.",
        "- tau is the prior effective sample size per source-state row; larger tau means stronger shrinkage toward the pooled prior.",
        "- Results for locations with zero local observations from a source state are prior-only for that row and must be flagged.",
        "- Sensitivity results at tau=5, 20, and 50 show how the location comparison changes with shrinkage strength.",
        "- Dirichlet intervals are posterior parameter-uncertainty intervals, not frequentist confidence intervals.",
        "- Monte Carlo path estimates have resolution 1/N; zero survivors do not imply a true probability of zero.",
        "- Exact Markov log10 probabilities are the model-based estimates for very rare 30-minute survival events.",
        "- These projections extrapolate two 5-minute sessions per location to 30 minutes; they are not direct 30-minute measurements.",
        "- No Disconnected state at every second is stricter than a user-perceived meeting interruption criterion.",
        "",
        "TOP 5 LOCATIONS BY POINT ESTIMATE (START FROM GOOD; PRIMARY TAU)",
    ]
    for _, row in top_rows.iterrows():
        summary_lines.append(
            f"{row['location_id']}: log10P={row['exact_markov_log10_probability_no_disconnect']:.8g}; "
            f"posterior95=[{row['dirichlet_posterior_ci95_lower_log10']:.8g}, "
            f"{row['dirichlet_posterior_ci95_upper_log10']:.8g}]; "
            f"prior_only_rows={int(row['rows_with_zero_local_outgoing_transitions'])}"
        )
    summary_lines.extend([
        "",
        f"Consistency checks: {n_pass} passed; {n_fail} failed.",
    ])
    (OUTPUT_DIR / "step22_v3_summary.txt").write_text("\n".join(summary_lines), encoding="utf-8")

    print("\n" + "=" * 76)
    print("STEP 22 COMPLETED - VERSION 3.0")
    print("=" * 76)
    print(f"Valid transitions: {len(valid_transitions)}")
    print(f"Excluded abnormal gaps: {len(abnormal_consecutive)}")
    print(f"Prior-only transition rows: {len(zero_local_rows)}")
    print(f"Locations with prior-only rows: {locations_with_zero_rows}")
    print(f"Consistency checks: {n_pass} passed; {n_fail} failed")
    print(f"Output directory: {OUTPUT_DIR}")

    if n_fail:
        print("WARNING: One or more consistency checks failed. Review the CSV report.")
        return 2
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print("\nSTEP 22 FAILED")
        print(f"{type(exc).__name__}: {exc}")
        traceback.print_exc()
        sys.exit(1)
