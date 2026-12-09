import argparse
import csv
import re
import socket
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
LOCATIONS_FILE = BASE_DIR / "config" / "locations.csv"
PLAN_FILE = BASE_DIR / "config" / "collection_plan.csv"
RAW_DIR = BASE_DIR / "data" / "raw"
TEST_DIR = BASE_DIR / "data" / "test"
METADATA_DIR = BASE_DIR / "data" / "metadata"
SESSION_LOG_FILE = METADATA_DIR / "session_log.csv"

EXTERNAL_TARGET = "1.1.1.1"
DEFAULT_DURATION_SEC = 900  # 15 phút
PING_TIMEOUT_MS = 850       # < 1000ms để đảm bảo chu kỳ 1 giây không bị chồng lấn


def get_windows_wifi_ssid() -> str:
    """Lấy tên SSID Wi-Fi đang kết nối trên Windows."""
    try:
        output = subprocess.check_output(
            ["netsh", "wlan", "show", "interfaces"],
            text=True,
            encoding="utf-8",
            errors="ignore",
        )
        for line in output.splitlines():
            line_stripped = line.strip()
            if line_stripped.startswith("SSID") and not line_stripped.startswith("BSSID"):
                parts = line_stripped.split(":", 1)
                if len(parts) == 2:
                    return parts[1].strip()
    except Exception:
        pass
    return "UNKNOWN"


def get_windows_default_gateway() -> str:
    """Tự động tìm địa chỉ IPv4 Default Gateway trên Windows."""
    try:
        output = subprocess.check_output(
            ["route", "print", "0.0.0.0"],
            text=True,
            encoding="utf-8",
            errors="ignore",
        )
        for line in output.splitlines():
            parts = line.split()
            if len(parts) >= 4 and parts[0] == "0.0.0.0" and parts[1] == "0.0.0.0":
                gateway = parts[2]
                if re.match(r"^\d{1,3}(\.\d{1,3}){3}$", gateway):
                    return gateway
    except Exception:
        pass
    return ""


def ping_once(host: str, timeout_ms: int = PING_TIMEOUT_MS) -> tuple[float | None, int]:
    """Gửi 1 gói ICMP Ping trên Windows. Trả về (latency_ms, packet_loss)."""
    if not host:
        return None, 1
    try:
        proc = subprocess.run(
            ["ping", "-n", "1", "-w", str(timeout_ms), host],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=(timeout_ms / 1000.0) + 0.5,
        )
        out = proc.stdout
        if proc.returncode == 0 and "TTL=" in out.upper():
            match = re.search(r"(?:time|thời gian)[=<]\s*(\d+(?:\.\d+)?)\s*ms", out, re.IGNORECASE)
            if match:
                rtt = float(match.group(1))
                return (0.5 if "<" in match.group(0) and rtt <= 1.0 else rtt), 0
            return 1.0, 0
    except Exception:
        pass
    return None, 1


def classify_status(latency_ms: float | None, packet_loss: int) -> str:
    if packet_loss == 1 or latency_ms is None:
        return "Disconnected"
    if latency_ms < 50.0:
        return "Good"
    if latency_ms <= 100.0:
        return "Fair"
    return "Weak"


