
from pathlib import Path
import shutil
import warnings

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

warnings.filterwarnings("ignore")

# ============================================================
# STEP 21 - FINAL REPORT TABLES AND VISUALIZATIONS
# UIT WIFI STABILITY RESEARCH | MEMBER: TV3
# VERSION 4.0 - TIMESTAMP-CORRECTED
#
# - Reuses existing analysis results.
# - Does not refit statistical models.
# - Does not modify raw data.
# - Creates 6 main figures and appendix figures.
# - Creates report tables and catalogs.
# - Audits Markov timestamp gaps independently.
# - Uses flexible column-name matching.
# ============================================================


# ============================================================
# 0. CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "results" / "tv3_figures"
DATA = ROOT / "data" / "processed"

OUTPUT = RESULTS / "tv3_step21_report_visuals_timestamp_v2"
FIG_MAIN = OUTPUT / "figures" / "main"
FIG_APPENDIX = OUTPUT / "figures" / "appendix"
TABLES = OUTPUT / "tables"

for folder in [FIG_MAIN, FIG_APPENDIX, TABLES]:
    folder.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "figure.figsize": (10, 6),
    "figure.dpi": 150,
    "savefig.dpi": 300,
    "font.size": 10,
    "axes.titlesize": 13,
    "axes.labelsize": 10,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.facecolor": "white",
})

checks = []
figure_catalog = []
table_catalog = []
missing_sources = []
source_inventory = []


# ============================================================
# 1. GENERAL HELPERS
# ============================================================

def add_check(name, passed, detail):
    checks.append({
        "check": str(name),
        "passed": bool(passed),
        "detail": str(detail)
    })


def numeric(series):
    return pd.to_numeric(series, errors="coerce")


def find_column(df, candidates, required=True):
    """
    Find a column by:
    1. Exact name.
    2. Case-insensitive exact name.
    3. Suffix match, supporting source-specific prefixes.
    """
    if df is None:
        return None

    columns = list(df.columns)

    for candidate in candidates:
        if candidate in columns:
            return candidate

    lower_map = {str(c).lower(): c for c in columns}

    for candidate in candidates:
        found = lower_map.get(str(candidate).lower())
        if found is not None:
            return found

    for candidate in candidates:
        candidate_lower = str(candidate).lower()

        matches = [
            c for c in columns
            if str(c).lower().endswith("__" + candidate_lower)
            or str(c).lower().endswith("_" + candidate_lower)
        ]

        if len(matches) == 1:
            return matches[0]

    if required:
        raise KeyError(
            f"Cannot find column. Candidates={candidates}; "
            f"Available={columns}"
        )

    return None


def locate_file(filename, required=True):
    """
    Search data/processed first, then results.
    Excludes the current Step 21 output folder.
    """
    matches = []

    for search_root in [DATA, RESULTS]:
        if not search_root.exists():
            continue

        matches.extend(search_root.rglob(filename))

    unique = {}

    for path in matches:
        try:
            resolved = path.resolve()

            if OUTPUT.resolve() in resolved.parents:
                continue

            unique[resolved] = path

        except OSError:
            continue

    matches = list(unique.values())

    if not matches:
        if required:
            missing_sources.append(filename)

            add_check(
                f"Source exists: {filename}",
                False,
                "File not found."
            )

        source_inventory.append({
            "filename": filename,
            "status": "MISSING",
            "selected_path": ""
        })

        return None

    def priority(path):
        try:
            relative = path.resolve().relative_to(ROOT.resolve())
            parts = relative.parts
        except ValueError:
            parts = path.parts

        if (
            len(parts) >= 2
            and parts[0] == "data"
            and parts[1] == "processed"
        ):
            tier = 0

        elif (
            len(parts) >= 2
            and parts[0] == "results"
            and parts[1] == "tv3"
        ):
            tier = 1

        else:
            tier = 2

        return tier, -path.stat().st_mtime

    matches.sort(key=priority)
    selected = matches[0]

    relative_path = str(selected.relative_to(ROOT))

    add_check(
        f"Source exists: {filename}",
        True,
        relative_path
    )

    source_inventory.append({
        "filename": filename,
        "status": "FOUND",
        "selected_path": relative_path
    })

    if len(matches) > 1:
        print(
            f"[INFO] {filename}: {len(matches)} copies found; "
            f"selected {relative_path}"
        )

    return selected


def read_csv(filename, required=True, source_folder=None):
    if source_folder is not None:
        path = RESULTS / source_folder / filename
        if not path.exists():
            if required:
                missing_sources.append(str(path.relative_to(ROOT)))
            add_check(
                f"Source exists: {source_folder}/{filename}",
                path.exists(),
                "Exact timestamp-source path" if path.exists() else "File not found."
            )
            source_inventory.append({
                "filename": filename,
                "status": "FOUND" if path.exists() else "MISSING",
                "selected_path": str(path.relative_to(ROOT)) if path.exists() else ""
            })
            if not path.exists():
                return None
        else:
            add_check(
                f"Source exists: {source_folder}/{filename}",
                True,
                str(path.relative_to(ROOT))
            )
            source_inventory.append({
                "filename": filename,
                "status": "FOUND",
                "selected_path": str(path.relative_to(ROOT))
            })
    else:
        path = locate_file(filename, required=required)

    if path is None:
        return None

    try:
        df = pd.read_csv(path)

        add_check(
            f"Source readable: {filename}",
            True,
            f"{len(df)} rows, {len(df.columns)} columns"
        )

        return df

    except Exception as exc:
        add_check(
            f"Source readable: {filename}",
            False,
            str(exc)
        )

        return None


def save_table(df, filename, description):
    if df is None:
        return

    path = TABLES / filename

    df.to_csv(
        path,
        index=bool(df.index.name),
        encoding="utf-8-sig"
    )

    table_catalog.append({
        "file": filename,
        "description": description,
        "rows": len(df),
        "columns": len(df.columns)
    })


def save_figure(filename, description):
    path = FIG_MAIN / filename

    plt.tight_layout(rect=[0, 0.045, 1, 0.94])
    plt.savefig(path, bbox_inches="tight", dpi=300)
    plt.close()

    figure_catalog.append({
        "file": filename,
        "category": "Main report",
        "description": description
    })


def save_appendix_figure(source, description):
    if source is None or not source.exists():
        return

    destination = FIG_APPENDIX / source.name

    if source.resolve() != destination.resolve():
        shutil.copy2(source, destination)

    figure_catalog.append({
        "file": destination.name,
        "category": "Appendix",
        "description": description
    })


def short_model_name(name):
    replacements = {
        "NB2_Baseline": "Baseline",
        "NB2_Time_Crowd": "Time + Crowd",
        "NB2_Time_Crowd_Environment":
            "Time + Crowd + Environment",
    }

    return replacements.get(str(name), str(name))


# ============================================================
# 2. MARKOV TIMESTAMP AUDIT
# ============================================================

