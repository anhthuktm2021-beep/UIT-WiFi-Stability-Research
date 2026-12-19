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
#
# Revised version:
# - Reuses existing analysis results; does not refit models.
# - Does not modify raw data.
# - Retains 6 main figures, appendix figures and report tables.
# - Audits Markov timestamp gaps from raw observations.
# - Avoids hard-coded transition counts.
# - Makes the interarrival histogram's truncation explicit.
# ============================================================


# ============================================================
# 0. CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
DATA = ROOT / "data" / "processed"

OUTPUT = RESULTS / "tv3_step21_report_visuals"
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


# ============================================================
# 1. FILE DISCOVERY AND READING
# ============================================================

def locate_file(filename, required=True):
    """
    Search processed data and results.
    Priority:
      1. data/processed
      2. results/tv3
      3. other results folders
    The current Step 21 output folder is excluded to avoid
    accidentally reading its own previously generated files.
    """
    matches = []

    for search_root in [DATA, RESULTS]:
        if not search_root.exists():
            continue

        for path in search_root.rglob(filename):
            try:
                resolved = path.resolve()
                if OUTPUT.resolve() in resolved.parents:
                    continue
                matches.append(path)
            except OSError:
                continue

    unique = {}
    for path in matches:
        unique[path.resolve()] = path
    matches = list(unique.values())

    if not matches:
        if required:
            missing_sources.append(filename)
            checks.append({
                "check": f"Missing source: {filename}",
                "passed": False,
                "detail": "Not found under data/processed/ or results/."
            })
        return None

    def priority(path):
        try:
            relative = path.resolve().relative_to(ROOT.resolve())
            parts = relative.parts
        except ValueError:
            parts = path.parts

        if len(parts) >= 2 and parts[0] == "data" and parts[1] == "processed":
            tier = 0
        elif len(parts) >= 2 and parts[0] == "results" and parts[1] == "tv3":
            tier = 1
        else:
            tier = 2

        return (tier, -path.stat().st_mtime)

    matches.sort(key=priority)
    selected = matches[0]

    checks.append({
        "check": f"Source exists: {filename}",
        "passed": True,
        "detail": str(selected.relative_to(ROOT))
    })

    if len(matches) > 1:
        print(
            f"[INFO] {filename}: found {len(matches)} copies; "
            f"selected {selected.relative_to(ROOT)}"
        )

    return selected


def read_csv(filename, required=True):
    path = locate_file(filename, required=required)
    if path is None:
        return None

    try:
        df = pd.read_csv(path)
        checks.append({
            "check": f"Source readable: {filename}",
            "passed": True,
            "detail": f"{len(df)} rows, {len(df.columns)} columns"
        })
        return df
    except Exception as exc:
        checks.append({
            "check": f"Source readable: {filename}",
            "passed": False,
            "detail": str(exc)
        })
        return None


# ============================================================
# 2. OUTPUT AND VALIDATION HELPERS
# ============================================================

def add_check(name, passed, detail):
    checks.append({
        "check": name,
        "passed": bool(passed),
        "detail": str(detail)
    })


def numeric(series):
    return pd.to_numeric(series, errors="coerce")


def save_table(df, filename, description):
    if df is None:
        return

    path = TABLES / filename
    df.to_csv(path, index=True if df.index.name else False,
              encoding="utf-8-sig")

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
        "file": source.name,
        "category": "Appendix",
        "description": description
    })


def short_model_name(name):
    replacements = {
        "NB2_Baseline": "Baseline",
        "NB2_Time_Crowd": "Time + Crowd",
        "NB2_Time_Crowd_Environment": "Time + Crowd + Environment",
    }
    return replacements.get(str(name), str(name))


