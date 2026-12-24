"""Clean raw UIT Wi-Fi collection files and build analysis datasets.

L15 metadata correction (TV3):
- Confirmed physical location: Building C, Floor 1, Indoor.
- The two original raw L15 files currently record Building E, Floor 3.
- Raw files are intentionally preserved unchanged.
- For L15 only, cleaned metadata is taken from config/locations.csv.

This script does not modify timestamps, latency, packet loss, sequence,
SSID, or network status observations.
"""

from __future__ import annotations

import csv
import statistics
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

from data_validator import (
    RAW_DIR,
    load_collection_plan,
    load_unavailable_sessions,
    validate_single_file,
)


# ---------------------------------------------------------------------------
# PATHS AND SETTINGS
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
LOCATIONS_FILE = BASE_DIR / "config" / "locations.csv"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
MAX_MARKOV_GAP_SECONDS = 1.5
WINDOW_SECONDS = 300  # 5-minute observation window

# Only this location has a confirmed metadata correction in this revision.
# The actual values are read from config/locations.csv, not hard-coded here.
CORRECTED_LOCATION_IDS = {"L15"}

CORRECTION_REASON = (
    "TV3 confirmed the physical measurement location was Building C, Floor 1. "
    "The original raw metadata recorded E/3; raw files are preserved unchanged."
)


# ---------------------------------------------------------------------------
# CONFIGURATION LOADERS
# ---------------------------------------------------------------------------


