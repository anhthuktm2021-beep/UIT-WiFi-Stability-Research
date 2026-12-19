import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

warnings.filterwarnings("ignore", category=UserWarning)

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
            "sessions": int(g["session_id"].nunique()),
            "ticks": n,
            "valid_ticks": int(len(rtt)),
            "disconnect_ticks": loss,
            "loss_rate_pct": round(loss / n * 100, 2),
            "mean_rtt_ms": round(rtt.mean(), 2) if len(rtt) else np.nan,
            "median_rtt_ms": round(rtt.median(), 2) if len(rtt) else np.nan,
            "sd_rtt_ms": round(rtt.std(ddof=1), 2) if len(rtt) > 1 else np.nan,
            "iqr_rtt_ms": round(rtt.quantile(0.75) - rtt.quantile(0.25), 2) if len(rtt) else np.nan,
            "min_rtt_ms": round(rtt.min(), 2) if len(rtt) else np.nan,
            "max_rtt_ms": round(rtt.max(), 2) if len(rtt) else np.nan,
            "good_pct": round((g["status"] == "Good").mean() * 100, 2),
            "fair_pct": round((g["status"] == "Fair").mean() * 100, 2),
            "weak_pct": round((g["status"] == "Weak").mean() * 100, 2),
            "disconnected_pct": round((g["status"] == "Disconnected").mean() * 100, 2),
        })
        rows.append(row)
    return pd.DataFrame(rows)


def run_nonparametric_tests(sess: pd.DataFrame) -> pd.DataFrame:
    """Chay kiem dinh phi tham so o cap phien (30 phien) de tranh tu tuong quan giua cac giay."""
    records = []

    for metric in ["loss_rate_pct", "median_rtt_ms"]:
        for col in ["environment", "building", "crowd_level", "device_id"]:
            groups = [g[metric].dropna().values for _, g in sess.groupby(col)]
            stat, p = stats.kruskal(*groups)
            records.append({
                "test": "Kruskal-Wallis",
                "comparison": f"Theo {col}",
                "metric": metric,
                "statistic": round(float(stat), 4),
                "p_value": round(float(p), 6),
                "significant_5pct": "Co" if p < 0.05 else "Khong",
            })

        # Sang vs Chieu (Mann-Whitney doc lap va Wilcoxon ghep cap theo 15 vi tri)
        mor = sess[sess["time_slot"] == "Morning"].sort_values("location_id")
        aft = sess[sess["time_slot"] == "Afternoon"].sort_values("location_id")
        u_stat, u_p = stats.mannwhitneyu(mor[metric], aft[metric], alternative="two-sided")
        records.append({
            "test": "Mann-Whitney U",
            "comparison": "Morning vs Afternoon",
            "metric": metric,
            "statistic": round(float(u_stat), 4),
            "p_value": round(float(u_p), 6),
            "significant_5pct": "Co" if u_p < 0.05 else "Khong",
        })
        w_stat, w_p = stats.wilcoxon(mor[metric].values, aft[metric].values)
        records.append({
            "test": "Wilcoxon signed-rank",
            "comparison": "Morning vs Afternoon (ghep cap 15 vi tri)",
            "metric": metric,
            "statistic": round(float(w_stat), 4),
            "p_value": round(float(w_p), 6),
            "significant_5pct": "Co" if w_p < 0.05 else "Khong",
        })

        # Indoor vs Outdoor
        ind = sess[sess["environment"] == "Indoor"][metric]
        out = sess[sess["environment"] == "Outdoor"][metric]
        u_stat2, u_p2 = stats.mannwhitneyu(ind, out, alternative="two-sided")
        records.append({
            "test": "Mann-Whitney U",
            "comparison": "Indoor vs Outdoor",
            "metric": metric,
            "statistic": round(float(u_stat2), 4),
            "p_value": round(float(u_p2), 6),
            "significant_5pct": "Co" if u_p2 < 0.05 else "Khong",
        })

    return pd.DataFrame(records)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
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

    tables = {
        "summary_gateway_vs_internet.csv": summarize_group(clean, ["target"]),
        "summary_by_location.csv": summarize_group(net, ["location_id", "location_name", "environment"]).sort_values("loss_rate_pct"),
        "summary_by_environment.csv": summarize_group(net, ["environment"]),
        "summary_by_time_slot.csv": summarize_group(net, ["time_slot"]),
        "summary_by_crowd.csv": summarize_group(net, ["crowd_level"]),
        "summary_by_device.csv": summarize_group(net, ["device_id", "assigned_member"]),
        "summary_by_session.csv": summarize_group(net, ["session_id", "location_id", "building", "environment", "time_slot", "crowd_level", "device_id"]),
    }

    tests_df = run_nonparametric_tests(tables["summary_by_session.csv"])
    tables["nonparametric_tests.csv"] = tests_df

    for filename, df in tables.items():
        df.to_csv(OUT_DIR / filename, index=False, encoding="utf-8-sig")

    print("=" * 60)
    print(f"DA XUAT {len(tables)} BANG THONG KE VAO: {OUT_DIR.relative_to(BASE_DIR)}")
    print("=" * 60)
    print("\n--- So sanh Gateway vs Internet ---")
    print(tables["summary_gateway_vs_internet.csv"][["target", "ticks", "loss_rate_pct", "mean_rtt_ms", "median_rtt_ms"]].to_string(index=False))
    print("\n--- Kiem dinh phi tham so (cap phien, muc y nghia 5%) ---")
    print(tests_df.to_string(index=False))


if __name__ == "__main__":
    main()