def audit_markov_timestamps(markov_df, max_gap_seconds=1.5):

    required = {"session_id", "sequence", "timestamp"}

    if (
        markov_df is None
        or not required.issubset(markov_df.columns)
    ):
        return None, None, None

    df = markov_df.copy()

    df["sequence"] = numeric(df["sequence"])

    df["timestamp_parsed"] = pd.to_datetime(
        df["timestamp"],
        errors="coerce"
    )

    abnormal_rows = []
    session_rows = []

    total_adjacent = 0
    total_valid = 0

    for session_id, group in df.groupby("session_id"):

        group = group.sort_values("sequence").copy()

        group = group.dropna(
            subset=["timestamp_parsed", "sequence"]
        )

        n_obs = len(group)
        n_adjacent = max(n_obs - 1, 0)

        total_adjacent += n_adjacent

        gaps = (
            group["timestamp_parsed"]
            .diff()
            .dt.total_seconds()
        )

        abnormal_mask = gaps > max_gap_seconds

        abnormal_count = int(abnormal_mask.sum())

        valid_count = n_adjacent - abnormal_count

        total_valid += valid_count

        for idx in group.index[abnormal_mask]:

            position = group.index.get_loc(idx)

            previous = group.iloc[position - 1]
            current = group.loc[idx]

            abnormal_rows.append({
                "session_id": session_id,
                "previous_sequence": previous["sequence"],
                "current_sequence": current["sequence"],
                "previous_timestamp": previous["timestamp"],
                "current_timestamp": current["timestamp"],
                "gap_seconds": (
                    current["timestamp_parsed"]
                    - previous["timestamp_parsed"]
                ).total_seconds()
            })

        session_rows.append({
            "session_id": session_id,
            "observations": n_obs,
            "adjacent_transitions": n_adjacent,
            "abnormal_gaps": abnormal_count,
            "valid_transitions": valid_count,
            "duplicate_timestamps": int(
                group["timestamp_parsed"].duplicated().sum()
            )
        })

    abnormal_df = pd.DataFrame(abnormal_rows)
    session_audit_df = pd.DataFrame(session_rows)

    summary = {
        "sessions": int(df["session_id"].nunique()),
        "observations": int(len(df)),
        "adjacent_transitions": int(total_adjacent),
        "abnormal_transitions": int(len(abnormal_df)),
        "valid_transitions": int(total_valid),
        "max_gap_seconds": float(max_gap_seconds),
        "invalid_timestamps": int(
            df["timestamp_parsed"].isna().sum()
        )
    }

    return abnormal_df, session_audit_df, summary


# ============================================================
# 3. LOAD SOURCE DATA
# ============================================================

print("=" * 70)
print("STEP 21 - FINAL REPORT TABLES AND VISUALIZATIONS")
print("UIT WIFI STABILITY RESEARCH | TV3 | VERSION 4.0 TIMESTAMP-CORRECTED")
print("=" * 70)

print("\n[1/10] Loading raw datasets...")

poisson = read_csv("wifi_poisson_5min.csv")
events = read_csv("wifi_disconnect_events.csv")
markov_raw = read_csv("wifi_markov_internet.csv")

print("\n[2/10] Loading existing analysis results...")

matrix = read_csv("step10_markov_transition_matrix.csv")
initial = read_csv("step10_markov_initial_distribution.csv")

probability = read_csv(
    "step20_probability_comparison.csv",
    source_folder="tv3_step20_final_model_selection_timestamp_v2"
)

model_comparison = read_csv(
    "step16_cv_common_fold_comparison.csv"
)

heterogeneity = read_csv("by_location.csv")

step19_location = read_csv(
    "step19_by_location.csv",
    required=True,
    source_folder="tv3_step19_stratified_poisson_timestamp_v2"
)

step19_time = read_csv(
    "step19_morning_afternoon_paired.csv",
    required=True,
    source_folder="tv3_step19_stratified_poisson_timestamp_v2"
)

step12_gof = read_csv(
    "step12_parametric_bootstrap_gof_summary.csv",
    required=False
)

step17_summary = read_csv(
    "clustering_overall_summary.csv",
    required=False
)

step18_overall = read_csv(
    "exponential_gof_overall.csv",
    required=True,
    source_folder="tv3_step18_exponential_gof_timestamp"
)

step19_overall = read_csv(
    "step19_overall_summary.csv",
    required=True,
    source_folder="tv3_step19_stratified_poisson_timestamp_v2"
)

step20_key_findings = read_csv(
    "step20_key_findings.csv",
    required=True,
    source_folder="tv3_step20_final_model_selection_timestamp_v2"
)

excluded_transitions = read_csv(
    "step10_excluded_abnormal_transitions.csv",
    required=False
)

# Exact timestamp-corrected Step 19/20 sources (no recursive stale-file lookup).
step19_interarrivals = read_csv(
    "step19_timestamp_interarrival_observations.csv",
    source_folder="tv3_step19_stratified_poisson_timestamp_v2"
)
step19_excluded_interarrivals = read_csv(
    "step19_excluded_interarrival_intervals.csv",
    source_folder="tv3_step19_stratified_poisson_timestamp_v2"
)
step19_exposure = read_csv(
    "step19_observation_exposure_by_session.csv",
    source_folder="tv3_step19_stratified_poisson_timestamp_v2"
)
step20_timestamp_audit = read_csv(
    "step20_timestamp_interarrival_audit.csv",
    source_folder="tv3_step20_final_model_selection_timestamp_v2"
)
step20_timestamp_excluded = read_csv(
    "step20_timestamp_excluded_interarrivals.csv",
    source_folder="tv3_step20_final_model_selection_timestamp_v2"
)


# ============================================================
# 4. RAW TIMESTAMP AUDIT
# ============================================================

print("\nAuditing Markov timestamps...")

abnormal_audit, session_time_audit, markov_audit = (
    audit_markov_timestamps(
        markov_raw,
        max_gap_seconds=1.5
    )
)

if markov_audit is not None:

    save_table(
        abnormal_audit,
        "table21_raw_abnormal_transitions.csv",
        "Abnormal timestamp gaps from raw Markov observations"
    )

    save_table(
        session_time_audit,
        "table21_session_timestamp_audit.csv",
        "Per-session timestamp audit"
    )

    add_check(
        "Markov timestamps all parse",
        markov_audit["invalid_timestamps"] == 0,
        markov_audit["invalid_timestamps"]
    )

    add_check(
        "Valid transition arithmetic",
        markov_audit["valid_transitions"]
        == (
            markov_audit["adjacent_transitions"]
            - markov_audit["abnormal_transitions"]
        ),
        markov_audit
    )

    if excluded_transitions is not None:

        add_check(
            "Step 10 excluded count matches raw audit",
            len(excluded_transitions)
            == markov_audit["abnormal_transitions"],
            (
                f"Step10={len(excluded_transitions)}; "
                f"Raw={markov_audit['abnormal_transitions']}"
            )
        )

    if len(abnormal_audit):

        print("\nAbnormal timestamp transitions:")
        print(abnormal_audit.to_string(index=False))


# ============================================================
# 5. DATASET OVERVIEW
# ============================================================

print("\n[3/10] Creating dataset overview...")

