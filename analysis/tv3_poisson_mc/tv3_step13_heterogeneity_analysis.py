
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


# ============================================================
# STEP 13: SESSION HETEROGENEITY ANALYSIS
# ============================================================

INPUT_FILE = Path("data/processed/wifi_poisson_5min.csv")
OUTPUT_DIR = Path("results/tv3_step13_heterogeneity")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

TARGET = "disconnect_events"

GROUPS = {
    "location": "location_id",
    "time_slot": "time_slot",
    "crowd": "crowd_level",
    "environment": "environment",
}


# ------------------------------------------------------------
# 1. LOAD AND VALIDATE DATA
# ------------------------------------------------------------

if not INPUT_FILE.exists():
    raise FileNotFoundError(f"Cannot find input file: {INPUT_FILE}")

df = pd.read_csv(INPUT_FILE)

required_columns = [TARGET] + list(GROUPS.values())
missing = [col for col in required_columns if col not in df.columns]

if missing:
    raise ValueError(f"Missing columns: {missing}")

df[TARGET] = pd.to_numeric(df[TARGET], errors="coerce")
df = df.dropna(subset=required_columns).copy()

print("=" * 65)
print("STEP 13 - SESSION HETEROGENEITY ANALYSIS")
print("=" * 65)

print(f"Number of sessions: {len(df)}")
print(f"Total disconnect events: {df[TARGET].sum():.0f}")
print(f"Overall mean: {df[TARGET].mean():.4f}")
print(f"Overall variance: {df[TARGET].var():.4f}")


# ------------------------------------------------------------
# 2. DESCRIPTIVE STATISTICS BY GROUP
# ------------------------------------------------------------

summary_tables = {}

for name, column in GROUPS.items():

    grouped = df.groupby(column)[TARGET].agg(
        count="count",
        mean="mean",
        std="std",
        median="median",
        minimum="min",
        maximum="max",
    )

    grouped["range"] = grouped["maximum"] - grouped["minimum"]

    grouped = grouped.reset_index()

    summary_tables[name] = grouped

    output_file = OUTPUT_DIR / f"by_{name}.csv"
    grouped.to_csv(output_file, index=False)

    print(f"\n{'=' * 55}")
    print(f"BY {name.upper()}")
    print("=" * 55)
    print(grouped.to_string(index=False))


# ------------------------------------------------------------
# 3. DESCRIPTIVE ETA-SQUARED
# ------------------------------------------------------------

# Eta-squared = between-group sum of squares / total sum
# of squares. This is descriptive, not causal.

overall_mean = df[TARGET].mean()

total_ss = ((df[TARGET] - overall_mean) ** 2).sum()

eta_rows = []

for name, column in GROUPS.items():

    grouped = df.groupby(column)[TARGET].agg(
        count="count",
        mean="mean"
    )

    between_ss = (
        grouped["count"] *
        (grouped["mean"] - overall_mean) ** 2
    ).sum()

    eta_squared = between_ss / total_ss if total_ss > 0 else np.nan

    eta_rows.append({
        "factor": name,
        "number_of_groups": len(grouped),
        "eta_squared": eta_squared,
        "descriptive_percentage": eta_squared * 100
    })

eta_df = pd.DataFrame(eta_rows)

eta_df.to_csv(
    OUTPUT_DIR / "descriptive_eta_squared.csv",
    index=False
)

print("\n" + "=" * 65)
print("DESCRIPTIVE ETA-SQUARED")
print("=" * 65)
print(eta_df.to_string(index=False))


# ------------------------------------------------------------
# 4. PLOT: LOCATION MEANS AND INDIVIDUAL SESSIONS
# ------------------------------------------------------------

location_column = GROUPS["location"]

location_summary = (
    df.groupby(location_column)[TARGET]
    .agg(["mean", "count"])
    .sort_values("mean", ascending=False)
)

fig, ax = plt.subplots(figsize=(12, 6))

ax.bar(
    location_summary.index.astype(str),
    location_summary["mean"]
)

# Overlay the two session observations for each location.
for i, location in enumerate(location_summary.index):

    values = df.loc[
        df[location_column] == location, TARGET
    ].values

    offsets = np.linspace(-0.08, 0.08, len(values))

    ax.scatter(
        np.full(len(values), i) + offsets,
        values,
        color="black",
        zorder=3,
        s=35
    )

ax.set_title("Mean Disconnect Events by Location")
ax.set_xlabel("Location")
ax.set_ylabel("Disconnect Events per 5-minute Session")
ax.tick_params(axis="x", rotation=45)
ax.grid(axis="y", alpha=0.25)

fig.tight_layout()
fig.savefig(
    OUTPUT_DIR / "location_heterogeneity.png",
    dpi=300
)
plt.close(fig)


# ------------------------------------------------------------
# 5. PLOT: TIME, CROWD, ENVIRONMENT
# ------------------------------------------------------------

plot_factors = [
    ("time_slot", "Disconnect Events by Time Slot"),
    ("crowd_level", "Disconnect Events by Crowd Level"),
    ("environment", "Disconnect Events by Environment"),
]

fig, axes = plt.subplots(1, 3, figsize=(16, 5))

for ax, (column, title) in zip(axes, plot_factors):

    categories = list(df[column].dropna().unique())

    values = [
        df.loc[df[column] == category, TARGET].values
        for category in categories
    ]

    ax.boxplot(values, tick_labels=categories, showmeans=True)

    # Overlay individual session observations.
    for i, category_values in enumerate(values, start=1):

        jitter = np.linspace(
            -0.06, 0.06, len(category_values)
        )

        ax.scatter(
            np.full(len(category_values), i) + jitter,
            category_values,
            color="black",
            alpha=0.7,
            s=25
        )

    ax.set_title(title)
    ax.set_ylabel("Disconnect Events")
    ax.tick_params(axis="x", rotation=25)
    ax.grid(axis="y", alpha=0.25)

fig.tight_layout()
fig.savefig(
    OUTPUT_DIR / "group_heterogeneity.png",
    dpi=300
)
plt.close(fig)


# ------------------------------------------------------------
# 6. SAVE OVERALL SUMMARY
# ------------------------------------------------------------

overall_summary = pd.DataFrame([{
    "number_of_sessions": len(df),
    "total_disconnect_events": df[TARGET].sum(),
    "mean_disconnect_events": df[TARGET].mean(),
    "variance_disconnect_events": df[TARGET].var(),
    "std_disconnect_events": df[TARGET].std(),
    "minimum": df[TARGET].min(),
    "maximum": df[TARGET].max(),
    "fano_factor": (
        df[TARGET].var() / df[TARGET].mean()
        if df[TARGET].mean() > 0 else np.nan
    )
}])

overall_summary.to_csv(
    OUTPUT_DIR / "overall_summary.csv",
    index=False
)


# ------------------------------------------------------------
# 7. FINISH
# ------------------------------------------------------------

print("\n" + "=" * 65)
print("STEP 13 COMPLETED")
print("=" * 65)

print(f"Output folder: {OUTPUT_DIR.resolve()}")

for file in sorted(OUTPUT_DIR.iterdir()):
    print(f" - {file.name}")

