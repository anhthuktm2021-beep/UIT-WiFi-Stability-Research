
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


# ============================================================
# TV3 STEP 8: NEGATIVE BINOMIAL vs MARKOV CHAIN
# ============================================================

ROOT = Path(__file__).resolve().parents[1]

INPUT_FILE = ROOT / "data" / "processed" / "wifi_markov_internet.csv"
OUTPUT_DIR = ROOT / "results" / "tv3"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Results from TV3 Step 4-7
NB_MEAN = 44.0666
NB_ALPHA = 0.365010
NB_VARIANCE = NB_MEAN + NB_ALPHA * (NB_MEAN ** 2)

# ------------------------------------------------------------
# 1. LOAD DATA
# ------------------------------------------------------------

df = pd.read_csv(INPUT_FILE)

required_columns = [
    "timestamp",
    "session_id",
    "time_slot",
    "location_id",
    "crowd_level",
    "target",
    "status",
    "prev_status",
]

missing = [c for c in required_columns if c not in df.columns]

if missing:
    raise ValueError(f"Missing required columns: {missing}")

# Keep Internet observations only
df = df[
    df["target"].astype(str).str.strip().str.lower() == "internet"
].copy()

df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")

df["status"] = df["status"].astype(str).str.strip()
df["prev_status"] = df["prev_status"].astype(str).str.strip()

df = df.dropna(subset=["session_id", "timestamp", "status"])

df = df.sort_values(["session_id", "timestamp"])

if df.empty:
    raise ValueError("No Internet observations found.")

print("=" * 65)
print("STEP 8: NEGATIVE BINOMIAL AND MARKOV CHAIN COMPARISON")
print("=" * 65)

print("\nDATA OVERVIEW")
print("Number of rows:", len(df))
print("Number of sessions:", df["session_id"].nunique())
print("Number of locations:", df["location_id"].nunique())
print("Observed statuses:", sorted(df["status"].unique()))


# ------------------------------------------------------------
# 2. THREE-STATE MARKOV CHAIN
# ------------------------------------------------------------

# Use prev_status and status to identify observed transitions.
transitions = df[
    df["prev_status"].notna()
    & df["status"].notna()
    & (df["prev_status"] != "")
    & (df["prev_status"].str.lower() != "nan")
].copy()

state_order = ["Good", "Fair", "Disconnected"]

# Keep only recognized states for the 3-state matrix.
transitions_3 = transitions[
    transitions["prev_status"].isin(state_order)
    & transitions["status"].isin(state_order)
].copy()

transition_counts_3 = pd.crosstab(
    transitions_3["prev_status"],
    transitions_3["status"]
).reindex(
    index=state_order,
    columns=state_order,
    fill_value=0
)

row_totals_3 = transition_counts_3.sum(axis=1).replace(0, np.nan)

transition_prob_3 = transition_counts_3.div(
    row_totals_3, axis=0
).fillna(0)

transition_counts_3.to_csv(
    OUTPUT_DIR / "markov_3state_transition_counts.csv"
)

transition_prob_3.to_csv(
    OUTPUT_DIR / "markov_3state_transition_probabilities.csv"
)

print("\nTHREE-STATE MARKOV TRANSITION COUNTS")
print(transition_counts_3)

print("\nTHREE-STATE MARKOV TRANSITION PROBABILITIES")
print(transition_prob_3.round(4))


# ------------------------------------------------------------
# 3. TWO-STATE MARKOV CHAIN
# ------------------------------------------------------------

def to_binary_state(value):
    value = str(value).strip().lower()

    if value == "disconnected":
        return "Disconnected"

    return "Connected"


transitions["previous_binary"] = (
    transitions["prev_status"].apply(to_binary_state)
)

transitions["current_binary"] = (
    transitions["status"].apply(to_binary_state)
)

binary_order = ["Connected", "Disconnected"]

transition_counts_2 = pd.crosstab(
    transitions["previous_binary"],
    transitions["current_binary"]
).reindex(
    index=binary_order,
    columns=binary_order,
    fill_value=0
)

row_totals_2 = transition_counts_2.sum(axis=1).replace(0, np.nan)

transition_prob_2 = transition_counts_2.div(
    row_totals_2, axis=0
).fillna(0)