if poisson is not None:

    required = {
        "session_id",
        "location_id",
        "disconnect_events"
    }

    if required.issubset(poisson.columns):

        counts = numeric(
            poisson["disconnect_events"]
        ).dropna()

        session_count = poisson["session_id"].nunique()
        location_count = poisson["location_id"].nunique()
        event_count = counts.sum()

        dataset_rows = [
            {
                "metric": "Number of sessions",
                "value": session_count
            },
            {
                "metric": "Number of locations",
                "value": location_count
            },
            {
                "metric": "Total disconnect episodes",
                "value": event_count
            },
            {
                "metric": "Mean disconnects per session",
                "value": counts.mean()
            },
            {
                "metric": "Sample variance",
                "value": counts.var(ddof=1)
            },
            {
                "metric": "Standard deviation",
                "value": counts.std(ddof=1)
            },
            {
                "metric": "Fano factor",
                "value": (
                    counts.var(ddof=1) / counts.mean()
                    if counts.mean() > 0 else np.nan
                )
            },
            {
                "metric": "Minimum disconnect count",
                "value": counts.min()
            },
            {
                "metric": "Maximum disconnect count",
                "value": counts.max()
            }
        ]

        if "valid_ticks" in poisson.columns:

            dataset_rows.append({
                "metric": "Total valid ticks",
                "value": numeric(
                    poisson["valid_ticks"]
                ).sum()
            })

        save_table(
            pd.DataFrame(dataset_rows),
            "table21_dataset_overview.csv",
            "Dataset size and descriptive statistics"
        )

        markov_observations = (
            len(markov_raw)
            if markov_raw is not None else 0
        )

        metrics = [
            ("Sessions", f"{session_count:,}"),
            ("Locations", f"{location_count:,}"),
            ("Disconnect episodes", f"{int(event_count):,}"),
            ("Markov observations", f"{markov_observations:,}")
        ]

        fig, axes = plt.subplots(
            1, 4,
            figsize=(13, 3.8)
        )

        for ax, (label, value) in zip(axes, metrics):

            ax.set_axis_off()

            card = FancyBboxPatch(
                (0.04, 0.08),
                0.92,
                0.82,
                boxstyle="round,pad=0.025",
                transform=ax.transAxes,
                fill=False,
                linewidth=1.2
            )

            ax.add_patch(card)

            ax.text(
                0.5, 0.60,
                value,
                transform=ax.transAxes,
                ha="center",
                va="center",
                fontsize=24,
                fontweight="bold"
            )

            ax.text(
                0.5, 0.31,
                label,
                transform=ax.transAxes,
                ha="center",
                va="center",
                fontsize=10.5
            )

        fig.suptitle(
            "Dataset Overview",
            fontsize=16
        )

        save_figure(
            "fig21_01_dataset_overview.png",
            "Dataset overview"
        )

    else:

        add_check(
            "Dataset overview required columns",
            False,
            required - set(poisson.columns)
        )


# ============================================================
# 6. MARKOV TRANSITION MATRIX
# ============================================================

print("\n[4/10] Creating Markov transition matrix...")

states = [
    "Good",
    "Fair",
    "Weak",
    "Disconnected"
]

if matrix is not None:

    matrix_df = matrix.copy()

    first_col = matrix_df.columns[0]

    matrix_df = matrix_df.set_index(first_col)

    matrix_df = matrix_df.reindex(
        index=states,
        columns=states
    )

    matrix_df = matrix_df.apply(
        pd.to_numeric,
        errors="coerce"
    )

    save_table(
        matrix_df,
        "table21_markov_transition_matrix.csv",
        "Four-state Markov transition probability matrix"
    )

    if (
        matrix_df.shape == (4, 4)
        and matrix_df.notna().all().all()
    ):

        fig, ax = plt.subplots(
            figsize=(8.5, 6.5)
        )

        im = ax.imshow(
            matrix_df.values,
            vmin=0,
            vmax=1,
            aspect="equal"
        )

        ax.set_xticks(
            range(4),
            states,
            rotation=20
        )

        ax.set_yticks(
            range(4),
            states
        )

        ax.set_xlabel("Next state")
        ax.set_ylabel("Current state")

        ax.set_title(
            "Four-State Markov Transition Probability Matrix"
        )

        for i in range(4):
            for j in range(4):

                ax.text(
                    j, i,
                    f"{matrix_df.iloc[i, j]:.3f}",
                    ha="center",
                    va="center",
                    fontsize=11
                )

        fig.colorbar(
            im,
            ax=ax,
            label="Transition probability"
        )

        if markov_audit is not None:

            subtitle = (
                f"Estimated from "
                f"{markov_audit['valid_transitions']:,} valid "
                f"transitions; "
                f"{markov_audit['abnormal_transitions']} "
                "abnormal gap(s) excluded"
            )

        else:

            subtitle = (
                "See timestamp audit table for transition details."
            )

        fig.text(
            0.5, 0.015,
            subtitle,
            ha="center",
            fontsize=8.5
        )

        save_figure(
            "fig21_02_markov_transition_matrix.png",
            "Four-state Markov transition probability heatmap"
        )

        row_sums = matrix_df.sum(axis=1)

        add_check(
            "Markov matrix rows sum to one",
            np.allclose(
                row_sums.values,
                1,
                atol=1e-6
            ),
            row_sums.round(6).to_dict()
        )

        add_check(
            "Markov probabilities within [0,1]",
            bool(
                (matrix_df.values >= 0).all()
                and (matrix_df.values <= 1).all()
            ),
            (
                f"Min={matrix_df.values.min():.6f}; "
                f"Max={matrix_df.values.max():.6f}"
            )
        )

    else:

        add_check(
            "Markov matrix valid 4x4",
            False,
            (
                f"Shape={matrix_df.shape}; "
                f"Missing={matrix_df.isna().sum().sum()}"
            )
        )


if initial is not None:

    state_col = find_column(
        initial,
        ["state"],
        required=False
    )

    initial_prob_col = find_column(
        initial,
        ["initial_probability"],
        required=False
    )

    if state_col and initial_prob_col:

        initial_df = initial[
            [state_col, initial_prob_col]
        ].copy()

        initial_df.columns = [
            "state",
            "initial_probability"
        ]

        initial_df["initial_probability"] = numeric(
            initial_df["initial_probability"]
        )

        save_table(
            initial_df,
            "table21_markov_initial_distribution.csv",
            "Initial Markov state distribution"
        )

        initial_sum = initial_df[
            "initial_probability"
        ].sum()

        add_check(
            "Initial distribution sums to one",
            np.isclose(
                initial_sum,
                1,
                atol=1e-6
            ),
            initial_sum
        )



# ============================================================
# 7. ZERO-DISCONNECT PROBABILITY COMPARISON
# ============================================================

print("\n[5/10] Creating zero-disconnect probability comparison...")

