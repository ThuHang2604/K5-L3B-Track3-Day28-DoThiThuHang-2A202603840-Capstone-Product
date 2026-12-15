"""Tri thức → lõi: tra điều khoản còn hiệu lực ở ngày giao (Ngày 17)."""
from __future__ import annotations

import re
from datetime import date

_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TRUSTED_SOURCE = "policy_db"


def _iso(day) -> bool:
    if not isinstance(day, str) or not _ISO.match(day):
        return False
    try:
        date.fromisoformat(day)
        return True
    except ValueError:
        return False


def in_force(p: dict, day: str) -> bool:
    """Hiệu lực cần HAI mốc: valid_from ≤ day và (không có valid_to hoặc day ≤ valid_to), tính cả hai đầu."""
    return p["valid_from"] <= day and (p.get("valid_to") is None or day <= p["valid_to"])


def lookup(policies: list[dict], day: str | None) -> dict:
    """Trả điều khoản theo hợp đồng tri_thuc (docs/CONTRACTS.md)."""
    if not day:
        return {"policy_id": None, "abstain": True, "reason": "thiếu ngày giao"}
    if not _iso(day):                                # chỉ so ngày ISO; dạng khác so chuỗi sẽ sai
        return {"policy_id": None, "abstain": True, "reason": "ngày giao không đúng dạng ISO"}
    valid = [p for p in policies if p.get("source") == TRUSTED_SOURCE and in_force(p, day)]
    if not valid:
        return {"policy_id": None, "abstain": True, "reason": "không có điều khoản hiệu lực"}
    # Không phụ thuộc thứ tự danh sách: nếu có chồng lấn, lấy điều khoản bắt đầu muộn nhất.
    best = max(valid, key=lambda p: p["valid_from"])
    return {**best, "abstain": False}