def audit_markov_timestamps(markov_df, max_gap_seconds=1.5):
    """
    Independently identify timestamp gaps > 1.5 seconds.
    A session with n observations has n-1 adjacent transitions.
    """
    required = {"session_id", "sequence", "timestamp"}
    if markov_df is None or not required.issubset(markov_df.columns):
        return None, None, None

    df = markov_df.copy()
    df["sequence"] = numeric(df["sequence"])
    df["timestamp_parsed"] = pd.to_datetime(
        df["timestamp"], errors="coerce"
    )

    abnormal_rows = []
    session_rows = []
    total_adjacent = 0
    total_valid = 0

    for session_id, group in df.groupby("session_id"):
        group = group.sort_values("sequence").copy()
        group = group.dropna(subset=["timestamp_parsed", "sequence"])

        n_obs = len(group)
        n_adjacent = max(n_obs - 1, 0)
        total_adjacent += n_adjacent

        gaps = group["timestamp_parsed"].diff().dt.total_seconds()
        abnormal_mask = gaps > max_gap_seconds
        abnormal_count = int(abnormal_mask.sum())
        valid_count = n_adjacent - abnormal_count
        total_valid += valid_count

        for idx in group.index[abnormal_mask]:
            pos = group.index.get_loc(idx)
            previous = group.iloc[pos - 1]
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

    audit_summary = {
        "sessions": int(df["session_id"].nunique()),
        "observations": int(len(df)),
        "adjacent_transitions": int(total_adjacent),
        "abnormal_transitions": int(len(abnormal_df)),
        "valid_transitions": int(total_valid),
        "max_gap_seconds": float(max_gap_seconds),
        "invalid_timestamps": int(df["timestamp_parsed"].isna().sum())
    }

    return abnormal_df, session_audit_df, audit_summary


# ============================================================
# 3. LOAD SOURCE DATA
# ============================================================

print("=" * 70)
print("STEP 21 - FINAL REPORT TABLES AND VISUALIZATIONS")
print("=" * 70)

print("\n[1/10] Loading raw datasets...")
poisson = read_csv("wifi_poisson_5min.csv")
events = read_csv("wifi_disconnect_events.csv")
markov_raw = read_csv("wifi_markov_internet.csv")

print("\n[2/10] Loading existing analysis results...")
matrix = read_csv("step10_markov_transition_matrix.csv")
initial = read_csv("step10_markov_initial_distribution.csv")
probability = read_csv("step20_probability_comparison.csv")
model_comparison = read_csv("step16_cv_common_fold_comparison.csv")
heterogeneity = read_csv("by_location.csv")
step19_location = read_csv("step19_by_location.csv")
step19_time = read_csv("step19_morning_afternoon_paired.csv")
step12_gof = read_csv("step12_parametric_bootstrap_gof_summary.csv")
step17_summary = read_csv("clustering_overall_summary.csv")
step18_overall = read_csv("exponential_gof_overall.csv")
step19_overall = read_csv("step19_overall_summary.csv")
step20_key_findings = read_csv("step20_key_findings.csv", required=False)
excluded_transitions = read_csv(
    "step10_excluded_abnormal_transitions.csv",
    required=False
)


# ============================================================
# 4. RAW TIMESTAMP AUDIT
# ============================================================

print("\nAuditing Markov timestamps...")

abnormal_audit, session_time_audit, markov_audit = (
    audit_markov_timestamps(markov_raw, max_gap_seconds=1.5)
)

if markov_audit is not None:
    save_table(
        abnormal_audit,
        "table21_raw_abnormal_transitions.csv",
        "Abnormal adjacent timestamp gaps identified from raw Markov observations"
    )
    save_table(
        session_time_audit,
        "table21_session_timestamp_audit.csv",
        "Per-session observation and timestamp-gap audit"
    )

    add_check(
        "Markov timestamps all parse",
        markov_audit["invalid_timestamps"] == 0,
        f"Invalid timestamps={markov_audit['invalid_timestamps']}"
    )

    add_check(
        "Raw Markov valid transition count",
        markov_audit["valid_transitions"] == (
            markov_audit["adjacent_transitions"]
            - markov_audit["abnormal_transitions"]
        ),
        markov_audit
    )

    if excluded_transitions is not None:
        add_check(
            "Step 10 excluded-transition count matches raw audit",
            len(excluded_transitions) == markov_audit["abnormal_transitions"],
            (
                f"Step 10={len(excluded_transitions)}; "
                f"raw audit={markov_audit['abnormal_transitions']}"
            )
        )

    if abnormal_audit is not None and len(abnormal_audit):
        print(abnormal_audit.to_string(index=False))


# ============================================================
# 5. DATASET OVERVIEW
# ============================================================

print("\n[3/10] Creating dataset overview...")