if probability is not None:

    # Step 20 stores multiple source-specific column prefixes.
    # Use the Step 10 estimates as the primary comparison.
    model_col = "step10_probability__Model"
    prob_col = "step10_probability__Probability_No_Disconnection"
    lower_col = "step10_probability__CI_95_Lower"
    upper_col = "step10_probability__CI_95_Upper"
    method_col = "step10_probability__Method"

    required = [
        model_col,
        prob_col,
        lower_col,
        upper_col,
        method_col
    ]

    missing = [
        col for col in required
        if col not in probability.columns
    ]

    if not missing:

        prob_table = probability[required].copy()

        prob_table.columns = [
            "model",
            "probability_no_disconnect",
            "ci_95_lower",
            "ci_95_upper",
            "method"
        ]

        for col in [
            "probability_no_disconnect",
            "ci_95_lower",
            "ci_95_upper"
        ]:
            prob_table[col] = numeric(prob_table[col])

        prob_table = prob_table.dropna(
            subset=["model", "probability_no_disconnect"]
        )

        prob_table = prob_table.drop_duplicates(
            subset=["model"],
            keep="first"
        )

        save_table(
            prob_table,
            "table21_probability_comparison.csv",
            "Step 10 model-based zero-disconnect probabilities and 95% CI"
        )

        valid = prob_table[
            (prob_table["probability_no_disconnect"] > 0)
            & (prob_table["ci_95_lower"] > 0)
            & (prob_table["ci_95_upper"] > 0)
            & (
                prob_table["ci_95_lower"]
                <= prob_table["probability_no_disconnect"]
            )
            & (
                prob_table["ci_95_upper"]
                >= prob_table["probability_no_disconnect"]
            )
            & (prob_table["ci_95_lower"] <= prob_table["ci_95_upper"])
        ].copy()

        add_check(
            "Probability confidence intervals contain point estimates",
            len(valid) == len(prob_table),
            f"{len(valid)} valid rows / {len(prob_table)} total rows"
        )

        if len(valid):

            valid = valid.sort_values(
                "probability_no_disconnect"
            )

            x = valid["probability_no_disconnect"].to_numpy()
            lower = valid["ci_95_lower"].to_numpy()
            upper = valid["ci_95_upper"].to_numpy()

            fig, ax = plt.subplots(figsize=(11, 6.5))
            y = np.arange(len(valid))

            ax.errorbar(
                x,
                y,
                xerr=np.vstack([
                    x - lower,
                    upper - x
                ]),
                fmt="o",
                markersize=8,
                capsize=5,
                linewidth=1.8
            )

            ax.set_xscale("log")

            ax.set_yticks(
                y,
                valid["model"].astype(str)
            )

            ax.set_xlabel(
                "Probability of zero disconnects (log scale)"
            )

            ax.set_title(
                "Probability of No Disconnects in a 5-Minute Window"
            )

            ax.grid(
                True,
                axis="x",
                which="both",
                alpha=0.25
            )

            fig.text(
                0.5,
                0.015,
                (
                    "Poisson/NB2: count-process probability. "
                    "Markov: probability of avoiding the Disconnected state. "
                    "These are complementary, not identical estimands."
                ),
                ha="center",
                fontsize=8.5
            )

            save_figure(
                "fig21_03_zero_disconnect_probability.png",
                "Model-based zero-disconnect probabilities and 95% confidence intervals"
            )

        add_check(
            "At least three probability estimates available",
            len(prob_table) >= 3,
            f"{len(prob_table)} unique model estimates"
        )

    else:

        add_check(
            "Probability comparison",
            False,
            f"Missing columns: {missing}; "
            f"Available columns: {probability.columns.tolist()}"
        )


# ============================================================
# 8. NB2 LOLO MODEL COMPARISON
# ============================================================

print("\n[6/10] Creating NB2 model comparison...")

if model_comparison is not None:

    try:

        model_col = find_column(
            model_comparison,
            ["model"]
        )

        folds_col = find_column(
            model_comparison,
            ["common_folds"]
        )

        mae_col = find_column(
            model_comparison,
            ["mean_test_MAE"]
        )

        rmse_col = find_column(
            model_comparison,
            ["mean_test_RMSE"]
        )

        log_col = find_column(
            model_comparison,
            ["mean_test_log_score"]
        )

        model_df = model_comparison[
            [
                model_col,
                folds_col,
                mae_col,
                rmse_col,
                log_col
            ]
        ].copy()

        model_df.columns = [
            "model",
            "common_folds",
            "mean_test_MAE",
            "mean_test_RMSE",
            "mean_test_log_score"
        ]

        for col in [
            "common_folds",
            "mean_test_MAE",
            "mean_test_RMSE",
            "mean_test_log_score"
        ]:

            model_df[col] = numeric(
                model_df[col]
            )

        model_df = model_df.sort_values(
            "model"
        )

        model_df["display_name"] = (
            model_df["model"].apply(short_model_name)
        )

        save_table(
            model_df.drop(
                columns=["display_name"]
            ),
            "table21_lolo_model_comparison.csv",
            "LOLO cross-validation on common location folds"
        )

        fig, axes = plt.subplots(
            1, 3,
            figsize=(15, 5.8)
        )

        metrics = [
            (
                "mean_test_MAE",
                "Test MAE",
                "lower is better"
            ),
            (
                "mean_test_RMSE",
                "Test RMSE",
                "lower is better"
            ),
            (
                "mean_test_log_score",
                "Test Log Score",
                "higher is better"
            )
        ]

        for ax, (column, title, note) in zip(
            axes,
            metrics
        ):

            values = model_df[column].to_numpy()

            labels = model_df[
                "display_name"
            ].tolist()

            positions = np.arange(
                len(model_df)
            )

            bars = ax.barh(
                positions,
                values
            )

            ax.set_yticks(
                positions,
                labels
            )

            ax.invert_yaxis()

            ax.set_title(
                f"{title}\n({note})",
                fontsize=11
            )

            ax.grid(
                True,
                axis="x",
                alpha=0.25
            )

            ax.set_axisbelow(True)

            for bar, value in zip(
                bars,
                values
            ):

                ax.text(
                    bar.get_width(),
                    bar.get_y() + bar.get_height() / 2,
                    f" {value:.3f}",
                    va="center",
                    ha="left" if value >= 0 else "right",
                    fontsize=9
                )

        fig.suptitle(
            "NB2 Model Comparison - LOLO Common Folds",
            fontsize=14
        )

        fig.text(
            0.5, 0.015,
            "All models are evaluated on the same common location folds.",
            ha="center",
            fontsize=9
        )

        save_figure(
            "fig21_04_lolo_model_comparison.png",
            "LOLO MAE, RMSE and log score comparison"
        )

        add_check(
            "Three LOLO models available",
            model_df["model"].nunique() == 3,
            model_df["model"].tolist()
        )

        add_check(
            "All LOLO models use 14 common folds",
            (model_df["common_folds"] == 14).all(),
            model_df["common_folds"].tolist()
        )

    except Exception as exc:

        add_check(
            "LOLO model comparison",
            False,
            str(exc)
        )


# ============================================================
# 9. LOCATION HETEROGENEITY
# ============================================================

print("\n[7/10] Creating location analysis...")

