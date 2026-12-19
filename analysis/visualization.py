from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"
OUT_DIR = BASE_DIR / "results" / "tv1_descriptive"


def summarize_group(df: pd.DataFrame, group_cols: list[str]) -> pd.DataFrame:
    rows = []
    for keys, g in df.groupby(group_cols):
        if not isinstance(keys, tuple):
            keys = (keys,)
        rtt = g["latency_ms"].dropna()
        n = len(g)
        loss = int(g["packet_loss"].sum())
        row = dict(zip(group_cols, keys))
        row.update({
            "loss_rate_pct": loss / n * 100,
            "median_rtt_ms": rtt.median() if len(rtt) else np.nan,
            "good_pct": (g["status"] == "Good").mean() * 100,
            "fair_pct": (g["status"] == "Fair").mean() * 100,
            "weak_pct": (g["status"] == "Weak").mean() * 100,
            "disconnected_pct": (g["status"] == "Disconnected").mean() * 100,
        })
        rows.append(row)
    return pd.DataFrame(rows)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.size": 10, "axes.titlesize": 12, "axes.titleweight": "bold"})

    clean = pd.read_csv(PROCESSED_DIR / "wifi_clean_all.csv")
    avail = pd.read_csv(PROCESSED_DIR / "wifi_availability_summary.csv")
    loc_names = (
        avail[["location_id", "location_name"]]
        .drop_duplicates()
        .set_index("location_id")["location_name"]
        .to_dict()
    )

    net = clean[clean["target"] == "Internet"].copy()
    net["location_name"] = net["location_id"].map(loc_names)

    by_loc = summarize_group(net, ["location_id", "location_name", "environment"]).sort_values("loss_rate_pct", ascending=True)
    by_slot = summarize_group(net, ["time_slot"])
    by_env = summarize_group(net, ["environment"])
    env_colors = {"Indoor": "#3B82F6", "Outdoor": "#10B981", "Basement": "#EF4444"}

    # 1. Ty le mat ket noi theo 15 vi tri
    fig, ax = plt.subplots(figsize=(10, 6.5))
    colors = [env_colors.get(e, "#6B7280") for e in by_loc["environment"]]
    labels = [f"{r.location_id} - {r.location_name}" for r in by_loc.itertuples()]
    bars = ax.barh(labels, by_loc["loss_rate_pct"], color=colors, edgecolor="white")
    for b, v in zip(bars, by_loc["loss_rate_pct"]):
        ax.text(v + 1.2, b.get_y() + b.get_height() / 2, f"{v:.1f}%", va="center", fontsize=9)
    ax.set_xlim(0, 112)
    ax.set_xlabel("Tỷ lệ mất kết nối (% thời gian)")
    ax.set_title("Tỷ lệ mất kết nối Internet (1.1.1.1) theo 15 vị trí khảo sát")
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in env_colors.values()]
    ax.legend(handles, env_colors.keys(), title="Môi trường", loc="lower right")
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig01_loss_rate_by_location.png", dpi=150)
    plt.close(fig)

    # 2. Boxplot do tre RTT theo 15 vi tri
    loc_order = by_loc["location_id"].tolist()
    fig, ax = plt.subplots(figsize=(11, 6))
    data_rtt = [net[net["location_id"] == lid]["latency_ms"].dropna().values for lid in loc_order]
    bp = ax.boxplot(data_rtt, patch_artist=True, showfliers=False)
    ax.set_xticks(range(1, len(loc_order) + 1))
    ax.set_xticklabels(loc_order)
    for patch, lid in zip(bp["boxes"], loc_order):
        e = by_loc.loc[by_loc["location_id"] == lid, "environment"].values[0]
        patch.set_facecolor(env_colors.get(e, "#6B7280"))
        patch.set_alpha(0.65)
    ax.axhline(50, color="#16A34A", linestyle="--", linewidth=1, label="Ngưỡng Good/Fair (50 ms)")
    ax.axhline(100, color="#DC2626", linestyle="--", linewidth=1, label="Ngưỡng Fair/Weak (100 ms)")
    ax.set_xlabel("Mã vị trí")
    ax.set_ylabel("Độ trễ RTT (ms)")
    ax.set_title("Phân bố độ trễ RTT theo 15 vị trí (ẩn outlier cực đại)")
    ax.legend(loc="upper left")
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig02_latency_boxplot_by_location.png", dpi=150)
    plt.close(fig)

    # 3. Ty trong 4 trang thai mang theo 15 vi tri
    fig, ax = plt.subplots(figsize=(11, 6))
    st_df = by_loc.set_index("location_id")[["good_pct", "fair_pct", "weak_pct", "disconnected_pct"]]
    st_df.plot(kind="bar", stacked=True, ax=ax, color=["#22C55E", "#EAB308", "#F97316", "#EF4444"], width=0.75)
    ax.set_ylabel("Tỷ lệ thời gian (%)")
    ax.set_xlabel("Mã vị trí")
    ax.set_ylim(0, 105)
    ax.set_title("Tỷ trọng 4 trạng thái mạng theo 15 vị trí (UIT Public)")
    ax.legend(
        ["Good (<50ms)", "Fair (50–100ms)", "Weak (>100ms)", "Disconnected"],
        loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=4
    )
    plt.xticks(rotation=0)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig03_status_composition_by_location.png", dpi=150)
    plt.close(fig)

    # 4. So sanh khung gio (Sang/Chieu) va moi truong
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8))
    axes[0].bar(by_slot["time_slot"], by_slot["loss_rate_pct"], color=["#6366F1", "#F59E0B"], width=0.5)
    for i, v in enumerate(by_slot["loss_rate_pct"]):
        axes[0].text(i, v + 1, f"{v:.1f}%", ha="center", fontweight="bold")
    axes[0].set_ylim(0, 50)
    axes[0].set_ylabel("Tỷ lệ mất kết nối (%)")
    axes[0].set_title("So sánh theo khung giờ (Sáng vs Chiều)")
    axes[0].grid(axis="y", linestyle="--", alpha=0.4)

    env_plot = by_env.set_index("environment").reindex(["Outdoor", "Indoor", "Basement"]).reset_index()
    axes[1].bar(env_plot["environment"], env_plot["loss_rate_pct"], color=["#10B981", "#3B82F6", "#EF4444"], width=0.55)
    for i, v in enumerate(env_plot["loss_rate_pct"]):
        axes[1].text(i, v + 2, f"{v:.1f}%", ha="center", fontweight="bold")
    axes[1].set_ylim(0, 115)
    axes[1].set_ylabel("Tỷ lệ mất kết nối (%)")
    axes[1].set_title("So sánh theo môi trường")
    axes[1].grid(axis="y", linestyle="--", alpha=0.4)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig04_loss_by_timeslot_and_env.png", dpi=150)
    plt.close(fig)

    # 5. So sanh Gateway vs Internet
    tgt_plot = summarize_group(clean, ["target"]).set_index("target").reindex(["Gateway", "Internet"]).reset_index()
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.5))
    axes[0].bar(["Gateway\n(10.45.0.1)", "Internet\n(1.1.1.1)"], tgt_plot["loss_rate_pct"], color=["#64748B", "#0EA5E9"], width=0.5)
    for i, v in enumerate(tgt_plot["loss_rate_pct"]):
        axes[0].text(i, v + 1, f"{v:.1f}%", ha="center", fontweight="bold")
    axes[0].set_ylim(0, 48)
    axes[0].set_ylabel("Tỷ lệ Timeout (%)")
    axes[0].set_title("Tỷ lệ mất phản hồi: Gateway vs Internet")
    axes[0].grid(axis="y", linestyle="--", alpha=0.4)

    axes[1].bar(["Gateway\n(10.45.0.1)", "Internet\n(1.1.1.1)"], tgt_plot["median_rtt_ms"], color=["#64748B", "#0EA5E9"], width=0.5)
    for i, v in enumerate(tgt_plot["median_rtt_ms"]):
        axes[1].text(i, v + 1.5, f"{v:.1f} ms", ha="center", fontweight="bold")
    axes[1].set_ylim(0, 68)
    axes[1].set_ylabel("Độ trễ trung vị (ms)")
    axes[1].set_title("Độ trễ trung vị: Gateway vs Internet")
    axes[1].grid(axis="y", linestyle="--", alpha=0.4)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig05_gateway_vs_internet.png", dpi=150)
    plt.close(fig)

    print(f"DA XUAT 5 BIEU DO VAO: {OUT_DIR.relative_to(BASE_DIR)}")


if __name__ == "__main__":
    main()