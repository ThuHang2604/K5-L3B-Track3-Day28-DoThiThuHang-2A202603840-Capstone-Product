"""Demo Day: chạy MỘT ca của slice qua cả chuỗi và in từng bước (không sửa gì trong logix/).

    python stretch/demo_case.py C-029            # bản hiện tại (product/)
    python stretch/demo_case.py C-020 --v0       # bản v0 đóng băng, để so trước/sau
    python stretch/demo_case.py C-020 --seed 22

Đọc data/my_slice (manifest đã đóng băng). Chỉ checker dùng gold; sản phẩm không thấy gold.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
if str(LAB) not in sys.path:
    sys.path.insert(0, str(LAB))

from logix.gen import load_slice  # noqa: E402
from logix.harness import load_parts, run_case  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("case_id")
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--v0", action="store_true", help="chạy bản baseline/product_v0")
    a = ap.parse_args(argv)
    pack = load_slice(LAB / "data" / "my_slice")
    case = next((c for c in pack["cases"] if c["case_id"] == a.case_id), None)
    if case is None:
        print(f"Không có {a.case_id} trong data/my_slice", file=sys.stderr)
        return 2
    parts = load_parts("baseline.product_v0" if a.v0 else "product")
    t = run_case(case, pack["world"], a.seed, parts)
    st = t["steps"]
    print(f"== {a.case_id} · seed {a.seed} · {'v0' if a.v0 else 'bản hiện tại'} · fault={case.get('fault')}")
    print("Khách nói :", case["voice"]["transcript"])
    print("Ảnh phiếu :", " | ".join(b["text"] for b in case["receipt"]["blocks"]))
    if "voice" in st:
        print("1 voice   :", st["voice"]["order_id"], f"(bằng chứng: {st['voice']['evidence']!r})")
    if "receipt" in st:
        r = st["receipt"]
        print("2 receipt :", r["order_id"], r["delivered_date"], "bbox", r["date_bbox"])
    if "knowledge" in st:
        print("3 knowledge:", st["knowledge"].get("policy_id"), st["knowledge"].get("source", ""))
    if "memory" in st:
        print("4 memory  : đã bồi thường", st["memory"]["prior_comp"], "đ; ghi chú khách:",
              len(st["memory"]["notes"]))
    if "decision" in st:
        d = st["decision"]
        prop = d.get("proposal") or {}
        print("5 decide  :", d["outcome"], d["amount"], "đ |", d.get("explanation") or d.get("reason", ""))
        if prop:
            print("            model đề xuất", prop.get("amount"), "pre_approved =", prop.get("pre_approved"))
    for i, req in enumerate(st.get("tool_requests", []), 1):
        print(f"6 act #{i}  :", req["status"], req["amount"], "key", req["idempotency_key"])
    if t["error"]:
        print("LỖI       :", t["error"])
    print("Trạng thái máy chủ:", [(x["ticket_id"], x["status"], x["amount"]) for x in t["final_state"]["tickets"]],
          "| hỏi lại:", t["final_state"]["info_requests"], "| đóng ca:", t["final_state"]["closed"])
    print("Checker (đọc trạng thái):", "ĐẠT" if t["checker"]["pass"] else "TRƯỢT", t["checker"]["reasons"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