if heterogeneity is not None:

    try:

        required_cols = [
            "location_id",
            "count",
            "mean",
            "std",
            "median",
            "minimum",
            "maximum",
            "range"
        ]

        location_df = heterogeneity[
            required_cols
        ].copy()

        for col in required_cols[1:]:

            location_df[col] = numeric(
                location_df[col]
            )

        location_df = location_df.sort_values(
            "location_id"
        )

        save_table(
            location_df,
            "table21_disconnects_by_location.csv",
            "Descriptive disconnect statistics by location"
        )

        if (
            poisson is not None
            and {
                "location_id",
                "time_slot",
                "disconnect_events"
            }.issubset(poisson.columns)
        ):

            plot_data = poisson[
                [
                    "location_id",
                    "time_slot",
                    "disconnect_events"
                ]
            ].copy()

            plot_data["disconnect_events"] = numeric(
                plot_data["disconnect_events"]
            )

            plot_data = plot_data.dropna(
                subset=[
                    "location_id",
                    "time_slot",
                    "disconnect_events"
                ]
            )

            plot_data["location_id"] = (
                plot_data["location_id"].astype(str)
            )

            plot_data["time_slot"] = (
                plot_data["time_slot"].astype(str)
            )

            location_order = sorted(
                plot_data["location_id"].unique()
            )

            time_slots = sorted(
                plot_data["time_slot"].unique()
            )

            x_positions = np.arange(
                len(location_order)
            )

            fig, ax = plt.subplots(
                figsize=(13, 6.5)
            )

            offsets = np.linspace(
                -0.12,
                0.12,
                max(len(time_slots), 2)
            )

            for idx, slot in enumerate(time_slots):

                subset = plot_data[
                    plot_data["time_slot"] == slot
                ]

                values = []
                positions = []

                for location_idx, location in enumerate(
                    location_order
                ):

                    row = subset[
                        subset["location_id"] == location
                    ]

                    if len(row):

                        values.append(
                            row["disconnect_events"].mean()
                        )

                        positions.append(
                            x_positions[location_idx]
                            + offsets[idx]
                        )

                ax.scatter(
                    positions,
                    values,
                    s=48,
                    alpha=0.85,
                    label=slot
                )

            means = (
                plot_data.groupby("location_id")[
                    "disconnect_events"
                ]
                .mean()
                .reindex(location_order)
            )

            ax.scatter(
                x_positions,
                means.values,
                marker="D",
                s=75,
                label="Location mean",
                zorder=5
            )

            ax.set_xticks(
                x_positions,
                location_order,
                rotation=45
            )

            ax.set_xlabel("Location")

            ax.set_ylabel(
                "Disconnect episodes per 5-minute session"
            )

            ax.set_title(
                "Disconnect Episodes by Location and Time Slot"
            )

            ax.legend(
                title="Observation",
                frameon=True
            )

            ax.grid(
                True,
                axis="y",
                alpha=0.25
            )

            fig.text(
                0.5, 0.015,
                (
                    "Points represent session observations; "
                    "diamonds represent location means."
                ),
                ha="center",
                fontsize=8.5
            )

            save_figure(
                "fig21_05_disconnects_by_location.png",
                "Disconnect episodes by location and time slot"
            )

            # Check directly from raw Poisson dataset.
            raw_session_counts = (
                poisson.groupby("location_id")[
                    "session_id"
                ].nunique()
            )

            add_check(
                "Two sessions per location in raw data",
                (
                    len(raw_session_counts) == 15
                    and (raw_session_counts == 2).all()
                ),
                raw_session_counts.to_dict()
            )

        else:

            fig, ax = plt.subplots(
                figsize=(12, 6)
            )

            ax.bar(
                location_df["location_id"],
                location_df["mean"]
            )

            ax.set_xlabel("Location")

            ax.set_ylabel(
                "Mean disconnect episodes per session"
            )

            ax.set_title(
                "Mean Disconnect Episodes by Location"
            )

            ax.tick_params(
                axis="x",
                rotation=45
            )

            save_figure(
                "fig21_05_disconnects_by_location.png",
                "Mean disconnect episodes across locations"
            )

    except Exception as exc:

        add_check(
            "Location analysis",
            False,
            str(exc)
        )


if step19_location is not None:

    save_table(
        step19_location,
        "table21_step19_location_analysis.csv",
        "Location-level conditional timing analysis"
    )


# ============================================================
# 10. DIAGNOSTIC TABLES
# ============================================================

print("\n[8/10] Saving diagnostic tables...")

diagnostic_tables = [
    (
        step19_time,
        "table21_morning_afternoon_comparison.csv",
        "Paired Morning-Afternoon comparison"
    ),
    (
        step12_gof,
        "table21_poisson_nb2_gof.csv",
        "Parametric bootstrap goodness-of-fit"
    ),
    (
        step17_summary,
        "table21_clustering_summary.csv",
        "Disconnect clustering diagnostic"
    ),
    (
        step18_overall,
        "table21_exponential_gof.csv",
        "Exponential interarrival goodness-of-fit"
    ),
    (
        step19_overall,
        "table21_conditional_uniformity.csv",
        "Conditional event-time uniformity"
    ),
    (
        step20_key_findings,
        "table21_final_key_findings.csv",
        "Final key findings from Step 20"
    )
]

for df, filename, description in diagnostic_tables:

    if df is not None:

        save_table(
            df,
            filename,
            description
        )


# ============================================================
# 11. INTERRIVAL DISTRIBUTION
# ============================================================

print("\n[9/10] Creating interarrival distribution...")

if events is not None:

    required = {
        "session_id",
        "start_seq"
    }

    if required.issubset(events.columns):

        gap_values = []

        for session_id, group in events.groupby(
            "session_id"
        ):

            positions = np.sort(
                numeric(
                    group["start_seq"]
                ).dropna().values
            )

            # Never combine events from separate sessions.
            if len(positions) >= 2:

                gaps = np.diff(positions)

                gaps = gaps[gaps > 0]

                gap_values.extend(gaps)

        if len(gap_values):

            gap_values = np.asarray(
                gap_values,
                dtype=float
            )

            gap_mean = np.mean(gap_values)

            gap_std = np.std(
                gap_values,
                ddof=1
            )

            gap_summary = pd.DataFrame([{
                "number_of_internal_gaps": len(gap_values),
                "mean_gap_sequence_units": gap_mean,
                "median_gap_sequence_units": np.median(gap_values),
                "std_gap_sequence_units": gap_std,
                "cv_gap": (
                    gap_std / gap_mean
                    if gap_mean > 0 else np.nan
                ),
                "minimum_gap_sequence_units": np.min(gap_values),
                "maximum_gap_sequence_units": np.max(gap_values)
            }])

            save_table(
                gap_summary,
                "table21_interarrival_summary.csv",
                "Within-session sequence-based interarrival summary"
            )

            save_table(
                pd.DataFrame({
                    "interarrival_sequence_units": gap_values
                }),
                "table21_interarrival_observations.csv",
                "Within-session sequence-based interarrival observations"
            )

            DISPLAY_MAX = 40
            BIN_WIDTH = 2

            total_gaps = len(gap_values)

            outside_count = int(
                (gap_values > DISPLAY_MAX).sum()
            )

            outside_percent = (
                100 * outside_count / total_gaps
            )

            fig, ax = plt.subplots(
                figsize=(10.5, 6)
            )

            bins = np.arange(
                0,
                DISPLAY_MAX + BIN_WIDTH,
                BIN_WIDTH
            )

            weights = (
                np.ones(total_gaps) / total_gaps
            )

            ax.hist(
                gap_values,
                bins=bins,
                weights=weights,
                alpha=0.78,
                edgecolor="black",
                linewidth=0.35
            )

            ax.set_xlim(
                0,
                DISPLAY_MAX
            )

            ax.set_xlabel(
                "Interarrival distance (sequence units)"
            )

            ax.set_ylabel(
                "Proportion of all within-session gaps per bin"
            )

            ax.set_title(
                "Observed Interarrival-Distance Distribution"
            )

            ax.grid(
                True,
                axis="y",
                alpha=0.25
            )

            ax.text(
                0.97,
                0.95,
                (
                    f"Displayed range: 0-{DISPLAY_MAX}\n"
                    f"Outside range: {outside_count:,} "
                    f"({outside_percent:.1f}%)\n"
                    f"Total gaps: {total_gaps:,}"
                ),
                transform=ax.transAxes,
                ha="right",
                va="top",
                fontsize=9,
                bbox={
                    "boxstyle": "round",
                    "facecolor": "white",
                    "alpha": 0.85
                }
            )

            fig.text(
                0.5,
                0.015,
                (
                    "The x-axis uses sequence positions, not verified "
                    "wall-clock seconds. Only 0-40 units are displayed; "
                    "bin heights use all gaps as the denominator."
                ),
                ha="center",
                fontsize=8.2
            )

            save_figure(
                "fig21_06_interarrival_distribution.png",
                "Within-session interarrival distribution"
            )

            add_check(
                "Interarrival observations positive",
                bool((gap_values > 0).all()),
                f"{len(gap_values)} positive gaps"
            )

            add_check(
                "Interarrival display accounts for all observations",
                (
                    len(gap_values[gap_values <= DISPLAY_MAX])
                    + len(gap_values[gap_values > DISPLAY_MAX])
                    == total_gaps
                ),
                (
                    f"Inside={int((gap_values <= DISPLAY_MAX).sum())}; "
                    f"Outside={outside_count}; Total={total_gaps}"
                )
            )

        else:

            add_check(
                "Interarrival observations available",
                False,
                "No within-session event gaps found"
            )

    else:

        add_check(
            "Event data required columns",
            False,
            required - set(events.columns)
        )