transition_counts_2.to_csv(
    OUTPUT_DIR / "markov_2state_transition_counts.csv"
)

transition_prob_2.to_csv(
    OUTPUT_DIR / "markov_2state_transition_probabilities.csv"
)

print("\nTWO-STATE MARKOV TRANSITION COUNTS")
print(transition_counts_2)

print("\nTWO-STATE MARKOV TRANSITION PROBABILITIES")
print(transition_prob_2.round(4))


# ------------------------------------------------------------
# 4. STATE OCCUPANCY
# ------------------------------------------------------------

df["binary_state"] = df["status"].apply(to_binary_state)

state_counts = df["status"].value_counts().reindex(
    state_order, fill_value=0
)

state_occupancy = (
    state_counts / state_counts.sum()
).rename("proportion").to_frame()

state_occupancy["percentage"] = (
    state_occupancy["proportion"] * 100
)

state_occupancy.to_csv(
    OUTPUT_DIR / "markov_state_occupancy.csv"
)

connected_ratio = (
    df["binary_state"] == "Connected"
).mean()

disconnected_ratio = (
    df["binary_state"] == "Disconnected"
).mean()

print("\nSTATE OCCUPANCY")
print(state_occupancy.round(4))

print(f"\nConnected proportion: {connected_ratio:.4f}")
print(f"Disconnected proportion: {disconnected_ratio:.4f}")


# ------------------------------------------------------------
# 5. DISCONNECTION EPISODE STARTS BY SESSION
# ------------------------------------------------------------

# An episode start is a transition:
# Connected -> Disconnected.
transitions["is_disconnect_start"] = (
    (transitions["previous_binary"] == "Connected")
    & (transitions["current_binary"] == "Disconnected")
).astype(int)

# A transition from Disconnected -> Disconnected is NOT a new episode.
session_entries = (
    transitions.groupby("session_id")["is_disconnect_start"]
    .sum()
    .rename("disconnect_episode_starts")
)

session_metadata = (
    df.groupby("session_id")
    .agg(
        time_slot=("time_slot", "first"),
        location_id=("location_id", "first"),
        crowd_level=("crowd_level", "first"),
        total_ticks=("status", "size"),
        start_time=("timestamp", "min"),
        end_time=("timestamp", "max"),
        disconnected_ticks=(
            "binary_state",
            lambda x: (x == "Disconnected").sum()
        )
    )
)

session_summary = session_metadata.join(
    session_entries, how="left"
).fillna({"disconnect_episode_starts": 0})

session_summary["duration_seconds"] = (
    session_summary["end_time"] - session_summary["start_time"]
).dt.total_seconds()

session_summary["disconnected_proportion"] = (
    session_summary["disconnected_ticks"]
    / session_summary["total_ticks"]
)

session_summary.to_csv(
    OUTPUT_DIR / "markov_session_summary.csv"
)

print("\nSESSION-LEVEL MARKOV SUMMARY")
print(
    session_summary[
        [
            "time_slot",
            "location_id",
            "crowd_level",
            "total_ticks",
            "disconnect_episode_starts",
            "disconnected_proportion",
            "duration_seconds"
        ]
    ].head(10).round(4)
)

mean_episode_starts = session_summary[
    "disconnect_episode_starts"
].mean()

print(
    "\nMean Markov disconnection episode starts per session:",
    round(mean_episode_starts, 4)
)


# ------------------------------------------------------------
# 6. COMPARISON WITH NEGATIVE BINOMIAL
# ------------------------------------------------------------

comparison = pd.DataFrame([
    {
        "Model": "Negative Binomial NB2",
        "Model purpose": "Count of disconnection events per 5-minute window",
        "Main output": "Expected count and dispersion",
        "Estimated mean": NB_MEAN,
        "Estimated variance": NB_VARIANCE,
        "Additional metric": NB_ALPHA,
        "Additional metric name": "Alpha"
    },
    {
        "Model": "Markov Chain (2-state)",
        "Model purpose": "Transitions between Connected and Disconnected",
        "Main output": "Transition probabilities",
        "Estimated mean": mean_episode_starts,
        "Estimated variance": np.nan,
        "Additional metric": disconnected_ratio,
        "Additional metric name": "Disconnected proportion"
    }
])

comparison.to_csv(
    OUTPUT_DIR / "nb_markov_comparison.csv",
    index=False
)