if poisson is not None:
    required_columns = {
        "session_id", "location_id", "disconnect_events"
    }

    if required_columns.issubset(poisson.columns):
        counts = numeric(poisson["disconnect_events"]).dropna()

        session_count = poisson["session_id"].nunique()
        location_count = poisson["location_id"].nunique()
        event_count = counts.sum()

        dataset_rows = [
            {"metric": "Number of sessions", "value": session_count},
            {"metric": "Number of locations", "value": location_count},
            {"metric": "Total disconnect episodes", "value": event_count},
            {"metric": "Mean disconnects per session", "value": counts.mean()},
            {"metric": "Sample variance", "value": counts.var(ddof=1)},
            {"metric": "Standard deviation", "value": counts.std(ddof=1)},
            {
                "metric": "Fano factor",
                "value": (
                    counts.var(ddof=1) / counts.mean()
                    if counts.mean() > 0 else np.nan
                )
            },
            {"metric": "Minimum disconnect count", "value": counts.min()},
            {"metric": "Maximum disconnect count", "value": counts.max()},
        ]

        if "valid_ticks" in poisson.columns:
            dataset_rows.append({
                "metric": "Total valid ticks",
                "value": numeric(poisson["valid_ticks"]).sum()
            })

        save_table(
            pd.DataFrame(dataset_rows),
            "table21_dataset_overview.csv",
            "Dataset size and descriptive statistics"
        )

        markov_observations = len(markov_raw) if markov_raw is not None else 0
        metrics = [
            ("Sessions", f"{session_count:,}"),
            ("Locations", f"{location_count:,}"),
            ("Disconnect episodes", f"{int(event_count):,}"),
            ("Markov observations", f"{markov_observations:,}")
        ]

        fig, axes = plt.subplots(1, 4, figsize=(13, 3.8))
        for ax, (label, value) in zip(axes, metrics):
            ax.set_axis_off()

            card = FancyBboxPatch(
                (0.04, 0.08), 0.92, 0.82,
                boxstyle="round,pad=0.025",
                transform=ax.transAxes,
                fill=False,
                linewidth=1.2
            )
            ax.add_patch(card)

            ax.text(
                0.5, 0.60, value,
                transform=ax.transAxes,
                ha="center", va="center",
                fontsize=24, fontweight="bold"
            )
            ax.text(
                0.5, 0.31, label,
                transform=ax.transAxes,
                ha="center", va="center",
                fontsize=10.5
            )

        fig.suptitle("Dataset Overview", fontsize=16)
        save_figure(
            "fig21_01_dataset_overview.png",
            "Dataset overview: sessions, locations, disconnect episodes and Markov observations"
        )
    else:
        add_check(
            "Dataset overview required columns",
            False,
            required_columns - set(poisson.columns)
        )


# ============================================================
# 6. MARKOV TRANSITION MATRIX
# ============================================================

print("\n[4/10] Creating Markov transition matrix...")

states = ["Good", "Fair", "Weak", "Disconnected"]

if matrix is not None:
    matrix_df = matrix.copy()
    first_col = matrix_df.columns[0]
    matrix_df = matrix_df.set_index(first_col)
    matrix_df = matrix_df.reindex(index=states, columns=states)
    matrix_df = matrix_df.apply(pd.to_numeric, errors="coerce")

    save_table(
        matrix_df,
        "table21_markov_transition_matrix.csv",
        "Four-state Markov transition probability matrix"
    )

    if matrix_df.shape == (4, 4) and matrix_df.notna().all().all():
        fig, ax = plt.subplots(figsize=(8.5, 6.5))
        im = ax.imshow(
            matrix_df.values,
            vmin=0,
            vmax=1,
            aspect="equal"
        )

        ax.set_xticks(range(4), states, rotation=20)
        ax.set_yticks(range(4), states)
        ax.set_xlabel("Next state")
        ax.set_ylabel("Current state")
        ax.set_title("Four-State Markov Transition Probability Matrix")

        for i in range(4):
            for j in range(4):
                ax.text(
                    j, i, f"{matrix_df.iloc[i, j]:.3f}",
                    ha="center", va="center", fontsize=11
                )

        fig.colorbar(im, ax=ax, label="Transition probability")

        if markov_audit is not None:
            subtitle = (
                f"Estimated from {markov_audit['valid_transitions']:,} valid "
                f"adjacent transitions; {markov_audit['abnormal_transitions']} "
                "abnormal timestamp gap(s) excluded"
            )
        else:
            subtitle = (
                "Transition counts based on the Step 10 timestamp audit; "
                "see audit table for details."
            )

        fig.text(0.5, 0.015, subtitle, ha="center", fontsize=8.5)
        save_figure(
            "fig21_02_markov_transition_matrix.png",
            "Four-state Markov transition probability heatmap"
        )

        row_sums = matrix_df.sum(axis=1)
        add_check(
            "Markov matrix rows sum to one",
            np.allclose(row_sums.values, 1, atol=1e-6),
            row_sums.round(6).to_dict()
        )
        add_check(
            "Markov probabilities are within [0, 1]",
            bool(
                (matrix_df.values >= 0).all()
                and (matrix_df.values <= 1).all()
            ),
            f"Min={matrix_df.values.min():.6f}; Max={matrix_df.values.max():.6f}"
        )
    else:
        add_check(
            "Markov matrix has valid 4x4 values",
            False,
            f"Shape={matrix_df.shape}; missing={int(matrix_df.isna().sum().sum())}"
        )