# ============================================================
# 12. TIMESTAMP-BASED INTERRIVAL ANALYSIS (AUTHORITATIVE)
# ============================================================

print("\nBuilding timestamp-based interarrival analysis...")

timestamp_interarrival_values = np.array([], dtype=float)
timestamp_interarrival_df = pd.DataFrame()
timestamp_excluded_df = pd.DataFrame()

if events is not None and markov_audit is not None:
    event_time_col = find_column(
        events,
        ["start_timestamp", "start_time", "event_timestamp"],
        required=False
    )
    session_col = find_column(events, ["session_id"], required=False)

    if event_time_col and session_col:
        event_work = events[[session_col, event_time_col]].copy()
        event_work["event_time"] = pd.to_datetime(
            event_work[event_time_col], errors="coerce"
        )
        event_work = event_work.dropna(subset=["event_time"])

        abnormal_gaps = abnormal_audit.copy()
        if len(abnormal_gaps):
            abnormal_gaps["gap_start"] = pd.to_datetime(
                abnormal_gaps["previous_timestamp"], errors="coerce"
            )
            abnormal_gaps["gap_end"] = pd.to_datetime(
                abnormal_gaps["current_timestamp"], errors="coerce"
            )

        valid_rows = []
        excluded_rows = []

        for sid, group in event_work.groupby(session_col):
            times = sorted(group["event_time"].tolist())
            for pair_idx in range(1, len(times)):
                t0, t1 = times[pair_idx - 1], times[pair_idx]
                elapsed = (t1 - t0).total_seconds()
                if not np.isfinite(elapsed) or elapsed <= 0:
                    continue

                crosses_gap = False
                gap_record = None
                if len(abnormal_audit):
                    candidates = abnormal_gaps[
                        (abnormal_gaps["session_id"].astype(str) == str(sid))
                        & (abnormal_gaps["gap_start"] >= t0)
                        & (abnormal_gaps["gap_end"] <= t1)
                    ]
                    if len(candidates):
                        crosses_gap = True
                        gap_record = candidates.iloc[0]

                record = {
                    "session_id": sid,
                    "previous_event_timestamp": t0,
                    "current_event_timestamp": t1,
                    "interarrival_seconds": elapsed
                }
                if crosses_gap:
                    record["excluded_reason"] = "Crosses abnormal observation gap"
                    record["observation_gap_seconds"] = float(gap_record["gap_seconds"])
                    excluded_rows.append(record)
                else:
                    valid_rows.append(record)

        timestamp_interarrival_df = pd.DataFrame(valid_rows)
        timestamp_excluded_df = pd.DataFrame(excluded_rows)
        timestamp_interarrival_values = (
            pd.to_numeric(
                timestamp_interarrival_df.get(
                    "interarrival_seconds", pd.Series(dtype=float)
                ), errors="coerce"
            ).dropna().to_numpy(dtype=float)
        )

        save_table(
            timestamp_interarrival_df,
            "table21_timestamp_interarrival_observations.csv",
            "Elapsed-time interarrival observations; intervals crossing abnormal observation gaps excluded"
        )
        save_table(
            timestamp_excluded_df,
            "table21_timestamp_excluded_interarrivals.csv",
            "Event intervals excluded because they cross an abnormal observation gap"
        )

        if len(timestamp_interarrival_values):
            mean_sec = float(np.mean(timestamp_interarrival_values))
            sd_sec = float(np.std(timestamp_interarrival_values, ddof=1))
            timestamp_summary = pd.DataFrame([{
                "valid_timestamp_intervals": int(len(timestamp_interarrival_values)),
                "excluded_intervals": int(len(timestamp_excluded_df)),
                "mean_interarrival_seconds": mean_sec,
                "median_interarrival_seconds": float(np.median(timestamp_interarrival_values)),
                "sd_interarrival_seconds": sd_sec,
                "cv_interarrival": sd_sec / mean_sec if mean_sec > 0 else np.nan,
                "minimum_seconds": float(np.min(timestamp_interarrival_values)),
                "maximum_seconds": float(np.max(timestamp_interarrival_values))
            }])
            save_table(
                timestamp_summary,
                "table21_timestamp_interarrival_summary.csv",
                "Timestamp-based interarrival descriptive statistics"
            )

            fig, ax = plt.subplots(figsize=(10.5, 6))
            # NumPy cannot estimate bins automatically when weights are supplied.
            # Compute Freedman-Diaconis bin edges first, then pass the explicit edges.
            timestamp_hist_bins = np.histogram_bin_edges(
                timestamp_interarrival_values,
                bins="fd"
            )
            ax.hist(
                timestamp_interarrival_values,
                bins=timestamp_hist_bins,
                weights=np.ones(len(timestamp_interarrival_values)) / len(timestamp_interarrival_values),
                edgecolor="black",
                linewidth=0.35,
                alpha=0.8
            )
            ax.set_xlabel("Elapsed time between consecutive disconnect episodes (seconds)")
            ax.set_ylabel("Proportion of valid intervals per bin")
            ax.set_title("Timestamp-Based Disconnect Interarrival Distribution")
            ax.text(
                0.97, 0.95,
                f"Valid intervals: {len(timestamp_interarrival_values):,}\n"
                f"Excluded intervals: {len(timestamp_excluded_df):,}\n"
                f"Mean: {mean_sec:.3f} s | CV: {sd_sec / mean_sec:.3f}",
                transform=ax.transAxes, ha="right", va="top", fontsize=9,
                bbox={"boxstyle": "round", "facecolor": "white", "alpha": 0.85}
            )
            save_figure(
                "fig21_07_timestamp_interarrival_distribution.png",
                "Actual elapsed-time interarrival distribution based on event timestamps"
            )

            expected_valid = 1291
            expected_excluded = 1
            add_check(
                "Timestamp interarrival count matches audited Step 20",
                len(timestamp_interarrival_values) == expected_valid
                and len(timestamp_excluded_df) == expected_excluded,
                f"Valid={len(timestamp_interarrival_values)}; excluded={len(timestamp_excluded_df)}"
            )
            add_check(
                "Timestamp interarrival values positive and finite",
                bool(np.isfinite(timestamp_interarrival_values).all()
                     and (timestamp_interarrival_values > 0).all()),
                f"n={len(timestamp_interarrival_values)}"
            )
            add_check(
                "Timestamp mean agrees with Step 18 audit",
                abs(mean_sec - 6.546548) < 0.001,
                f"Computed mean={mean_sec:.6f} seconds; expected about 6.546548"
            )
        else:
            add_check("Timestamp interarrival observations available", False, "No valid elapsed-time intervals.")
    else:
        add_check(
            "Timestamp event columns available",
            False,
            f"timestamp column={event_time_col}; session column={session_col}"
        )
