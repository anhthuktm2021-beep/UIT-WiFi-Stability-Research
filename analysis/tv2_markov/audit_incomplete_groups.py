"""Audit cleaned Wi-Fi measurements before further Markov analysis.

Run from the project root:
    python analysis/tv2_markov/audit_incomplete_groups.py

Expected input:
    data/processed/wifi_clean_all.csv

Outputs:
    results/tv2_kq/audit_session_target.csv
    results/tv2_kq/audit_internet_gateway_comparison.csv
    results/tv2_kq/audit_internet_state_counts.csv
    results/tv2_kq/audit_classification_mismatches.csv
"""
from __future__ import annotations

import csv
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[2]
INPUT_FILE = BASE_DIR / "data" / "processed" / "wifi_clean_all.csv"
OUTPUT_DIR = BASE_DIR / "results" / "tv2_kq"
STATES = ["Good", "Fair", "Weak", "Disconnected"]
EXPECTED_TARGETS = {"Gateway", "Internet"}


def expected_status(packet_loss: float, latency: float) -> str:
    """Reproduce the project's data_cleaning.normalize_status rule."""
    if packet_loss == 1 or pd.isna(latency):
        return "Disconnected"
    if latency < 50:
        return "Good"
    if latency <= 100:
        return "Fair"
    return "Weak"