if initial is not None:
    initial_df = initial.copy()
    if {"state", "initial_probability"}.issubset(initial_df.columns):
        initial_df["initial_probability"] = numeric(
            initial_df["initial_probability"]
        )
        save_table(
            initial_df,
            "table21_markov_initial_distribution.csv",
            "Initial Markov state distribution"
        )
        initial_sum = initial_df["initial_probability"].sum()
        add_check(
            "Initial distribution sums to one",
            np.isclose(initial_sum, 1, atol=1e-6),
            initial_sum
        )


# ============================================================
# 7. ZERO-DISCONNECT PROBABILITY COMPARISON
# ============================================================

print("\n[5/10] Creating zero-disconnect probability comparison...")

if probability is not None:
    model_col = "step10_probability__Model"
    prob_col = "step10_probability__Probability_No_Disconnection"
    lower_col = "step10_probability__CI_95_Lower"
    upper_col = "step10_probability__CI_95_Upper"
    method_col = "step10_probability__Method"

    required = [model_col, prob_col, lower_col, upper_col, method_col]
    missing = [col for col in required if col not in probability.columns]

    if not missing:
        prob_table = probability[required].copy()
        prob_table.columns = [
            "model", "probability_no_disconnect",
            "ci_95_lower", "ci_95_upper", "method"
        ]

        for col in [
            "probability_no_disconnect", "ci_95_lower", "ci_95_upper"
        ]:
            prob_table[col] = numeric(prob_table[col])

        prob_table = prob_table.dropna(
            subset=["model", "probability_no_disconnect"]
        ).drop_duplicates(subset=["model"], keep="first")

        save_table(
            prob_table,
            "table21_probability_comparison.csv",
            "Model-based probability of zero disconnects and 95% CI"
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
        ].copy()

        add_check(
            "Probability confidence intervals contain point estimates",
            len(valid) == len(prob_table),
            f"{len(valid)} valid rows / {len(prob_table)} total rows"
        )

        if len(valid):
            valid = valid.sort_values("probability_no_disconnect")
            x = valid["probability_no_disconnect"].to_numpy()
            lower = valid["ci_95_lower"].to_numpy()
            upper = valid["ci_95_upper"].to_numpy()

            fig, ax = plt.subplots(figsize=(11, 6.5))
            y = np.arange(len(valid))

            ax.errorbar(
                x, y,
                xerr=np.vstack([x - lower, upper - x]),
                fmt="o", markersize=8, capsize=5, linewidth=1.8
            )

            ax.set_xscale("log")
            ax.set_yticks(y, valid["model"].astype(str))
            ax.set_xlabel(
                "Probability of zero disconnects (log scale)"
            )
            ax.set_title(
                "Probability of No Disconnects in a 5-Minute Window"
            )
            ax.grid(True, axis="x", which="both", alpha=0.25)

            fig.text(
                0.5, 0.015,
                (
                    "Poisson/NB2: count-process probability. "
                    "Markov: probability of avoiding the Disconnected state. "
                    "These are complementary, not identical estimands."
                ),
                ha="center", fontsize=8.5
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
            "Probability comparison required columns",
            False,
            missing
        )


# ============================================================
# 8. NB2 LOLO MODEL COMPARISON
# ============================================================

print("\n[6/10] Creating NB2 model comparison...")

