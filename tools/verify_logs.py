"""Kiểm chứng kết quả demo từ file log trong thư mục logs/.

Cách dùng (từ thư mục gốc repo):
    python tools/verify_logs.py 1     # kịch bản (i): Work Queue
    python tools/verify_logs.py 2     # kịch bản (ii): Pub/Sub
    python tools/verify_logs.py       # cả hai
"""
import glob
import os
import re
import sys
from collections import defaultdict

LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs")


def read_acks(pattern, key):
    """Trả về {event_id: [tên worker/service đã ACK]} từ các file log khớp pattern."""
    acks = defaultdict(list)
    rx = re.compile(key + r"=(\S+) \| event=(\S+) \| student=(\S+) \| action=ACK\b")
    for path in sorted(glob.glob(os.path.join(LOG_DIR, pattern))):
        with open(path, encoding="utf-8") as f:
            for line in f:
                m = rx.search(line)
                if m:
                    acks[m.group(2)].append(m.group(1))
    return acks


def check_scenario1():
    acks = read_acks("Worker-*.log", "worker")
    print("== Kịch bản (i): mỗi event_id phải được ACK đúng 1 lần ==")
    ok = bool(acks)
    for event_id, who in sorted(acks.items()):
        good = len(who) == 1
        ok = ok and good
        print(f"  {'OK  ' if good else 'LỖI '} {event_id}  ACK bởi {who}")
    print(f"  KẾT QUẢ: {'ĐẠT' if ok else 'KHÔNG ĐẠT'} ({len(acks)} event)\n")
    return ok


def check_scenario2():
    services = ["Finance", "Notification", "Analytics"]
    per_service = {s: read_acks(f"sub-{s}.log", "service") for s in services}
    print("== Kịch bản (ii): mọi subscriber nhận đủ cùng tập event_id, mỗi event ACK 1 lần ==")
    all_ids = set()
    for acks in per_service.values():
        all_ids |= set(acks)
    ok = bool(all_ids)
    for s in services:
        acks = per_service[s]
        missing = all_ids - set(acks)
        dup = [e for e, who in acks.items() if len(who) != 1]
        ok = ok and not missing and not dup
        print(f"  {s}: {len(acks)} event, thiếu {len(missing)}, ACK trùng {len(dup)}")
    audit = read_acks("sub-Audit.log", "service")
    if audit:
        late = set(audit) <= all_ids and len(audit) < len(all_ids)
        ok = ok and late
        print(f"  Audit (bật sau): {len(audit)} event, chỉ nhận event phát sau khi bind queue -> {'OK' if late else 'LỖI'}")
    print(f"  KẾT QUẢ: {'ĐẠT' if ok else 'KHÔNG ĐẠT'} ({len(all_ids)} event)\n")
    return ok


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    results = []
    if which in ("1", "all"):
        results.append(check_scenario1())
    if which in ("2", "all"):
        results.append(check_scenario2())
    sys.exit(0 if results and all(results) else 1)