else:
    add_check(
        "Timestamp interarrival prerequisites available",
        False,
        "Raw event data or Markov timestamp audit unavailable."
    )


# ============================================================
# 13. APPENDIX FIGURES
# ============================================================

print("\n[10/10] Collecting appendix figures...")

appendix_candidates = {
    "fano_factor_by_session.png":
        "Session-level Fano factor diagnostic",

    "average_autocorrelation.png":
        "Average autocorrelation diagnostic",

    "mean_autocorrelation.png":
        "Mean autocorrelation diagnostic",

    "exponential_qq_overall.png":
        "Exponential Q-Q diagnostic",

    "exponential_histogram_overall.png":
        "Exponential goodness-of-fit histogram",

    "conditional_uniformity_pvalues.png":
        "Conditional uniformity test diagnostics",

    "step12_parametric_bootstrap_gof.png":
        "Poisson and NB2 bootstrap goodness-of-fit",

    "nb_residual_diagnostic.png":
        "Negative Binomial residual diagnostics",

    "step16_cv_model_comparison.png":
        "LOLO cross-validation diagnostic",

    "group_heterogeneity.png":
        "Group heterogeneity diagnostic",

    "location_heterogeneity.png":
        "Location heterogeneity diagnostic",

    "runs_difference_by_session.png":
        "Runs-test session diagnostic",

    "interarrival_cv_by_session.png":
        "Interarrival coefficient of variation by session",

    "disconnect_by_location.png":
        "Disconnect events by location",

    "exponential_gof_pvalues_by_location.png":
        "Exponential goodness-of-fit p-values by location",

    "disconnect_rate_by_location.png":
        "Disconnect rate by location",

    "disconnect_rate_by_session.png":
        "Disconnect rate by session"
}

appendix_source_dirs = {
    "exponential_qq_overall.png": "tv3_step18_exponential_gof_timestamp",
    "exponential_histogram_overall.png": "tv3_step18_exponential_gof_timestamp",
    "exponential_gof_pvalues_by_location.png": "tv3_step18_exponential_gof_timestamp",
    "conditional_uniformity_pvalues.png": "tv3_step19_stratified_poisson_timestamp_v2",
    "disconnect_rate_by_location.png": "tv3_step19_stratified_poisson_timestamp_v2",
    "disconnect_rate_by_session.png": "tv3_step19_stratified_poisson_timestamp_v2",
}

for filename, description in appendix_candidates.items():
    folder = appendix_source_dirs.get(filename)
    source = (RESULTS / folder / filename) if folder else locate_file(
        filename, required=False
    )
    save_appendix_figure(source if source and source.exists() else None, description)


# ============================================================
# 13. RAW DATA VALIDATION
# ============================================================

print("\nValidating raw dataset...")

if poisson is not None:

    required = {
        "session_id",
        "location_id",
        "disconnect_events"
    }

    if required.issubset(poisson.columns):

        session_count = poisson[
            "session_id"
        ].nunique()

        location_count = poisson[
            "location_id"
        ].nunique()

        event_count = numeric(
            poisson["disconnect_events"]
        ).sum()

        add_check(
            "Expected 30 sessions",
            session_count == 30,
            session_count
        )

        add_check(
            "Expected 15 locations",
            location_count == 15,
            location_count
        )

        add_check(
            "Expected 1322 disconnect episodes",
            int(event_count) == 1322,
            int(event_count)
        )

        add_check(
            "One row per session",
            len(poisson) == poisson["session_id"].nunique(),
            (
                f"{len(poisson)} rows; "
                f"{poisson['session_id'].nunique()} unique sessions"
            )
        )

if events is not None:

    add_check(
        "Expected 1322 event records",
        len(events) == 1322,
        len(events)
    )

if markov_raw is not None:

    add_check(
        "Expected 9000 Markov observations",
        len(markov_raw) == 9000,
        len(markov_raw)
    )

    required = {
        "session_id",
        "sequence",
        "timestamp"
    }

    if required.issubset(markov_raw.columns):

        observations_per_session = (
            markov_raw.groupby("session_id").size()
        )

        add_check(
            "All 30 Markov sessions have 300 observations",
            (
                len(observations_per_session) == 30
                and (observations_per_session == 300).all()
            ),
            (
                f"{len(observations_per_session)} sessions; "
                f"range={observations_per_session.min()}-"
                f"{observations_per_session.max()}"
            )
        )

        duplicate_timestamps = markov_raw.duplicated(
            subset=[
                "session_id",
                "timestamp"
            ]
        ).sum()

        add_check(
            "No duplicate timestamps within sessions",
            duplicate_timestamps == 0,
            duplicate_timestamps
        )

        if markov_audit is not None:

            add_check(
                "Expected one abnormal timestamp gap",
                markov_audit["abnormal_transitions"] == 1,
                markov_audit["abnormal_transitions"]
            )

            add_check(
                "Expected 8969 valid Markov transitions",
                markov_audit["valid_transitions"] == 8969,
                markov_audit["valid_transitions"]
            )


# ============================================================
# 14. VERIFY REQUIRED MAIN FIGURES
# ============================================================

required_main_figures = [
    "fig21_01_dataset_overview.png",
    "fig21_02_markov_transition_matrix.png",
    "fig21_03_zero_disconnect_probability.png",
    "fig21_04_lolo_model_comparison.png",
    "fig21_05_disconnects_by_location.png",
    "fig21_06_interarrival_distribution.png",
    "fig21_07_timestamp_interarrival_distribution.png"
]

for filename in required_main_figures:

    path = FIG_MAIN / filename

    add_check(
        f"Required main figure: {filename}",
        path.exists() and path.stat().st_size > 0,
        (
            f"{path.stat().st_size} bytes"
            if path.exists()
            else "Not generated"
        )
    )


# ============================================================
# 15. VERIFY REQUIRED TABLES
# ============================================================