def load_locations() -> dict[str, dict[str, str]]:
    """Load canonical location metadata from config/locations.csv."""
    if not LOCATIONS_FILE.exists():
        raise FileNotFoundError(f"Location configuration not found: {LOCATIONS_FILE}")

    locations: dict[str, dict[str, str]] = {}
    with LOCATIONS_FILE.open(mode="r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        required = {"location_id", "building", "floor", "environment"}
        available = set(reader.fieldnames or [])
        missing = required - available
        if missing:
            raise ValueError(
                f"config/locations.csv is missing required columns: {sorted(missing)}"
            )

        for row in reader:
            location_id = (row.get("location_id") or "").strip()
            if not location_id:
                continue
            locations[location_id] = {
                (key or "").strip(): (value or "").strip()
                for key, value in row.items()
            }

    if not locations:
        raise ValueError("No location records were loaded from config/locations.csv")

    # Guard against accidentally running the correction with an unconfirmed config.
    l15 = locations.get("L15")
    if l15 is None:
        raise ValueError("L15 is missing from config/locations.csv")

    expected_l15 = {
        "building": "C",
        "floor": "1",
        "environment": "Indoor",
    }
    actual_l15 = {key: l15.get(key, "") for key in expected_l15}
    if actual_l15 != expected_l15:
        raise ValueError(
            "L15 correction was confirmed as C/1/Indoor, but config/locations.csv "
            f"contains {actual_l15}. Correct the configuration before cleaning."
        )

    return locations


def resolve_location_metadata(
    raw_row: dict[str, str],
    location_id: str,
    locations: dict[str, dict[str, str]],
) -> tuple[dict[str, str], bool]:
    """Return cleaned location metadata and whether a correction was applied.

    L15 uses the confirmed canonical values in locations.csv. All other locations
    retain the metadata recorded in their raw files in this revision.
    """
    raw_metadata = {
        "building": (raw_row.get("building") or "").strip(),
        "floor": (raw_row.get("floor") or "").strip(),
        "environment": (raw_row.get("environment") or "").strip(),
    }

    if location_id in CORRECTED_LOCATION_IDS:
        canonical = locations[location_id]
        cleaned_metadata = {
            "building": canonical["building"],
            "floor": canonical["floor"],
            "environment": canonical["environment"],
        }
        return cleaned_metadata, cleaned_metadata != raw_metadata

    return raw_metadata, False


# ---------------------------------------------------------------------------
# NORMALIZATION AND DERIVED DATA
# ---------------------------------------------------------------------------


def normalize_status(
    latency_str: str,
    packet_loss_str: str,
) -> tuple[float | None, int, str]:
    """Normalize latency and packet loss into the four study states."""
    latency_str = (latency_str or "").strip()
    packet_loss_str = (packet_loss_str or "").strip()

    if packet_loss_str not in {"0", "1"}:
        raise ValueError(f"packet_loss must be 0 or 1; received {packet_loss_str!r}")

    loss = int(packet_loss_str)
    if loss == 1 or latency_str == "":
        return None, 1, "Disconnected"

    rtt = round(float(latency_str), 2)
    if rtt < 0:
        raise ValueError(f"latency_ms cannot be negative; received {rtt}")

    if rtt < 50.0:
        status = "Good"
    elif rtt <= 100.0:
        status = "Fair"
    else:
        status = "Weak"

    return rtt, 0, status


def extract_session_events_and_windows(
    session_rows: list[dict[str, Any]],
    both_slots_avail: int,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Extract disconnect episodes and 5-minute count windows for one target.

    Inter-event field `inter_event_sec` is the idle gap from the previous
    episode's end to the next episode's start. Step 18 separately calculates
    start-to-start interarrival from `start_seq`.
    """
    if not session_rows:
        return [], []

    meta = session_rows[0]
    events: list[dict[str, Any]] = []
    in_disconnect = False
    start_seq = 0
    start_ts = ""
    prev_event_end_seq: int | None = None

    def append_event(end_seq: int) -> None:
        nonlocal prev_event_end_seq
        duration_sec = end_seq - start_seq + 1
        window_idx = (start_seq - 1) // WINDOW_SECONDS + 1
        idle_gap = (
            start_seq - prev_event_end_seq
            if prev_event_end_seq is not None
            else ""
        )

        events.append(
            {
                "session_id": meta["session_id"],
                "date": meta["date"],
                "time_slot": meta["time_slot"],
                "assigned_member": meta["assigned_member"],
                "location_id": meta["location_id"],
                "building": meta["building"],
                "floor": meta["floor"],
                "environment": meta["environment"],
                "crowd_level": meta["crowd_level"],
                "ssid": meta["ssid"],
                "both_slots_available": both_slots_avail,
                "window_index": window_idx,
                "start_seq": start_seq,
                "end_seq": end_seq,
                "start_timestamp": start_ts,
                "duration_sec": duration_sec,
                "inter_event_sec": idle_gap,
            }
        )
        prev_event_end_seq = end_seq

    for row in session_rows:
        seq = int(row["sequence"])
        is_disconnected = row["status"] == "Disconnected"

        if is_disconnected and not in_disconnect:
            in_disconnect = True
            start_seq = seq
            start_ts = row["timestamp"]
        elif not is_disconnected and in_disconnect:
            append_event(seq - 1)
            in_disconnect = False

    # Close an episode that continues through the final observed tick.
    if in_disconnect:
        append_event(int(session_rows[-1]["sequence"]))

    max_seq = max(int(row["sequence"]) for row in session_rows)
    num_windows = max(1, (max_seq - 1) // WINDOW_SECONDS + 1)

    windows: list[dict[str, Any]] = []
    for window_idx in range(1, num_windows + 1):
        window_start = (window_idx - 1) * WINDOW_SECONDS + 1
        window_end = window_idx * WINDOW_SECONDS
        window_rows = [
            row
            for row in session_rows
            if window_start <= int(row["sequence"]) <= window_end
        ]
        if not window_rows:
            continue

        valid_rtts = [
            float(row["latency_ms"])
            for row in window_rows
            if row["latency_ms"] != ""
        ]
        disconnect_seconds = sum(
            1 for row in window_rows if row["status"] == "Disconnected"
        )
        window_events = [
            event for event in events if event["window_index"] == window_idx
        ]

        windows.append(
            {
                "session_id": meta["session_id"],
                "date": meta["date"],
                "time_slot": meta["time_slot"],
                "assigned_member": meta["assigned_member"],
                "location_id": meta["location_id"],
                "building": meta["building"],
                "floor": meta["floor"],
                "environment": meta["environment"],
                "crowd_level": meta["crowd_level"],
                "ssid": meta["ssid"],
                "both_slots_available": both_slots_avail,
                "window_index": window_idx,
                "window_start_seq": window_start,
                "window_end_seq": window_end,
                "valid_ticks": len(window_rows),
                "disconnect_events": len(window_events),
                "disconnect_seconds": disconnect_seconds,
                "mean_latency_ms": (
                    round(statistics.mean(valid_rtts), 2) if valid_rtts else ""
                ),
                "median_latency_ms": (
                    round(statistics.median(valid_rtts), 2) if valid_rtts else ""
                ),
            }
        )

    return events, windows


# ---------------------------------------------------------------------------
# CSV OUTPUT HELPERS
# ---------------------------------------------------------------------------


def write_csv(
    filename: str,
    rows: list[dict[str, Any]],
    fieldnames: list[str] | None = None,
) -> None:
    """Write CSV as UTF-8 with BOM for convenient Windows/Excel viewing."""
    if not rows and not fieldnames:
        print(f"[SKIP] {filename}: no rows and no fieldnames supplied")
        return

    output_path = PROCESSED_DIR / filename
    output_path.parent.mkdir(parents=True, exist_ok=True)
    columns = fieldnames or list(rows[0].keys())

    # Write to a temporary sibling first so a failed write does not leave a
    # partially-written destination file.
    temp_path = output_path.with_suffix(output_path.suffix + ".tmp")
    with temp_path.open(mode="w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        if rows:
            writer.writerows(rows)
    temp_path.replace(output_path)

    print(
        f"  -> Da xuat {output_path.relative_to(BASE_DIR)} "
        f"({len(rows)} dong)"
    )


# ---------------------------------------------------------------------------
# MAIN PIPELINE
# ---------------------------------------------------------------------------


def main() -> None:
    print("=" * 70)
    print("DATA CLEANING - UIT WIFI STABILITY RESEARCH")
    print("L15 metadata correction: Building C, Floor 1 (TV3 confirmed)")
    print("=" * 70)

    plans = load_collection_plan()
    locations = load_locations()
    unavailable_sessions = load_unavailable_sessions(plans)
    csv_files = sorted(RAW_DIR.rglob("*.csv"))

    if not csv_files:
        raise FileNotFoundError(f"No raw CSV files found under: {RAW_DIR}")

    valid_by_session: dict[str, Path] = {}
    skipped_count = 0
    warning_count = 0

    for path in csv_files:
        result = validate_single_file(path, plans)
        status = result.get("status", "INVALID")

        if status == "INVALID":
            print(
                f"[BO QUA - INVALID] {result.get('file_path', path)}: "
                f"{result.get('details', '')}"
            )
            skipped_count += 1
            continue

        if status == "WARNING":
            warning_count += 1
            print(
                f"[WARNING - STILL INCLUDED] {result.get('file_path', path)}: "
                f"{result.get('details', '')}"
            )

        session_id = result.get("session_id", "").strip()
        if not session_id or session_id not in plans:
            print(f"[BO QUA] Cannot map file to a collection-plan session: {path}")
            skipped_count += 1
            continue

        if session_id in valid_by_session:
            old_path = valid_by_session[session_id]
            # Retain deterministic behavior from the original pipeline.
            if path.name > old_path.name:
                valid_by_session[session_id] = path
        else:
            valid_by_session[session_id] = path

    # Find locations that have both Morning and Afternoon sessions.
    slots_by_location: dict[str, set[str]] = defaultdict(set)
    for session_id in valid_by_session:
        plan = plans[session_id]
        slots_by_location[plan["location_id"]].add(plan["time_slot"])

    paired_locations = {
        location_id
        for location_id, slots in slots_by_location.items()
        if "Morning" in slots and "Afternoon" in slots
    }

    all_clean_rows: list[dict[str, Any]] = []
    markov_internet_rows: list[dict[str, Any]] = []
    all_events: list[dict[str, Any]] = []
    all_windows: list[dict[str, Any]] = []
    correction_audit: list[dict[str, Any]] = []

    for session_id in sorted(valid_by_session):
        path = valid_by_session[session_id]
        with path.open(mode="r", encoding="utf-8-sig", newline="") as f:
            raw_rows = list(csv.DictReader(f))

        if not raw_rows:
            print(f"[BO QUA] Empty raw file: {path}")
            skipped_count += 1
            continue

        plan = plans[session_id]
        location_id = (raw_rows[0].get("location_id") or "").strip()
        time_slot = (raw_rows[0].get("time_slot") or "").strip()

        # Safety checks: do not silently remap a session to another location.
        planned_location = plan["location_id"].strip()
        planned_time_slot = plan["time_slot"].strip()
        if location_id != planned_location:
            raise ValueError(
                f"Location ID mismatch for {session_id}: raw={location_id}, "
                f"collection_plan={planned_location}. Cleaning stopped."
            )
        if time_slot != planned_time_slot:
            raise ValueError(
                f"Time-slot mismatch for {session_id}: raw={time_slot}, "
                f"collection_plan={planned_time_slot}. Cleaning stopped."
            )

        both_slots_available = 1 if location_id in paired_locations else 0

        deduplicated: dict[tuple[int, str], dict[str, Any]] = {}
        correction_rows_in_session = 0

        for raw_row in raw_rows:
            target = (raw_row.get("target") or "").strip()
            sequence = int((raw_row.get("sequence") or "").strip())

            if target not in {"Gateway", "Internet"}:
                raise ValueError(
                    f"Unexpected target {target!r} in session {session_id}"
                )

            raw_building = (raw_row.get("building") or "").strip()
            raw_floor = (raw_row.get("floor") or "").strip()
            raw_environment = (raw_row.get("environment") or "").strip()

            cleaned_location, correction_applied = resolve_location_metadata(
                raw_row=raw_row,
                location_id=location_id,
                locations=locations,
            )
            if correction_applied:
                correction_rows_in_session += 1

            latency, packet_loss, status = normalize_status(
                raw_row.get("latency_ms", ""),
                raw_row.get("packet_loss", ""),
            )

            clean_row = {
                "timestamp": (raw_row.get("timestamp") or "").strip(),
                "session_id": session_id,
                "date": (raw_row.get("date") or "").strip(),
                "time_slot": time_slot,
                "assigned_member": (raw_row.get("assigned_member") or "").strip(),
                "device_id": (raw_row.get("device_id") or "").strip(),
                "location_id": location_id,
                "building": cleaned_location["building"],
                "floor": cleaned_location["floor"],
                "environment": cleaned_location["environment"],
                "crowd_level": (raw_row.get("crowd_level") or "").strip(),
                "ssid": (raw_row.get("planned_ssid") or "").strip(),
                "both_slots_available": both_slots_available,
                "target": target,
                "target_ip": (raw_row.get("target_ip") or "").strip(),
                "sequence": sequence,
                "latency_ms": "" if latency is None else latency,
                "packet_loss": packet_loss,
                "status": status,
            }
            deduplicated[(sequence, target)] = clean_row

        sorted_session = [
            deduplicated[key]
            for key in sorted(deduplicated.keys(), key=lambda item: (item[0], item[1]))
        ]
        all_clean_rows.extend(sorted_session)

        if correction_rows_in_session:
            correction_audit.append(
                {
                    "session_id": session_id,
                    "raw_file": str(path.relative_to(BASE_DIR)),
                    "location_id": location_id,
                    "raw_building": raw_building,
                    "raw_floor": raw_floor,
                    "raw_environment": raw_environment,
                    "cleaned_building": cleaned_location["building"],
                    "cleaned_floor": cleaned_location["floor"],
                    "cleaned_environment": cleaned_location["environment"],
                    "corrected_rows": correction_rows_in_session,
                    "reason": CORRECTION_REASON,
                    "raw_file_modified": "No",
                }
            )
            print(
                f"[METADATA CORRECTION] {session_id}: "
                f"{raw_building}/{raw_floor} -> "
                f"{cleaned_location['building']}/{cleaned_location['floor']} "
                f"({correction_rows_in_session} raw rows)"
            )

        # Markov data uses Internet target only.
        internet_rows = [
            row for row in sorted_session if row["target"] == "Internet"
        ]

        for index, row in enumerate(internet_rows):
            previous_status = ""
            if index > 0:
                previous = internet_rows[index - 1]
                current_seq = int(row["sequence"])
                previous_seq = int(previous["sequence"])

                if current_seq == previous_seq + 1:
                    timestamp_gap = (
                        datetime.fromisoformat(row["timestamp"])
                        - datetime.fromisoformat(previous["timestamp"])
                    ).total_seconds()
                    if 0 < timestamp_gap <= MAX_MARKOV_GAP_SECONDS:
                        previous_status = previous["status"]

            markov_internet_rows.append(
                {
                    **row,
                    "prev_status": previous_status,
                    "is_state_change": (
                        1
                        if previous_status and previous_status != row["status"]
                        else 0
                    )
                    if previous_status
                    else "",
                }
            )

        events, windows = extract_session_events_and_windows(
            internet_rows,
            both_slots_available,
        )
        all_events.extend(events)
        all_windows.extend(windows)

    # Build planned-session availability summary from canonical configuration.
    availability_rows: list[dict[str, Any]] = []
    for session_id, plan in sorted(plans.items()):
        location_id = plan["location_id"]
        location_info = locations.get(location_id, {})

        if session_id in valid_by_session:
            final_status = "Collected"
        elif session_id in unavailable_sessions:
            final_status = "Unavailable"
        else:
            final_status = "Pending"

        availability_rows.append(
            {
                "session_id": session_id,
                "location_id": location_id,
                "location_name": location_info.get("location_name", ""),
                "building": location_info.get("building", ""),
                "floor": location_info.get("floor", ""),
                "environment": location_info.get("environment", ""),
                "time_slot": plan["time_slot"],
                "ssid": plan["ssid"],
                "assigned_member": plan["assigned_member"],
                "final_status": final_status,
            }
        )

    # -----------------------------------------------------------------------
    # Write all processed datasets.
    # -----------------------------------------------------------------------

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    write_csv("wifi_clean_all.csv", all_clean_rows)
    write_csv("wifi_markov_internet.csv", markov_internet_rows)
    write_csv("wifi_poisson_5min.csv", all_windows)
    write_csv("wifi_disconnect_events.csv", all_events)
    write_csv("wifi_availability_summary.csv", availability_rows)

    correction_audit_fields = [
        "session_id",
        "raw_file",
        "location_id",
        "raw_building",
        "raw_floor",
        "raw_environment",
        "cleaned_building",
        "cleaned_floor",
        "cleaned_environment",
        "corrected_rows",
        "reason",
        "raw_file_modified",
    ]
    write_csv(
        "wifi_metadata_corrections.csv",
        correction_audit,
        fieldnames=correction_audit_fields,
    )

    # -----------------------------------------------------------------------
    # Final audit and console summary.
    # -----------------------------------------------------------------------

    print("\n" + "=" * 70)
    print("DATA CLEANING COMPLETED")
    print("=" * 70)
    print(f"Valid sessions included : {len(valid_by_session)}")
    print(f"Files skipped           : {skipped_count}")
    print(f"Files with warnings     : {warning_count}")
    print(f"Clean rows               : {len(all_clean_rows)}")
    print(f"Markov Internet rows     : {len(markov_internet_rows)}")
    print(f"Disconnect episodes      : {len(all_events)}")
    print(f"Poisson windows          : {len(all_windows)}")
    print(f"Metadata audit records   : {len(correction_audit)}")

    l15_clean_metadata = {
        (
            row["building"],
            row["floor"],
            row["environment"],
        )
        for row in all_clean_rows
        if row["location_id"] == "L15"
    }
    print(f"L15 cleaned metadata     : {sorted(l15_clean_metadata)}")

    if l15_clean_metadata and l15_clean_metadata != {("C", "1", "Indoor")}:
        raise AssertionError(
            "L15 metadata audit failed: expected only ('C', '1', 'Indoor'), "
            f"found {sorted(l15_clean_metadata)}"
        )

    if correction_audit:
        print("\nMetadata correction audit:")
        for record in correction_audit:
            print(
                f"  {record['session_id']}: "
                f"{record['raw_building']}/{record['raw_floor']} -> "
                f"{record['cleaned_building']}/{record['cleaned_floor']}"
            )

    print("\nRaw files were not modified.")
    print(f"Processed output directory: {PROCESSED_DIR}")
    print("=" * 70)


if __name__ == "__main__":
    main()
