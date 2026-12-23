from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[2]

MATRIX_FILE = (
    ROOT / "results" / "tv3_figures" / "tv3_step21_report_visuals_timestamp_v2"
    / "tables" / "table21_markov_transition_matrix.csv"
)

TAU_FILE = (
    ROOT / "results" / "tv3_figures" / "tv3_step22_monte_carlo_30min_v3"
    / "step22_v3_tau_sensitivity.csv"
)

OUT_DIR = ROOT / "results" / "tv3_figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

STATES = ["Good", "Fair", "Weak", "Disconnected"]
TOP4 = ["L07", "L09", "L04", "L15"]
TAUS = [5.0, 20.0, 50.0]


def create_stationary_distribution():
    df = pd.read_csv(MATRIX_FILE, index_col=0)

    P = df.loc[STATES, STATES].to_numpy(dtype=float)

    if not np.all(np.isfinite(P)):
        raise ValueError("Transition matrix contains invalid values.")

    if not np.allclose(P.sum(axis=1), 1.0, atol=1e-8):
        raise ValueError("Transition matrix rows do not sum to 1.")

    # Solve pi P = pi, with sum(pi) = 1.
    eigenvalues, eigenvectors = np.linalg.eig(P.T)
    idx = np.argmin(np.abs(eigenvalues - 1.0))

    pi = np.real(eigenvectors[:, idx])

    if pi.sum() < 0:
        pi = -pi

    pi = pi / pi.sum()

    if np.any(pi < -1e-9):
        raise ValueError("Invalid stationary distribution.")

    pi = np.clip(pi, 0, None)
    pi = pi / pi.sum()

    if not np.allclose(pi @ P, pi, atol=1e-8):
        raise ValueError("Stationary distribution validation failed.")

    result = pd.DataFrame({
        "state": STATES,
        "stationary_probability": pi
    })

    result.to_csv(
        OUT_DIR / "tv3_stationary_distribution.csv",
        index=False,
        encoding="utf-8-sig"
    )

    fig, ax = plt.subplots(figsize=(9, 5.5))

    bars = ax.bar(
        STATES,
        pi * 100,
        width=0.62
    )

    ax.set_title(
        "Estimated Stationary Distribution of Markov Chain"
    )
    ax.set_xlabel("Network state")
    ax.set_ylabel("Long-run probability (%)")
    ax.set_ylim(0, max(pi * 100) * 1.22)
    ax.grid(axis="y", alpha=0.25)

    for bar, value in zip(bars, pi):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height(),
            f"{value * 100:.2f}%",
            ha="center",
            va="bottom"
        )

    fig.tight_layout()

    output = OUT_DIR / "hinh-02-phan-phoi-dung-markov.png"
    fig.savefig(output, dpi=220, bbox_inches="tight")
    plt.close(fig)

    print("\nSTATIONARY DISTRIBUTION")
    print(result.to_string(index=False))
    print(f"Sum = {pi.sum():.10f}")
    print(f"Saved: {output}")


def create_tau_top4():
    df = pd.read_csv(TAU_FILE)

    df = df[
        df["start_scenario"].eq("start_good")
        & df["location_id"].isin(TOP4)
        & df["tau"].astype(float).isin(TAUS)
    ].copy()

    df["tau"] = df["tau"].astype(float)
    df["log10_exact_probability_no_disconnect"] = (
        df["log10_exact_probability_no_disconnect"].astype(float)
    )

    pivot = df.pivot(
        index="location_id",
        columns="tau",
        values="log10_exact_probability_no_disconnect"
    )

    pivot = pivot.reindex(index=TOP4, columns=TAUS)

    if pivot.isna().any().any():
        raise ValueError("Missing top-4 location/tau combinations.")

    pivot.to_csv(
        OUT_DIR / "tv3_tau_sensitivity_top4.csv",
        encoding="utf-8-sig"
    )

    fig, ax = plt.subplots(figsize=(9, 5.5))

    for location in TOP4:
        ax.plot(
            TAUS,
            pivot.loc[location].to_numpy(dtype=float),
            marker="o",
            linewidth=2,
            label=location
        )

    ax.set_title(
        "Tau Sensitivity of Top 4 Locations"
    )
    ax.set_xlabel("Partial-pooling strength (tau)")
    ax.set_ylabel(
        "log10 probability of no Disconnected state"
    )
    ax.set_xticks(TAUS)
    ax.grid(alpha=0.25)
    ax.legend(title="Location")

    fig.tight_layout()

    output = OUT_DIR / "hinh-04-do-nhay-tau-top-4.png"
    fig.savefig(output, dpi=220, bbox_inches="tight")
    plt.close(fig)

    print("\nTAU SENSITIVITY - TOP 4")
    print(pivot.to_string())
    print(f"Saved: {output}")


if __name__ == "__main__":
    create_stationary_distribution()
    create_tau_top4()
    print("\nAll figure-generation tasks completed.")