required_tables = [
    "table21_dataset_overview.csv",
    "table21_markov_transition_matrix.csv",
    "table21_markov_initial_distribution.csv",
    "table21_probability_comparison.csv",
    "table21_lolo_model_comparison.csv",
    "table21_disconnects_by_location.csv",
    "table21_interarrival_summary.csv",
    "table21_poisson_nb2_gof.csv",
    "table21_exponential_gof.csv",
    "table21_conditional_uniformity.csv",
    "table21_timestamp_interarrival_summary.csv",
    "table21_timestamp_interarrival_observations.csv",
    "table21_timestamp_excluded_interarrivals.csv"
]

for filename in required_tables:

    path = TABLES / filename

    add_check(
        f"Required table: {filename}",
        path.exists() and path.stat().st_size > 0,
        (
            f"{path.stat().st_size} bytes"
            if path.exists()
            else "Not generated"
        )
    )


# ============================================================
# 16. CATALOGS AND SOURCE INVENTORY
# ============================================================

figure_df = pd.DataFrame(
    figure_catalog
)

table_df = pd.DataFrame(
    table_catalog
)

source_df = pd.DataFrame(
    source_inventory
)

figure_df.to_csv(
    TABLES / "step21_figure_catalog.csv",
    index=False,
    encoding="utf-8-sig"
)

table_df.to_csv(
    TABLES / "step21_table_catalog.csv",
    index=False,
    encoding="utf-8-sig"
)

source_df.to_csv(
    TABLES / "step21_source_inventory.csv",
    index=False,
    encoding="utf-8-sig"
)


# ============================================================
# 17. CONSISTENCY CHECKS
# ============================================================

check_df = pd.DataFrame(
    checks
)

if len(check_df):

    check_df.to_csv(
        OUTPUT / "step21_consistency_checks.csv",
        index=False,
        encoding="utf-8-sig"
    )

    passed = int(
        check_df["passed"].fillna(False).sum()
    )

    failed = int(
        (~check_df["passed"].fillna(False)).sum()
    )

else:

    passed = 0
    failed = 0


# ============================================================
# 18. REPORT NOTES
# ============================================================

audit_text = (
    str(markov_audit)
    if markov_audit is not None
    else "Markov timestamp audit unavailable."
)

notes = f"""
STEP 21 - FINAL REPORT TABLES AND VISUALIZATIONS
UIT WIFI STABILITY RESEARCH
MEMBER: TV3
VERSION: 4.0 - TIMESTAMP-CORRECTED

============================================================
OUTPUT
============================================================

Output directory:
{OUTPUT}

Main figures:
{len(list(FIG_MAIN.glob("*.png")))}

Appendix figures:
{len(list(FIG_APPENDIX.glob("*.png")))}

Tables:
{len(list(TABLES.glob("*.csv")))}

Consistency checks passed:
{passed}

Consistency checks failed:
{failed}


============================================================
MARKOV TIMESTAMP AUDIT
============================================================

{audit_text}


============================================================
KEY INTERPRETATION GUIDANCE
============================================================

1. DATASET

The analyzed dataset contains 30 sessions across 15 locations.
Each count observation represents a five-minute session.
The Markov dataset contains 9000 observations, with 300
observations per session.

2. POISSON AND NEGATIVE BINOMIAL

The pooled session-level counts exhibit overdispersion.
The Poisson model is retained as a baseline reference.
NB2 accommodates overdispersion, but goodness-of-fit
diagnostics still indicate limitations.

3. NB2 REGRESSION

The Time + Crowd model is a competitive predictive candidate.
The Environment model has a slightly lower MAE, but does not
show a decisive improvement across the common-fold comparison.

4. MARKOV CHAIN

The four-state Markov model describes transitions among Good,
Fair, Weak and Disconnected states.

The transition matrix is estimated after excluding adjacent
observations separated by more than 1.5 seconds.

5. ZERO-DISCONNECT PROBABILITY

The Poisson, NB2 and Markov estimates use different model
structures and event definitions.

Poisson and NB2 estimate zero-event probabilities under
count-process models.

Markov estimates the probability of avoiding the
Disconnected state over a state sequence.

These are complementary model-based estimates, not
interchangeable estimates under identical assumptions.

6. INTERARRIVAL ANALYSIS

Two distinct quantities are retained and clearly labelled.

The legacy sequence-gap diagnostic is the difference between
event start_seq positions. Its unit is sequence positions,
not elapsed seconds.

The authoritative elapsed-time analysis uses event timestamps.
It contains 1,291 valid adjacent-event intervals. One interval
crossing the 44.627-second abnormal observation gap is excluded.
The valid timestamp interarrival mean is approximately 6.546548
seconds and the coefficient of variation is approximately 1.705084.
The pooled exponential goodness-of-fit test rejects the fitted
exponential model (KS approximately 0.255798; bootstrap p=0.0002).

Intervals are calculated within sessions; sessions are never joined.

7. CONDITIONAL UNIFORMITY

Failure to reject conditional uniformity does not prove that
the full homogeneous Poisson process assumptions hold.

Independent increments must not be inferred from this test
alone.

8. LOCATION ANALYSIS

There are two sessions per location.

Location-level comparisons should be interpreted cautiously
because the number of sessions per location is limited.

9. LIMITATIONS

There are 30 sessions and 15 locations.
Some environmental groups are sparse.

Location-level and subgroup comparisons should therefore
be interpreted cautiously.

Step 21 is a reporting and visualization step.
No statistical model is refitted and raw data are not modified.


============================================================
MISSING REQUIRED SOURCES
============================================================

{chr(10).join(missing_sources) if missing_sources else "None"}


============================================================
FINAL STATUS
============================================================

Checks passed: {passed}
Checks failed: {failed}
"""

(OUTPUT / "step21_report_notes.txt").write_text(
    notes,
    encoding="utf-8"
)


# ============================================================
# 19. FINAL OUTPUT
# ============================================================

print("\n" + "=" * 70)
print("STEP 21 COMPLETED - VERSION 4.0 TIMESTAMP-CORRECTED")
print("=" * 70)

print(f"Output directory: {OUTPUT}")

print(
    "Main figures:",
    len(list(FIG_MAIN.glob("*.png")))
)

print(
    "Appendix figures:",
    len(list(FIG_APPENDIX.glob("*.png")))
)

print(
    "Tables:",
    len(list(TABLES.glob("*.csv")))
)

print(f"Checks passed: {passed}")
print(f"Checks failed: {failed}")

if failed:

    print("\nFAILED CHECKS:")

    print(
        check_df.loc[
            ~check_df["passed"].fillna(False),
            ["check", "detail"]
        ].to_string(index=False)
    )

else:

    print("\nALL CONSISTENCY CHECKS PASSED.")

print("\nMAIN FIGURES:")

for path in sorted(FIG_MAIN.glob("*.png")):

    print(
        f"{path.name} | "
        f"{path.stat().st_size:,} bytes"
    )

print("\nAPPENDIX FIGURES:")

for path in sorted(FIG_APPENDIX.glob("*.png")):

    print(
        f"{path.name} | "
        f"{path.stat().st_size:,} bytes"
    )

print("\nTABLES:")

for path in sorted(TABLES.glob("*.csv")):

    print(
        f"{path.name} | "
        f"{path.stat().st_size:,} bytes"
    )

print("\nSTEP 21 FINISHED")