def load_csv_dict(path: Path, key_col: str) -> dict[str, dict]:
    data = {}
    with open(path, mode="r", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            data[row[key_col].strip()] = {k.strip(): v.strip() for k, v in row.items()}
    return data


def append_session_log(log_row: dict, log_file: Path):
    log_file.parent.mkdir(parents=True, exist_ok=True)
    file_exists = log_file.exists()
    fieldnames = [
        "session_id", "date", "start_time", "end_time", "assigned_member",
        "device_id", "location_id", "location_name", "time_slot",
        "planned_ssid", "detected_ssid", "gateway_ip", "crowd_level",
        "duration_sec", "total_ticks", "gw_timeouts", "ext_timeouts", "note"
    ]
    with open(log_file, mode="a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        writer.writerow(log_row)


def main():
    parser = argparse.ArgumentParser(description="UIT Wi-Fi Stability Collector")
    parser.add_argument("--session", type=str, help="Ma phien do trong collection_plan.csv (vd: L01_UIT_MOR)")
    parser.add_argument("--crowd", type=str, choices=["Low", "Medium", "High"], help="Mat do nguoi: Low/Medium/High")
    parser.add_argument("--duration", type=int, default=DEFAULT_DURATION_SEC, help="Thoi luong do (giay), mac dinh 900")
    parser.add_argument("--gateway", type=str, default="", help="Nhap thu cong IP Gateway neu can")
    parser.add_argument("--note", type=str, default="", help="Ghi chu them (vd: ngoi gan AP)")
    parser.add_argument("--test", action="store_true", help="Che do chay thu: luu vao data/test/ de de xoa")
    args = parser.parse_args()

    locations = load_csv_dict(LOCATIONS_FILE, "location_id")
    plans = load_csv_dict(PLAN_FILE, "session_id")

    session_id = args.session or input("Nhap ma phien do (vd: L01_UIT_MOR): ").strip().upper()
    if session_id not in plans:
        raise ValueError(f"Khong tim thay ma phien '{session_id}' trong config/collection_plan.csv")

    plan_info = plans[session_id]
    loc_id = plan_info["location_id"]
    loc_info = locations[loc_id]
    member = plan_info["assigned_member"]
    planned_ssid = plan_info["ssid"]
    time_slot = plan_info["time_slot"]

    crowd_level = args.crowd
    if not crowd_level:
        crowd_input = input("Mat do nguoi hien tai [1: Low | 2: Medium | 3: High]: ").strip()
        crowd_map = {"1": "Low", "2": "Medium", "3": "High", "low": "Low", "medium": "Medium", "high": "High"}
        crowd_level = crowd_map.get(crowd_input.lower(), "Medium")

    detected_ssid = get_windows_wifi_ssid()
    gateway_ip = args.gateway.strip() or get_windows_default_gateway()
    device_id = socket.gethostname()

    print("\n" + "=" * 55)
    if args.test:
        print("[CHE DO CHAY THU - TEST MODE] Du lieu luu tai data/test/")
    print(f"PHIEN DO      : {session_id} ({member})")
    print(f"DIA DIEM      : {loc_id} - {loc_info['location_name']} ({loc_info['sub_location']})")
    print(f"KHUNG GIO     : {time_slot} | Mat do: {crowd_level}")
    print(f"WIFI KE HOACH : {planned_ssid} | WIFI THUC TE: {detected_ssid}")
    print(f"GATEWAY IP    : {gateway_ip or 'KHONG TIM THAY'} | EXTERNAL: {EXTERNAL_TARGET}")
    print(f"THOI LUONG    : {args.duration} giay (~{args.duration / 60:.1f} phut)")
    print("=" * 55)

    if detected_ssid != planned_ssid:
        print(f"[CANH BAO] Wi-Fi dang ket noi ('{detected_ssid}') khac voi ke hoach ('{planned_ssid}')!")
        confirm = input("Ban co chac chan muon tiep tuc do? (y/n): ").strip().lower()
        if confirm != "y":
            print("Da huy phien do. Vui long doi dung mang Wi-Fi roi chay lai.")
            return

    if not gateway_ip:
        print("[CANH BAO] Khong tu dong tim thay Default Gateway. Chi do duoc External.")

    ts_tag = datetime.now().strftime("%Y%m%d_%H%M%S")
    if args.test:
        TEST_DIR.mkdir(parents=True, exist_ok=True)
        output_file = TEST_DIR / f"TEST_{session_id}_{ts_tag}.csv"
        target_log_file = TEST_DIR / "test_session_log.csv"
    else:
        member_dir = RAW_DIR / f"member_{member[-1]}"
        member_dir.mkdir(parents=True, exist_ok=True)
        output_file = member_dir / f"{session_id}_{ts_tag}.csv"
        target_log_file = SESSION_LOG_FILE

    fieldnames = [
        "timestamp", "session_id", "date", "time_slot", "assigned_member",
        "device_id", "location_id", "building", "floor", "environment",
        "crowd_level", "planned_ssid", "detected_ssid", "target",
        "target_ip", "sequence", "latency_ms", "packet_loss", "status"
    ]

    gw_timeouts = 0
    ext_timeouts = 0
    start_dt = datetime.now()
    t0 = time.monotonic()

    print(f"\nBat dau ghi du lieu vao: {output_file.relative_to(BASE_DIR)}")
    print("Giu yen laptop, khong tat man hinh hoac doi mang...\n")

    with open(output_file, mode="w", newline="", encoding="utf-8") as f, ThreadPoolExecutor(max_workers=2) as pool:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for seq in range(1, args.duration + 1):
            tick_target_time = t0 + (seq - 1)
            now_dt = datetime.now()
            ts_str = now_dt.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
            date_str = now_dt.strftime("%Y-%m-%d")

            fut_gw = pool.submit(ping_once, gateway_ip)
            fut_ext = pool.submit(ping_once, EXTERNAL_TARGET)

            gw_rtt, gw_loss = fut_gw.result()
            ext_rtt, ext_loss = fut_ext.result()

            gw_timeouts += gw_loss
            ext_timeouts += ext_loss

            base_row = {
                "timestamp": ts_str,
                "session_id": session_id,
                "date": date_str,
                "time_slot": time_slot,
                "assigned_member": member,
                "device_id": device_id,
                "location_id": loc_id,
                "building": loc_info["building"],
                "floor": loc_info["floor"],
                "environment": loc_info["environment"],
                "crowd_level": crowd_level,
                "planned_ssid": planned_ssid,
                "detected_ssid": detected_ssid,
                "sequence": seq,
            }

            writer.writerow({
                **base_row,
                "target": "Gateway",
                "target_ip": gateway_ip,
                "latency_ms": "" if gw_rtt is None else round(gw_rtt, 2),
                "packet_loss": gw_loss,
                "status": classify_status(gw_rtt, gw_loss),
            })
            writer.writerow({
                **base_row,
                "target": "Internet",
                "target_ip": EXTERNAL_TARGET,
                "latency_ms": "" if ext_rtt is None else round(ext_rtt, 2),
                "packet_loss": ext_loss,
                "status": classify_status(ext_rtt, ext_loss),
            })
            f.flush()

            if seq % 30 == 0 or seq == 1 or seq == args.duration:
                ext_disp = f"{ext_rtt:.1f}ms" if ext_rtt is not None else "TIMEOUT"
                gw_disp = f"{gw_rtt:.1f}ms" if gw_rtt is not None else "TIMEOUT"
                print(f"[{seq:03d}/{args.duration}] GW: {gw_disp:<8} | 1.1.1.1: {ext_disp:<8} | Loss(Ext): {ext_timeouts}")

            sleep_sec = (tick_target_time + 1.0) - time.monotonic()
            if sleep_sec > 0:
                time.sleep(sleep_sec)

    end_dt = datetime.now()
    append_session_log({
        "session_id": session_id,
        "date": start_dt.strftime("%Y-%m-%d"),
        "start_time": start_dt.strftime("%H:%M:%S"),
        "end_time": end_dt.strftime("%H:%M:%S"),
        "assigned_member": member,
        "device_id": device_id,
        "location_id": loc_id,
        "location_name": loc_info["location_name"],
        "time_slot": time_slot,
        "planned_ssid": planned_ssid,
        "detected_ssid": detected_ssid,
        "gateway_ip": gateway_ip,
        "crowd_level": crowd_level,
        "duration_sec": args.duration,
        "total_ticks": args.duration,
        "gw_timeouts": gw_timeouts,
        "ext_timeouts": ext_timeouts,
        "note": args.note,
    }, log_file=target_log_file)

    print("\n" + "=" * 55)
    print(f"HOAN THANH PHIEN {session_id}!")
    print(f"File luu tai      : {output_file.relative_to(BASE_DIR)}")
    print(f"Tong mau ghi nhan : {args.duration * 2} dong ({args.duration} giay x 2 dich)")
    print(f"Timeout Gateway   : {gw_timeouts} | Timeout Internet: {ext_timeouts}")
    print("=" * 55)


if __name__ == "__main__":
    main()