if model_comparison is not None:
    required = {
        "model", "common_folds",
        "mean_test_MAE", "mean_test_RMSE", "mean_test_log_score"
    }

    if required.issubset(model_comparison.columns):
        model_df = model_comparison.copy()

        for col in [
            "common_folds", "mean_test_MAE",
            "mean_test_RMSE", "mean_test_log_score"
        ]:
            model_df[col] = numeric(model_df[col])

        model_df = model_df.sort_values("model")
        model_df["display_name"] = model_df["model"].apply(short_model_name)

        save_table(
            model_df.drop(columns=["display_name"]),
            "table21_lolo_model_comparison.csv",
            "LOLO cross-validation using common location folds"
        )

        fig, axes = plt.subplots(1, 3, figsize=(15, 5.8))
        metrics = [
            ("mean_test_MAE", "Test MAE", "lower is better"),
            ("mean_test_RMSE", "Test RMSE", "lower is better"),
            ("mean_test_log_score", "Test Log Score", "higher is better")
        ]

        for ax, (column, title, note) in zip(axes, metrics):
            values = model_df[column].to_numpy()
            labels = model_df["display_name"].tolist()
            positions = np.arange(len(model_df))

            bars = ax.barh(positions, values)
            ax.set_yticks(positions, labels)
            ax.invert_yaxis()
            ax.set_title(f"{title}\n({note})", fontsize=11)
            ax.grid(True, axis="x", alpha=0.25)
            ax.set_axisbelow(True)

            for bar, value in zip(bars, values):
                if value >= 0:
                    ax.text(
                        bar.get_width(),
                        bar.get_y() + bar.get_height() / 2,
                        f" {value:.3f}",
                        va="center", ha="left", fontsize=9
                    )
                else:
                    ax.text(
                        bar.get_width(),
                        bar.get_y() + bar.get_height() / 2,
                        f" {value:.3f}",
                        va="center", ha="right", fontsize=9
                    )

        fig.suptitle(
            "NB2 Model Comparison - LOLO Common Folds",
            fontsize=14
        )
        fig.text(
            0.5, 0.015,
            "All models are compared on the same common location folds.",
            ha="center", fontsize=9
        )
        save_figure(
            "fig21_04_lolo_model_comparison.png",
            "MAE, RMSE and log score comparison across common location folds"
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
    else:
        add_check(
            "LOLO required columns",
            False,
            required - set(model_comparison.columns)
        )


# ============================================================
# 9. LOCATION HETEROGENEITY
# ============================================================

print("\n[7/10] Creating location analysis...")

if heterogeneity is not None:
    required = {
        "location_id", "count", "mean",
        "std", "median", "minimum", "maximum", "range"
    }

    if required.issubset(heterogeneity.columns):
        location_df = heterogeneity[
            [
                "location_id", "count", "mean", "std",
                "median", "minimum", "maximum", "range"
            ]
        ].copy()

        for col in [
            "count", "mean", "std", "median",
            "minimum", "maximum", "range"
        ]:
            location_df[col] = numeric(location_df[col])

        location_df = location_df.sort_values("location_id")
        save_table(
            location_df,
            "table21_disconnects_by_location.csv",
            "Descriptive disconnect statistics by location"
        )

        if (
            poisson is not None
            and {"location_id", "time_slot", "disconnect_events"}.issubset(
                poisson.columns
            )
        ):
            plot_data = poisson[
                ["location_id", "time_slot", "disconnect_events"]
            ].copy()

            plot_data["disconnect_events"] = numeric(
                plot_data["disconnect_events"]
            )
            plot_data = plot_data.dropna(
                subset=["location_id", "time_slot", "disconnect_events"]
            )
            plot_data["location_id"] = plot_data["location_id"].astype(str)
            plot_data["time_slot"] = plot_data["time_slot"].astype(str)

            location_order = sorted(plot_data["location_id"].unique())
            time_slots = sorted(plot_data["time_slot"].unique())
            x_positions = np.arange(len(location_order))

            fig, ax = plt.subplots(figsize=(13, 6.5))
            offsets = np.linspace(
                -0.12, 0.12, max(len(time_slots), 2)
            )

            for idx, slot in enumerate(time_slots):
                subset = plot_data[plot_data["time_slot"] == slot]
                values, positions = [], []

                for location_idx, location in enumerate(location_order):
                    row = subset[subset["location_id"] == location]
                    if len(row):
                        values.append(row["disconnect_events"].mean())
                        positions.append(x_positions[location_idx] + offsets[idx])

                ax.scatter(
                    positions, values, s=48, alpha=0.85, label=slot
                )

            means = (
                plot_data.groupby("location_id")["disconnect_events"]
                .mean()
                .reindex(location_order)
            )
            ax.scatter(
                x_positions, means.values,
                marker="D", s=75, label="Location mean", zorder=5
            )

            ax.set_xticks(x_positions, location_order, rotation=45)
            ax.set_xlabel("Location")
            ax.set_ylabel("Disconnect episodes per 5-minute session")
            ax.set_title("Disconnect Episodes by Location and Time Slot")
            ax.legend(title="Observation", frameon=True)
            ax.grid(True, axis="y", alpha=0.25)

            fig.text(
                0.5, 0.015,
                (
                    "Points represent session observations; diamonds represent "
                    "location means. Two sessions were planned per location."
                ),
                ha="center", fontsize=8.5
            )
            save_figure(
                "fig21_05_disconnects_by_location.png",
                "Session-level disconnect episodes by location and time slot, with location means"
            )

            session_counts = plot_data.groupby("location_id").size()
            add_check(
                "Two session observations per location",
                len(session_counts) == 15 and (session_counts == 2).all(),
                session_counts.to_dict()
            )
        else:
            fig, ax = plt.subplots(figsize=(12, 6))
            ax.bar(location_df["location_id"], location_df["mean"])
            ax.set_xlabel("Location")
            ax.set_ylabel("Mean disconnect episodes per session")
            ax.set_title("Mean Disconnect Episodes by Location")
            ax.tick_params(axis="x", rotation=45)
            save_figure(
                "fig21_05_disconnects_by_location.png",
                "Mean disconnect episodes across locations"
            )
    else:
        add_check(
            "Location heterogeneity required columns",
            False,
            required - set(heterogeneity.columns)
        )

if step19_location is not None:
    save_table(
        step19_location,
        "table21_step19_location_analysis.csv",
        "Location-level conditional timing analysis"
    )


# ============================================================
# 10. MORNING-AFTERNOON AND DIAGNOSTIC TABLES
# ============================================================

print("\n[8/10] Saving time comparison and diagnostic tables...")

diagnostic_tables = [
    (
        step19_time,
        "table21_morning_afternoon_comparison.csv",
        "Paired Morning-Afternoon comparison"
    ),
    (
        step12_gof,
        "table21_poisson_nb2_gof.csv",
        "Parametric bootstrap goodness-of-fit results"
    ),
    (
        step17_summary,
        "table21_clustering_summary.csv",
        "Disconnect clustering diagnostic summary"
    ),
    (
        step18_overall,
        "table21_exponential_gof.csv",
        "Exponential interarrival goodness-of-fit results"
    ),
    (
        step19_overall,
        "table21_conditional_uniformity.csv",
        "Conditional event-time uniformity results"
    ),
    (
        step20_key_findings,
        "table21_final_key_findings.csv",
        "Final key findings from Step 20"
    ),
]

for df, filename, description in diagnostic_tables:
    if df is not None:
        save_table(df, filename, description)


# ============================================================
# 11. INTERARRIVAL DISTRIBUTION
# ============================================================

print("\n[9/10] Creating interarrival distribution...")

if events is not None:
    required = {"session_id", "start_seq"}

    if required.issubset(events.columns):
        gap_values = []

        for session_id, group in events.groupby("session_id"):
            positions = np.sort(
                numeric(group["start_seq"]).dropna().values
            )

            # Do not calculate gaps across different sessions.
            if len(positions) >= 2:
                gaps = np.diff(positions)
                gaps = gaps[gaps > 0]
                gap_values.extend(gaps)

        if len(gap_values):
            gap_values = np.asarray(gap_values, dtype=float)
            gap_mean = np.mean(gap_values)
            gap_std = np.std(gap_values, ddof=1)

            gap_summary = pd.DataFrame([{
                "number_of_internal_gaps": len(gap_values),
                "mean_gap_sec": gap_mean,
                "median_gap_sec": np.median(gap_values),
                "std_gap_sec": gap_std,
                "cv_gap": gap_std / gap_mean if gap_mean > 0 else np.nan,
                "minimum_gap_sec": np.min(gap_values),
                "maximum_gap_sec": np.max(gap_values)
            }])

            save_table(
                gap_summary,
                "table21_interarrival_summary.csv",
                "Descriptive summary of within-session interarrival times"
            )
            save_table(
                pd.DataFrame({"interarrival_sec": gap_values}),
                "table21_interarrival_observations.csv",
                "Within-session interarrival observations"
            )

            # Display is truncated at 40 seconds, but each bin's height
            # is a proportion of ALL gaps. Thus the displayed area can be
            # less than 1 when observations exceed 40 seconds.
            DISPLAY_MAX = 40
            BIN_WIDTH = 2
            total_gaps = len(gap_values)
            outside_count = int((gap_values > DISPLAY_MAX).sum())
            outside_percent = 100 * outside_count / total_gaps

            fig, ax = plt.subplots(figsize=(10.5, 6))
            bins = np.arange(0, DISPLAY_MAX + BIN_WIDTH, BIN_WIDTH)
            weights = np.ones(total_gaps) / total_gaps

            ax.hist(
                gap_values,
                bins=bins,
                weights=weights,
                alpha=0.78,
                edgecolor="black",
                linewidth=0.35
            )

            ax.set_xlim(0, DISPLAY_MAX)
            ax.set_xlabel("Interarrival time (seconds; sequence-based)")
            ax.set_ylabel("Proportion of all within-session gaps per bin")
            ax.set_title("Observed Interarrival-Time Distribution")
            ax.grid(True, axis="y", alpha=0.25)

            ax.text(
                0.97, 0.95,
                (
                    f"Displayed range: 0-{DISPLAY_MAX} sec\n"
                    f"Outside range: {outside_count:,} "
                    f"({outside_percent:.1f}%)\n"
                    f"Total gaps: {total_gaps:,}"
                ),
                transform=ax.transAxes,
                ha="right", va="top", fontsize=9,
                bbox={
                    "boxstyle": "round",
                    "facecolor": "white",
                    "alpha": 0.85
                }
            )

            fig.text(
                0.5, 0.015,
                (
                    "Only 0-40 seconds are displayed. Bin heights are proportions "
                    "of all gaps (not renormalized after truncation); all gaps "
                    "are included in the summary table."
                ),
                ha="center", fontsize=8.2
            )

            save_figure(
                "fig21_06_interarrival_distribution.png",
                "Within-session interarrival distribution with a focused 0-40 second display range"
            )

            add_check(
                "Interarrival observations are positive",
                bool((gap_values > 0).all()),
                f"{len(gap_values)} positive gaps"
            )
            add_check(
                "Interarrival display accounts for all observations",
                len(gap_values[gap_values <= DISPLAY_MAX])
                + len(gap_values[gap_values > DISPLAY_MAX]) == total_gaps,
                (
                    f"Displayed range={int((gap_values <= DISPLAY_MAX).sum())}; "
                    f"outside={outside_count}; total={total_gaps}"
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
# 12. APPENDIX FIGURES
# ============================================================

print("\n[10/10] Collecting appendix figures...")

appendix_candidates = {
    "fano_factor_by_session.png": "Session-level Fano factor diagnostic",
    "average_autocorrelation.png": "Average autocorrelation diagnostic",
    "mean_autocorrelation.png": "Mean autocorrelation diagnostic",
    "exponential_qq_overall.png": "Exponential quantile-quantile diagnostic",
    "exponential_histogram_overall.png": "Exponential goodness-of-fit histogram",
    "conditional_uniformity_pvalues.png": "Conditional uniformity test diagnostics",
    "step12_parametric_bootstrap_gof.png": "Poisson and NB2 parametric bootstrap goodness-of-fit",
    "nb_residual_diagnostic.png": "Negative Binomial residual diagnostics",
    "step16_cv_model_comparison.png": "Existing LOLO cross-validation diagnostic",
    "group_heterogeneity.png": "Group heterogeneity diagnostic",
    "location_heterogeneity.png": "Location heterogeneity diagnostic",
    "runs_difference_by_session.png": "Runs-test session diagnostic",
    "interarrival_cv_by_session.png": "Interarrival coefficient of variation by session",
    "disconnect_by_location.png": "Disconnect events by location",
    "exponential_gof_pvalues_by_location.png": "Exponential goodness-of-fit p-values by location",
    "disconnect_rate_by_location.png": "Disconnect rate by location",
    "disconnect_rate_by_session.png": "Disconnect rate by session"
}

for filename, description in appendix_candidates.items():
    source = locate_file(filename, required=False)
    save_appendix_figure(source, description)


# ============================================================
# 13. RAW DATA VALIDATION
# ============================================================

print("\nValidating raw dataset...")

if poisson is not None:
    required = {"session_id", "location_id", "disconnect_events"}

    if required.issubset(poisson.columns):
        session_count = poisson["session_id"].nunique()
        location_count = poisson["location_id"].nunique()
        event_count = numeric(poisson["disconnect_events"]).sum()

        add_check("Expected 30 sessions", session_count == 30, session_count)
        add_check("Expected 15 locations", location_count == 15, location_count)
        add_check(
            "Expected 1322 disconnect episodes",
            int(event_count) == 1322,
            int(event_count)
        )
        add_check(
            "One row per session",
            len(poisson) == poisson["session_id"].nunique(),
            f"{len(poisson)} rows; {poisson['session_id'].nunique()} unique sessions"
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

    required = {"session_id", "sequence", "timestamp"}
    if required.issubset(markov_raw.columns):
        observations_per_session = markov_raw.groupby("session_id").size()

        add_check(
            "All 30 Markov sessions have 300 observations",
            (
                len(observations_per_session) == 30
                and (observations_per_session == 300).all()
            ),
            (
                f"{len(observations_per_session)} sessions; "
                f"counts range {observations_per_session.min()}-"
                f"{observations_per_session.max()}"
            )
        )

        duplicate_timestamps = markov_raw.duplicated(
            subset=["session_id", "timestamp"]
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
    "fig21_06_interarrival_distribution.png"
]

for filename in required_main_figures:
    path = FIG_MAIN / filename
    add_check(
        f"Required main figure: {filename}",
        path.exists() and path.stat().st_size > 0,
        f"{path.stat().st_size} bytes" if path.exists() else "Not generated"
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
    "table21_conditional_uniformity.csv"
]

for filename in required_tables:
    path = TABLES / filename
    add_check(
        f"Required table: {filename}",
        path.exists() and path.stat().st_size > 0,
        f"{path.stat().st_size} bytes" if path.exists() else "Not generated"
    )


# ============================================================
# 16. CATALOGS
# ============================================================

figure_df = pd.DataFrame(figure_catalog)
table_df = pd.DataFrame(table_catalog)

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


# ============================================================
# 17. CONSISTENCY CHECKS
# ============================================================

check_df = pd.DataFrame(checks)

if len(check_df):
    check_df.to_csv(
        OUTPUT / "step21_consistency_checks.csv",
        index=False,
        encoding="utf-8-sig"
    )

    passed = int(check_df["passed"].fillna(False).sum())
    failed = int((~check_df["passed"].fillna(False)).sum())
else:
    passed = 0
    failed = 0


# ============================================================
# 18. REPORT NOTES
# ============================================================

audit_text = (
    str(markov_audit) if markov_audit is not None
    else "Markov timestamp audit unavailable."
)

notes = f"""
STEP 21 - FINAL REPORT TABLES AND VISUALIZATIONS
UIT WIFI STABILITY RESEARCH
MEMBER: TV3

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
The observational unit for the count analysis is the five-minute
session. The Markov dataset contains 9000 observations, with
300 observations per session.

2. POISSON AND NEGATIVE BINOMIAL

The pooled session-level counts exhibit overdispersion.
The Poisson model is retained as a baseline reference.
NB2 accommodates overdispersion, but goodness-of-fit diagnostics
still indicate limitations.

3. NB2 REGRESSION

The Time + Crowd model is a competitive predictive candidate.
The Environment model has a slightly lower MAE, but does not show
a decisive improvement across the common-fold comparison.

4. MARKOV CHAIN

The four-state Markov model describes transitions among Good,
Fair, Weak and Disconnected states. The transition matrix is
estimated after excluding adjacent observations separated by
more than 1.5 seconds. See the raw timestamp audit tables.

5. ZERO-DISCONNECT PROBABILITY

The Poisson, NB2 and Markov estimates use different model
structures and event definitions.

Poisson and NB2 estimate a zero-event probability under
count-process models. Markov estimates the probability of
avoiding the Disconnected state over a state sequence.

These are complementary model-based estimates, not
interchangeable estimates of an identical quantity under
identical assumptions.

6. INTERARRIVAL ANALYSIS

Interarrival times are calculated within each session using
event sequence positions. Gaps between separate sessions are
never combined. The main histogram displays 0-40 seconds only.
Its bin heights are proportions of all gaps, so the displayed
area is not renormalized to one when some gaps exceed 40 seconds.
All observations remain in the descriptive summary.

7. CONDITIONAL UNIFORMITY

Failure to reject conditional uniformity does not prove that
the full homogeneous Poisson process assumptions hold.
Independent increments must not be inferred from this test alone.

8. LOCATION ANALYSIS

There are two sessions per location. Individual Morning and
Afternoon observations are displayed alongside location means.
Location-level comparisons should be interpreted cautiously.

9. LIMITATIONS

There are 30 sessions and 15 locations. Some environmental
groups are sparse. Location-level and subgroup comparisons
should therefore be interpreted cautiously.

Step 21 is a reporting and visualization step. No statistical
model is refitted and raw data are not modified.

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
print("STEP 21 COMPLETED")
print("=" * 70)
print(f"Output directory: {OUTPUT}")
print("Main figures:", len(list(FIG_MAIN.glob("*.png"))))
print("Appendix figures:", len(list(FIG_APPENDIX.glob("*.png"))))
print("Tables:", len(list(TABLES.glob("*.csv"))))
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
    print(f"{path.name} | {path.stat().st_size:,} bytes")

print("\nAPPENDIX FIGURES:")
for path in sorted(FIG_APPENDIX.glob("*.png")):
    print(f"{path.name} | {path.stat().st_size:,} bytes")

print("\nTABLES:")
for path in sorted(TABLES.glob("*.csv")):
    print(f"{path.name} | {path.stat().st_size:,} bytes")

print("\nSTEP 21 FINISHED")
