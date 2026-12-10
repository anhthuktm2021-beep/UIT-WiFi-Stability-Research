import csv
from collections import defaultdict
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
PLAN_FILE = BASE_DIR / "config" / "collection_plan.csv"
RAW_DIR = BASE_DIR / "data" / "raw"
METADATA_DIR = BASE_DIR / "data" / "metadata"
REPORT_FILE = METADATA_DIR / "validation_report.csv"

EXPECTED_COLUMNS = [
    "timestamp", "session_id", "date", "time_slot", "assigned_member",
    "device_id", "location_id", "building", "floor", "environment",
    "crowd_level", "planned_ssid", "detected_ssid", "target",
    "target_ip", "sequence", "latency_ms", "packet_loss", "status"
]

EXPECTED_TICKS = 300         # 5 phút = 300 giây
MIN_ACCEPTABLE_TICKS = 290   # Cho phép hụt tối đa 10 giây
MEMBER_NAMES = {
    "TV1": "Thu (TV1)",
    "TV2": "Vy (TV2)",
    "TV3": "Chau (TV3)",
}


def load_collection_plan() -> dict[str, dict]:
    plans = {}
    with open(PLAN_FILE, mode="r", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            sid = row["session_id"].strip()
            plans[sid] = {k.strip(): v.strip() for k, v in row.items()}
    return plans


def load_unavailable_sessions(plans: dict[str, dict]) -> set[str]:
    """Lấy tập các session_id được đánh dấu Unavailable từ collection_plan.csv hoặc các file log."""
    unavailable = {sid for sid, p in plans.items() if p.get("status", "").lower() == "unavailable"}
    for log_path in METADATA_DIR.rglob("*session_log*.csv"):
        try:
            with open(log_path, mode="r", encoding="utf-8-sig") as f:
                for row in csv.DictReader(f):
                    sid = row.get("session_id", "").strip()
                    note = row.get("note", "").strip()
                    ticks = row.get("total_ticks", "").strip()
                    if sid in plans and (note.startswith("[UNAVAILABLE]") or ticks == "0"):
                        unavailable.add(sid)
        except Exception:
            pass
    return unavailable


def validate_single_file(csv_path: Path, plans: dict[str, dict]) -> dict:
    issues = []
    warnings = []
    session_id = "UNKNOWN"
    assigned_member = "UNKNOWN"
    detected_ssid = ""
    ext_ticks = 0
    gw_ticks = 0
    max_gap_sec = 0.0

    try:
        with open(csv_path, mode="r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            if not reader.fieldnames or any(col not in reader.fieldnames for col in EXPECTED_COLUMNS):
                missing = [c for c in EXPECTED_COLUMNS if not reader.fieldnames or c not in reader.fieldnames]
                return {
                    "file_path": str(csv_path.relative_to(BASE_DIR)),
                    "session_id": session_id,
                    "assigned_member": assigned_member,
                    "status": "INVALID",
                    "ext_ticks": 0,
                    "gw_ticks": 0,
                    "max_gap_sec": 0.0,
                    "details": f"Thieu cot bat buoc: {missing}",
                }
            rows = list(reader)
    except Exception as e:
        return {
            "file_path": str(csv_path.relative_to(BASE_DIR)),
            "session_id": session_id,
            "assigned_member": assigned_member,
            "status": "INVALID",
            "ext_ticks": 0,
            "gw_ticks": 0,
            "max_gap_sec": 0.0,
            "details": f"Loi doc file CSV: {e}",
        }

    if not rows:
        return {
            "file_path": str(csv_path.relative_to(BASE_DIR)),
            "session_id": session_id,
            "assigned_member": assigned_member,
            "status": "INVALID",
            "ext_ticks": 0,
            "gw_ticks": 0,
            "max_gap_sec": 0.0,
            "details": "File CSV rong (0 dong du lieu)",
        }

    session_id = rows[0]["session_id"].strip()
    assigned_member = rows[0]["assigned_member"].strip()
    detected_ssid = rows[0]["detected_ssid"].strip()

    if session_id not in plans:
        issues.append(f"Ma phien '{session_id}' khong co trong collection_plan.csv")
    else:
        planned_ssid = plans[session_id]["ssid"]
        if detected_ssid != planned_ssid:
            issues.append(f"Sai mang Wi-Fi (ke hoach: '{planned_ssid}', thuc te: '{detected_ssid}')")

    seen_keys = set()
    ext_timestamps = []

    for idx, r in enumerate(rows, start=2):
        target = r["target"].strip()
        seq_str = r["sequence"].strip()
        lat_str = r["latency_ms"].strip()
        loss_str = r["packet_loss"].strip()

        if not seq_str.isdigit():
            issues.append(f"Dong {idx}: sequence khong hop le ('{seq_str}')")
            continue

        seq = int(seq_str)
        key = (target, seq)
        if key in seen_keys:
            issues.append(f"Trung du lieu tai target={target}, sequence={seq}")
        seen_keys.add(key)

        if loss_str not in ("0", "1"):
            issues.append(f"Dong {idx}: packet_loss phai la 0 hoac 1 ('{loss_str}')")

        if lat_str != "":
            try:
                lat = float(lat_str)
                if lat < 0:
                    issues.append(f"Dong {idx}: latency_ms am ({lat})")
            except ValueError:
                issues.append(f"Dong {idx}: latency_ms khong phai so ('{lat_str}')")

        if target == "Internet":
            ext_ticks += 1
            try:
                dt = datetime.strptime(r["timestamp"].strip(), "%Y-%m-%d %H:%M:%S.%f")
                ext_timestamps.append((seq, dt))
            except ValueError:
                warnings.append(f"Dong {idx}: sai dinh dang timestamp '{r['timestamp']}'")
        elif target == "Gateway":
            gw_ticks += 1

    if ext_ticks < MIN_ACCEPTABLE_TICKS:
        issues.append(f"Thieu mau nghiem trong: chi co {ext_ticks}/{EXPECTED_TICKS} giay")
    elif ext_ticks < EXPECTED_TICKS:
        warnings.append(f"Hut nhe: {ext_ticks}/{EXPECTED_TICKS} giay")

    ext_timestamps.sort(key=lambda x: x[0])
    for i in range(1, len(ext_timestamps)):
        seq_prev, dt_prev = ext_timestamps[i - 1]
        seq_curr, dt_curr = ext_timestamps[i]
        if seq_curr == seq_prev + 1:
            gap = (dt_curr - dt_prev).total_seconds()
            if gap > max_gap_sec:
                max_gap_sec = gap

    if max_gap_sec > 2.5:
        warnings.append(f"Gian doan nhip do lon nhat: {max_gap_sec:.2f}s (co the may bi sleep/lag)")

    if issues:
        status = "INVALID"
    elif warnings:
        status = "WARNING"
    else:
        status = "VALID"

    all_notes = "; ".join(issues + warnings) if (issues or warnings) else "Dat chuan 100%"
    return {
        "file_path": str(csv_path.relative_to(BASE_DIR)),
        "session_id": session_id,
        "assigned_member": assigned_member,
        "status": status,
        "ext_ticks": ext_ticks,
        "gw_ticks": gw_ticks,
        "max_gap_sec": round(max_gap_sec, 3),
        "details": all_notes,
    }


def main():
    plans = load_collection_plan()
    unavailable_sids = load_unavailable_sessions(plans)
    csv_files = sorted(RAW_DIR.rglob("*.csv"))

    results = [validate_single_file(p, plans) for p in csv_files]

    by_session = defaultdict(list)
    for res in results:
        if res["session_id"] != "UNKNOWN":
            by_session[res["session_id"]].append(res)

    for sid, items in by_session.items():
        if len(items) > 1:
            for it in items:
                if it["status"] == "VALID":
                    it["status"] = "WARNING"
                it["details"] = f"[TRUNG PHIEN: co {len(items)} file cho {sid}] " + it["details"]

    METADATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(REPORT_FILE, mode="w", newline="", encoding="utf-8") as f:
        fieldnames = [
            "file_path", "session_id", "assigned_member", "status",
            "ext_ticks", "gw_ticks", "max_gap_sec", "details"
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    valid_sessions_by_member = defaultdict(set)
    for res in results:
        sid = res["session_id"]
        if res["status"] in ("VALID", "WARNING") and sid in plans and sid not in unavailable_sids:
            member = plans[sid]["assigned_member"]
            valid_sessions_by_member[member].add(sid)

    print("\n" + "=" * 70)
    print("BAO CAO KIEM TRA DU LIEU THU THAP (UIT WIFI RESEARCH)")
    print("=" * 70)
    print(f"Tong file CSV quet duoc : {len(results)} | Phien Unavailable: {len(unavailable_sids)}")
    print(f"  - VALID   : {sum(1 for r in results if r['status'] == 'VALID')}")
    print(f"  - WARNING : {sum(1 for r in results if r['status'] == 'WARNING')}")
    print(f"  - INVALID : {sum(1 for r in results if r['status'] == 'INVALID')}")
    print("-" * 70)

    for m_code in ["TV1", "TV2", "TV3"]:
        m_sids = [sid for sid, p in plans.items() if p["assigned_member"] == m_code]
        unavail_m = sum(1 for sid in m_sids if sid in unavailable_sids)
        target_avail = len(m_sids) - unavail_m
        done_count = len(valid_sessions_by_member[m_code])
        pct = (done_count / target_avail * 100) if target_avail else 100.0
        print(
            f"Tien do {MEMBER_NAMES[m_code]:<12}: {done_count:02d}/{target_avail:02d} phien kha dung "
            f"({pct:5.1f}%) | Unavailable: {unavail_m:02d}"
        )

    print("-" * 70)
    for ssid_name in sorted({p["ssid"] for p in plans.values()}):
        s_total = sum(1 for p in plans.values() if p["ssid"] == ssid_name)
        s_unavail = sum(1 for sid, p in plans.items() if p["ssid"] == ssid_name and sid in unavailable_sids)
        avail_rate = ((s_total - s_unavail) / s_total * 100) if s_total else 0.0
        print(f"Do phu song {ssid_name:<10}: {s_total - s_unavail:02d}/{s_total:02d} phien kha dung ({avail_rate:5.1f}%)")

    problem_files = [r for r in results if r["status"] != "VALID"]
    if problem_files:
        print("\n" + "-" * 70)
        print("DANH SACH FILE CAN XU LY (WARNING / INVALID):")
        for r in problem_files:
            print(f"[{r['status']}] {r['file_path']} -> {r['details']}")

    print(f"\nDa xuat bao cao chi tiet tai: {REPORT_FILE.relative_to(BASE_DIR)}")
    print("=" * 70)


if __name__ == "__main__":
    main()