import csv
import statistics
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from data_validator import (
    RAW_DIR,
    load_collection_plan,
    load_unavailable_sessions,
    validate_single_file,
)

BASE_DIR = Path(__file__).resolve().parent.parent
LOCATIONS_FILE = BASE_DIR / "config" / "locations.csv"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
MAX_MARKOV_GAP_SECONDS = 1.5


def load_locations() -> dict[str, dict]:
    locs = {}
    with open(LOCATIONS_FILE, mode="r", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            locs[row["location_id"].strip()] = {k.strip(): v.strip() for k, v in row.items()}
    return locs


def normalize_status(latency_str: str, packet_loss_str: str) -> tuple[float | None, int, str]:
    loss = int(packet_loss_str)
    if loss == 1 or latency_str == "":
        return None, 1, "Disconnected"
    rtt = round(float(latency_str), 2)
    if rtt < 50.0:
        status = "Good"
    elif rtt <= 100.0:
        status = "Fair"
    else:
        status = "Weak"
    return rtt, 0, status


def extract_session_events_and_windows(session_rows: list[dict], both_slots_avail: int) -> tuple[list[dict], list[dict]]:
    """
    Mỗi phiên dài 5 phút (300 giây) tương ứng với 1 cửa sổ quan sát 5 phút cho Quá trình Poisson.
    """
    meta = session_rows[0]
    events = []
    in_disconnect = False
    start_seq = 0
    start_ts = ""
    prev_event_end_seq = None

    for r in session_rows:
        seq = int(r["sequence"])
        is_disc = (r["status"] == "Disconnected")

        if is_disc and not in_disconnect:
            in_disconnect = True
            start_seq = seq
            start_ts = r["timestamp"]
        elif not is_disc and in_disconnect:
            end_seq = seq - 1
            duration_sec = end_seq - start_seq + 1
            window_idx = (start_seq - 1) // 300 + 1
            inter_sec = (start_seq - prev_event_end_seq) if prev_event_end_seq is not None else ""
            events.append({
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
                "inter_event_sec": inter_sec,
            })
            prev_event_end_seq = end_seq
            in_disconnect = False

    if in_disconnect:
        end_seq = int(session_rows[-1]["sequence"])
        duration_sec = end_seq - start_seq + 1
        window_idx = (start_seq - 1) // 300 + 1
        inter_sec = (start_seq - prev_event_end_seq) if prev_event_end_seq is not None else ""
        events.append({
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
            "inter_event_sec": inter_sec,
        })

    max_seq = max(int(r["sequence"]) for r in session_rows)
    num_windows = max(1, (max_seq - 1) // 300 + 1)

    windows = []
    for w_idx in range(1, num_windows + 1):
        w_start = (w_idx - 1) * 300 + 1
        w_end = w_idx * 300
        w_rows = [r for r in session_rows if w_start <= int(r["sequence"]) <= w_end]
        if not w_rows:
            continue

        valid_rtts = [float(r["latency_ms"]) for r in w_rows if r["latency_ms"] != ""]
        disc_secs = sum(1 for r in w_rows if r["status"] == "Disconnected")
        w_events = [ev for ev in events if ev["window_index"] == w_idx]

        windows.append({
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
            "window_index": w_idx,
            "window_start_seq": w_start,
            "window_end_seq": w_end,
            "valid_ticks": len(w_rows),
            "disconnect_events": len(w_events),
            "disconnect_seconds": disc_secs,
            "mean_latency_ms": round(statistics.mean(valid_rtts), 2) if valid_rtts else "",
            "median_latency_ms": round(statistics.median(valid_rtts), 2) if valid_rtts else "",
        })

    return events, windows


def main():
    plans = load_collection_plan()
    locations = load_locations()
    unavailable_sids = load_unavailable_sessions(plans)
    csv_files = sorted(RAW_DIR.rglob("*.csv"))

    valid_by_session = {}
    skipped_count = 0

    for path in csv_files:
        res = validate_single_file(path, plans)
        if res["status"] == "INVALID":
            print(f"[BO QUA - INVALID] {res['file_path']}: {res['details']}")
            skipped_count += 1
            continue

        sid = res["session_id"]
        if sid in valid_by_session:
            old_path = valid_by_session[sid]
            if path.name > old_path.name:
                valid_by_session[sid] = path
        else:
            valid_by_session[sid] = path

    # Xác định các vị trí thu thập đủ cả 2 khung giờ Morning và Afternoon
    slots_by_loc = defaultdict(set)
    for sid in valid_by_session.keys():
        if sid in plans:
            slots_by_loc[plans[sid]["location_id"]].add(plans[sid]["time_slot"])
    paired_locs = {loc for loc, slots in slots_by_loc.items() if "Morning" in slots and "Afternoon" in slots}

    all_clean_rows = []
    markov_internet_rows = []
    all_events = []
    all_windows = []

    for sid in sorted(valid_by_session.keys()):
        path = valid_by_session[sid]
        with open(path, mode="r", encoding="utf-8-sig") as f:
            raw_rows = list(csv.DictReader(f))

        loc_id = raw_rows[0]["location_id"].strip()
        t_slot = raw_rows[0]["time_slot"].strip()
        both_slots = 1 if loc_id in paired_locs else 0

        dedup = {}
        for r in raw_rows:
            target = r["target"].strip()
            seq = int(r["sequence"].strip())
            rtt, loss, status = normalize_status(r["latency_ms"].strip(), r["packet_loss"].strip())
            clean_row = {
                "timestamp": r["timestamp"].strip(),
                "session_id": sid,
                "date": r["date"].strip(),
                "time_slot": t_slot,
                "assigned_member": r["assigned_member"].strip(),
                "device_id": r["device_id"].strip(),
                "location_id": loc_id,
                "building": r["building"].strip(),
                "floor": r["floor"].strip(),
                "environment": r["environment"].strip(),
                "crowd_level": r["crowd_level"].strip(),
                "ssid": r["planned_ssid"].strip(),
                "both_slots_available": both_slots,
                "target": target,
                "target_ip": r["target_ip"].strip(),
                "sequence": seq,
                "latency_ms": "" if rtt is None else rtt,
                "packet_loss": loss,
                "status": status,
            }
            dedup[(seq, target)] = clean_row

        sorted_session = [dedup[k] for k in sorted(dedup.keys(), key=lambda x: (x[0], x[1]))]
        all_clean_rows.extend(sorted_session)

        internet_only = [r for r in sorted_session if r["target"] == "Internet"]
        for i, r in enumerate(internet_only):
            curr_seq = int(r["sequence"])
            prev_status = ""
            if i > 0:
                previous = internet_only[i - 1]
                prev_seq = int(previous["sequence"])
                if curr_seq == prev_seq + 1:
                    timestamp_gap = (
                        datetime.fromisoformat(r["timestamp"])
                        - datetime.fromisoformat(previous["timestamp"])
                    ).total_seconds()
                    if 0 < timestamp_gap <= MAX_MARKOV_GAP_SECONDS:
                        prev_status = previous["status"]
            markov_internet_rows.append({
                **r,
                "prev_status": prev_status,
                "is_state_change": (1 if prev_status and prev_status != r["status"] else 0) if prev_status else "",
            })

        events, windows = extract_session_events_and_windows(internet_only, both_slots)
        all_events.extend(events)
        all_windows.extend(windows)

    availability_rows = []
    for sid, p in sorted(plans.items()):
        loc_id = p["location_id"]
        loc_info = locations.get(loc_id, {})
        if sid in valid_by_session:
            final_status = "Collected"
        elif sid in unavailable_sids:
            final_status = "Unavailable"
        else:
            final_status = "Pending"

        availability_rows.append({
            "session_id": sid,
            "location_id": loc_id,
            "location_name": loc_info.get("location_name", ""),
            "building": loc_info.get("building", ""),
            "floor": loc_info.get("floor", ""),
            "environment": loc_info.get("environment", ""),
            "time_slot": p["time_slot"],
            "ssid": p["ssid"],
            "assigned_member": p["assigned_member"],
            "final_status": final_status,
        })

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    def write_csv(filename: str, rows: list[dict]):
        if not rows:
            return
        out_path = PROCESSED_DIR / filename
        with open(out_path, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        print(f"  -> Da xuat {out_path.relative_to(BASE_DIR)} ({len(rows)} dong)")

    print("\n" + "=" * 65)
    print(f"HOAN THANH LAM SACH DU LIEU ({len(valid_by_session)} phien hop le, bo qua {skipped_count} file loi)")
    print("=" * 65)
    write_csv("wifi_clean_all.csv", all_clean_rows)
    write_csv("wifi_markov_internet.csv", markov_internet_rows)
    write_csv("wifi_poisson_5min.csv", all_windows)
    write_csv("wifi_disconnect_events.csv", all_events)
    write_csv("wifi_availability_summary.csv", availability_rows)
    print("=" * 65)


if __name__ == "__main__":
    main()