print("\nMODEL COMPARISON")
print(comparison.to_string(index=False))

print("\nIMPORTANT INTERPRETATION")
print(
    "NB count and Markov episode-start count may use different "
    "event definitions. Do not treat them as directly equivalent."
)
print(
    "NB models event counts in a 5-minute window, whereas Markov "
    "models the sequence of Internet states."
)


# ------------------------------------------------------------
# 7. SAVE A TEXT REPORT
# ------------------------------------------------------------

report_path = OUTPUT_DIR / "nb_markov_comparison_report.txt"

with open(report_path, "w", encoding="utf-8") as f:
    f.write("TV3 STEP 8: NEGATIVE BINOMIAL AND MARKOV CHAIN\n")
    f.write("=" * 60 + "\n\n")

    f.write("DATA OVERVIEW\n")
    f.write(f"Number of observations: {len(df)}\n")
    f.write(f"Number of sessions: {df['session_id'].nunique()}\n\n")

    f.write("NEGATIVE BINOMIAL MODEL (STEP 4-7)\n")
    f.write(f"Estimated mean: {NB_MEAN:.4f}\n")
    f.write(f"Estimated alpha: {NB_ALPHA:.6f}\n")
    f.write(f"NB2 theoretical variance: {NB_VARIANCE:.4f}\n\n")

    f.write("MARKOV CHAIN RESULTS\n")
    f.write("Two-state transition probability matrix:\n")
    f.write(transition_prob_2.round(4).to_string())
    f.write("\n\n")

    f.write("Three-state transition probability matrix:\n")
    f.write(transition_prob_3.round(4).to_string())
    f.write("\n\n")

    f.write(f"Connected proportion: {connected_ratio:.4f}\n")
    f.write(f"Disconnected proportion: {disconnected_ratio:.4f}\n")
    f.write(
        "Mean episode starts per session: "
        f"{mean_episode_starts:.4f}\n\n"
    )

    f.write("CONCLUSION\n")
    f.write(
        "The Negative Binomial model describes the number of "
        "disconnection events within a time window and accounts "
        "for overdispersion.\n"
    )
    f.write(
        "The Markov Chain describes the temporal dependence and "
        "transition probabilities between Internet connection states.\n"
    )
    f.write(
        "These models provide complementary information and should "
        "not be ranked directly using AIC or accuracy because they "
        "model different response structures.\n"
    )
    f.write(
        "The interpretation also depends on whether the NB event "
        "count represents failed ping observations or distinct "
        "disconnection episodes.\n"
    )


# ------------------------------------------------------------
# 8. VISUALIZE MARKOV TRANSITION PROBABILITIES
# ------------------------------------------------------------

fig, axes = plt.subplots(1, 2, figsize=(12, 5))

for ax, matrix, title in [
    (axes[0], transition_prob_2, "Two-State Markov Chain"),
    (axes[1], transition_prob_3, "Three-State Markov Chain")
]:
    image = ax.imshow(
        matrix.values,
        cmap="Blues",
        vmin=0,
        vmax=1
    )

    ax.set_xticks(range(len(matrix.columns)))
    ax.set_xticklabels(matrix.columns, rotation=25, ha="right")

    ax.set_yticks(range(len(matrix.index)))
    ax.set_yticklabels(matrix.index)

    ax.set_xlabel("Current state")
    ax.set_ylabel("Previous state")
    ax.set_title(title)

    for i in range(matrix.shape[0]):
        for j in range(matrix.shape[1]):
            ax.text(
                j, i,
                f"{matrix.iloc[i, j]:.3f}",
                ha="center",
                va="center",
                color="black"
            )

fig.colorbar(image, ax=axes, label="Transition probability")
fig.tight_layout()

fig.savefig(
    OUTPUT_DIR / "nb_markov_transition_matrices.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close(fig)


# ------------------------------------------------------------
# 9. FINAL OUTPUT
# ------------------------------------------------------------

print("\n" + "=" * 65)
print("STEP 8 COMPLETED")
print("=" * 65)

print("\nFiles saved in:", OUTPUT_DIR)

for path in sorted(OUTPUT_DIR.glob("*markov*")):
    print("-", path.name)

print("-", "nb_markov_comparison.csv")
print("-", "nb_markov_comparison_report.txt")
