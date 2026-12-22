"""Create three visualizations for the UIT Wi-Fi Markov analysis.

Expected input files (relative to the project root):
    results/tv2_kq/markov_transition_probabilities.csv
    results/tv2_kq/markov_summary.csv

Run from the project root:
    python analysis/tv2_markov/plot_markov_results.py

Dependencies:
    python -m pip install pandas matplotlib numpy
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

STATES = ["Good", "Fair", "Weak", "Disconnected"]


def read_csv_checked(path: Path, required_columns: set[str]) -> pd.DataFrame:
    """Read a CSV and report missing files or required columns clearly."""
    if not path.is_file():
        raise FileNotFoundError(
            f"Khong tim thay file: {path}\n"
            "Hay chay markov_analysis.py truoc de tao cac file ket qua."
        )

    df = pd.read_csv(path, encoding="utf-8-sig")
    missing = required_columns - set(df.columns)
    if missing:
        raise ValueError(
            f"File {path.name} thieu cot bat buoc: {', '.join(sorted(missing))}"
        )
    return df


def save_transition_heatmap(prob_df: pd.DataFrame, output_dir: Path) -> Path:
    """Plot the overall 4x4 transition matrix; missing rows display as N/A."""
    overall = prob_df[
        (prob_df["group_type"].astype(str) == "overall")
        & (prob_df["group_id"].astype(str) == "ALL")
    ].copy()

    if overall.empty:
        raise ValueError(
            "Khong tim thay ma tran tong the (group_type='overall', group_id='ALL')."
        )

    overall = overall.drop_duplicates(subset=["from_state"], keep="last")
    matrix = overall.set_index("from_state").reindex(STATES)[STATES]
    matrix = matrix.apply(pd.to_numeric, errors="coerce")

    fig, ax = plt.subplots(figsize=(8.2, 6.6))
    cmap = plt.cm.YlGnBu.copy()
    cmap.set_bad("lightgray")
    masked = np.ma.masked_invalid(matrix.to_numpy(dtype=float))
    image = ax.imshow(masked, cmap=cmap, vmin=0.0, vmax=1.0, aspect="equal")

    ax.set_xticks(range(len(STATES)), labels=STATES)
    ax.set_yticks(range(len(STATES)), labels=STATES)
    ax.set_xlabel("Trang thai tiep theo")
    ax.set_ylabel("Trang thai hien tai")
    ax.set_title("Ma tran xac suat chuyen trang thai Markov - Toan bo du lieu")

    for i in range(len(STATES)):
        for j in range(len(STATES)):
            value = matrix.iloc[i, j]
            label = "N/A" if pd.isna(value) else f"{value:.3f}\n({value * 100:.1f}%)"
            ax.text(j, i, label, ha="center", va="center", fontsize=9)

    colorbar = fig.colorbar(image, ax=ax)
    colorbar.set_label("Xac suat chuyen trang thai")
    ax.set_xticks(np.arange(-0.5, len(STATES), 1), minor=True)
    ax.set_yticks(np.arange(-0.5, len(STATES), 1), minor=True)
    ax.grid(which="minor", color="white", linewidth=1.5)
    ax.tick_params(which="minor", bottom=False, left=False)
    fig.tight_layout()

    output_path = output_dir / "markov_heatmap_overall.png"
    fig.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return output_path


def save_location_bar(
    summary_df: pd.DataFrame,
    column: str,
    title: str,
    y_label: str,
    file_name: str,
    output_dir: Path,
) -> Path:
    """Plot a location-level metric, keeping unavailable values as N/A."""
    locations = summary_df[
        summary_df["group_type"].astype(str) == "location"
    ].copy()

    if locations.empty:
        raise ValueError("Khong tim thay cac dong group_type='location' trong summary.")

    locations["group_id"] = locations["group_id"].astype(str)
    locations = locations.drop_duplicates(subset=["group_id"], keep="last")
    locations["_value"] = pd.to_numeric(locations[column], errors="coerce")
    locations = locations.sort_values("group_id", key=lambda s: s.str.extract(r"(\d+)")[0].astype(float))

    x = np.arange(len(locations))
    values = locations["_value"].to_numpy(dtype=float)
    valid = np.isfinite(values)

    fig, ax = plt.subplots(figsize=(11.5, 6.2))
    bars = ax.bar(x[valid], values[valid] * 100, width=0.68)

    ax.set_xticks(x, labels=locations["group_id"].tolist())
    ax.set_xlabel("Dia diem")
    ax.set_ylabel(y_label)
    ax.set_title(title)
    ax.set_ylim(0, 105)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.set_axisbelow(True)

    for bar, value in zip(bars, values[valid]):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1.5,
            f"{value * 100:.1f}%",
            ha="center",
            va="bottom",
            fontsize=8,
        )

    for idx in np.where(~valid)[0]:
        ax.text(idx, 3, "N/A", ha="center", va="bottom", fontsize=8, rotation=90)

    fig.tight_layout()
    output_path = output_dir / file_name
    fig.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return output_path


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Ve 3 bieu do ket qua phan tich Xich Markov Wi-Fi UIT."
    )
    parser.add_argument(
        "--project-root",
        default=None,
        help="Thu muc goc project. Mac dinh tu dong xac dinh tu vi tri file code.",
    )
    parser.add_argument(
        "--results-dir",
        default="results/tv2_kq",
        help="Thu muc chua CSV ket qua (mac dinh: results/tv2_kq).",
    )
    args = parser.parse_args()

    script_project_root = Path(__file__).resolve().parents[2]
    project_root = Path(args.project_root).resolve() if args.project_root else script_project_root
    results_dir = Path(args.results_dir)
    if not results_dir.is_absolute():
        results_dir = project_root / results_dir

    prob_path = results_dir / "markov_transition_probabilities.csv"
    summary_path = results_dir / "markov_summary.csv"
    figures_dir = results_dir / "figures"
    figures_dir.mkdir(parents=True, exist_ok=True)

    prob_df = read_csv_checked(
        prob_path,
        {"group_type", "group_id", "from_state", *STATES},
    )
    summary_df = read_csv_checked(
        summary_path,
        {"group_type", "group_id", "P_Good_to_Good", "stationary_P_Good"},
    )

    outputs = []
    outputs.append(save_transition_heatmap(prob_df, figures_dir))
    outputs.append(
        save_location_bar(
            summary_df,
            column="P_Good_to_Good",
            title="Xac suat duy tri trang thai Good theo dia diem",
            y_label="P(Good -> Good) (%)",
            file_name="markov_p_good_good_by_location.png",
            output_dir=figures_dir,
        )
    )
    outputs.append(
        save_location_bar(
            summary_df,
            column="stationary_P_Good",
            title="Phan phoi dung cua trang thai Good theo dia diem",
            y_label="Xac suat Good dai han (%)",
            file_name="markov_stationary_good_by_location.png",
            output_dir=figures_dir,
        )
    )

    print("\nDA TAO THANH CONG 3 BIEU DO MARKOV")
    print(f"Thu muc ket qua: {figures_dir}")
    for output in outputs:
        print(f"- {output}")
    print("\nLuu y: NaN duoc hien thi la N/A, khong bi thay bang 0.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (FileNotFoundError, ValueError, KeyError) as exc:
        print(f"\nLOI: {exc}")
        raise SystemExit(1)