def main() -> None:
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Cannot find {INPUT_FILE}. Put wifi_clean_all.csv in data/processed/."
        )

    df = pd.read_csv(INPUT_FILE)
    required = {
        "session_id", "location_id", "time_slot", "target", "sequence",
        "latency_ms", "packet_loss", "status"
    }
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    df = df[df["target"].isin(EXPECTED_TARGETS)].copy()
    df["sequence"] = pd.to_numeric(df["sequence"], errors="coerce")
    df["latency_ms"] = pd.to_numeric(df["latency_ms"], errors="coerce")
    df["packet_loss"] = pd.to_numeric(df["packet_loss"], errors="coerce")

    if df.empty:
        raise ValueError("No Gateway/Internet rows found in the input file.")

    df["expected_status"] = [
        expected_status(loss, latency)
        for loss, latency in zip(df["packet_loss"], df["latency_ms"])
    ]
    df["classification_match"] = df["status"].astype(str).str.strip() == df["expected_status"]

    # Audit each session separately for each probe target.
    session_rows = []
    for (sid, target), g in df.groupby(["session_id", "target"], sort=True):
        g = g.sort_values("sequence")
        loc = str(g["location_id"].iloc[0])
        slot = str(g["time_slot"].iloc[0])
        seq = g["sequence"].dropna().astype(int)
        seq_min = int(seq.min()) if len(seq) else None
        seq_max = int(seq.max()) if len(seq) else None
        unique_seq = int(seq.nunique())
        duplicate_rows = int(seq.duplicated().sum())
        missing_in_1_300 = len(set(range(1, 301)) - set(seq.tolist()))
        state_counts = g["status"].value_counts().to_dict()
        n = len(g)
        disc = int((g["status"] == "Disconnected").sum())
        loss = int((g["packet_loss"] == 1).sum())
        mismatch = int((~g["classification_match"]).sum())
        disc_share = disc / n if n else float("nan")

        flags = []
        if n != 300:
            flags.append("ROW_COUNT_NOT_300")
        if seq_min != 1 or seq_max != 300 or unique_seq != 300 or duplicate_rows:
            flags.append("SEQUENCE_NOT_COMPLETE_1_TO_300")
        if mismatch:
            flags.append("STATUS_DOES_NOT_MATCH_CLEANING_RULE")
        if disc_share >= 0.80:
            flags.append("HIGH_DISCONNECTED_SHARE_REVIEW")

        session_rows.append({
            "session_id": sid,
            "location_id": loc,
            "time_slot": slot,
            "target": target,
            "n_observations": n,
            "sequence_min": seq_min,
            "sequence_max": seq_max,
            "unique_sequences": unique_seq,
            "duplicate_sequence_rows": duplicate_rows,
            "missing_sequences_in_1_300": missing_in_1_300,
            "Good": int(state_counts.get("Good", 0)),
            "Fair": int(state_counts.get("Fair", 0)),
            "Weak": int(state_counts.get("Weak", 0)),
            "Disconnected": disc,
            "disconnected_share": disc_share,
            "packet_loss_count": loss,
            "latency_missing_count": int(g["latency_ms"].isna().sum()),
            "classification_mismatch_count": mismatch,
            "audit_flags": ";".join(flags) if flags else "OK",
        })

    session_audit = pd.DataFrame(session_rows)

    # Compare Gateway vs Internet within the same session.
    metric_cols = ["n_observations", "Disconnected", "disconnected_share", "packet_loss_count"]
    comp = session_audit.pivot(index=["session_id", "location_id", "time_slot"],
                               columns="target", values=metric_cols)
    comp.columns = [f"{metric}_{target}" for metric, target in comp.columns]
    comp = comp.reset_index()
    for col in ["disconnected_share_Gateway", "disconnected_share_Internet"]:
        if col not in comp:
            comp[col] = pd.NA
    comp["internet_minus_gateway_disc_share"] = (
        pd.to_numeric(comp["disconnected_share_Internet"], errors="coerce")
        - pd.to_numeric(comp["disconnected_share_Gateway"], errors="coerce")
    )
    comp["interpretation_flag"] = "NO_HIGH_INTERNET_LOSS_FLAG"
    comp.loc[
        comp["disconnected_share_Internet"] >= 0.80,
        "interpretation_flag"
    ] = "HIGH_INTERNET_PROBE_LOSS_REVIEW_RAW"
    comp.loc[
        (comp["disconnected_share_Internet"] >= 0.80)
        & (comp["disconnected_share_Gateway"] < 0.20),
        "interpretation_flag"
    ] = "INTERNET_PROBE_HIGH_LOSS_GATEWAY_MOSTLY_OK"
    comp.loc[
        (comp["disconnected_share_Internet"] >= 0.80)
        & (comp["disconnected_share_Gateway"] >= 0.80),
        "interpretation_flag"
    ] = "BOTH_PROBES_HIGH_LOSS_CHECK_RAW_AND_WIFI"
    comp.loc[
        (comp["disconnected_share_Internet"] >= 0.80)
        & (comp["disconnected_share_Gateway"] >= 0.20)
        & (comp["disconnected_share_Gateway"] < 0.80),
        "interpretation_flag"
    ] = "INTERNET_AND_GATEWAY_LOSS_REVIEW_RAW"

    # Internet state counts by location and time slot.
    internet = df[df["target"] == "Internet"]
    state_counts = (
        internet.groupby(["location_id", "time_slot", "status"])
        .size().unstack(fill_value=0)
        .reindex(columns=STATES, fill_value=0)
        .reset_index()
    )

    mismatches = df.loc[~df["classification_match"], [
        "session_id", "location_id", "time_slot", "target", "sequence",
        "latency_ms", "packet_loss", "status", "expected_status"
    ]].copy()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    outputs = {
        "audit_session_target.csv": session_audit,
        "audit_internet_gateway_comparison.csv": comp,
        "audit_internet_state_counts.csv": state_counts,
        "audit_classification_mismatches.csv": mismatches,
    }
    for name, table in outputs.items():
        table.to_csv(OUTPUT_DIR / name, index=False, encoding="utf-8-sig")

    print("\nDATA AUDIT COMPLETED")
    print(f"Input rows: {len(df)}")
    print(f"Sessions x targets audited: {len(session_audit)}")
    print(f"Classification mismatches: {len(mismatches)}")
    print("\nSessions requiring review (not automatically invalid):")
    review = comp[comp["interpretation_flag"] != "NO_HIGH_INTERNET_LOSS_FLAG"]
    cols = ["session_id", "disconnected_share_Gateway", "disconnected_share_Internet", "interpretation_flag"]
    if review.empty:
        print("None")
    else:
        print(review[cols].to_string(index=False))
    print("\nReports saved in:", OUTPUT_DIR)
    for name in outputs:
        print(" -", name)
    print("\nNOTE: Review flags are prompts to inspect original RAW captures, not proof of bad data.")


if __name__ == "__main__":
    main()
