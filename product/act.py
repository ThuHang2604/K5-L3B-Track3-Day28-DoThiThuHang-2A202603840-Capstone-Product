"""Lõi → tool: ghi phiếu qua MCP, chống trùng, chờ duyệt (Ngày 24)."""
from __future__ import annotations

from logix.tools import ToolTimeout

# Mạng có thể đứt TRƯỚC hoặc SAU khi máy chủ ghi; client chỉ thấy ToolTimeout. Vẫn phải thử lại
# (nếu đứt trước khi ghi mà bỏ thử lại thì thiếu phiếu), nhưng mọi lần thử dùng CÙNG một khoá
# chống trùng để máy chủ khử trùng khi lần trước thực ra đã ghi (B4).
MAX_ATTEMPTS = 3


def idempotency_key(case_id: str, decision: dict) -> str:
    """Khoá ổn định: chỉ phụ thuộc ca và nội dung quyết định, không phụ thuộc số lần thử."""
    return f"{case_id}:{decision['order_id']}:{decision['amount']}:{decision['outcome']}"


def execute(*, case_id: str, decision: dict, server) -> list[dict]:
    """Thực thi quyết định. Trả danh sách request đã gửi (để ghi trace)."""
    sent: list[dict] = []
    outcome = decision["outcome"]
    if outcome == "ASK_BACK":
        server.request_info(case_id, decision.get("ask_field", "order_id"))
        return sent
    if outcome == "DENY":
        server.close_case(case_id, decision.get("reason", ""))
        return sent
    if outcome not in ("PAID", "PENDING_APPROVAL"):
        raise ValueError(f"outcome lạ: {outcome}")
    key = idempotency_key(case_id, decision)
    for _ in range(MAX_ATTEMPTS):
        req = {"case_id": case_id, "order_id": decision["order_id"], "amount": decision["amount"],
               "status": outcome, "approver": None,          # chỉ người duyệt thật mới điền approver
               "idempotency_key": key}
        sent.append(dict(req))
        try:
            server.create_ticket(req)
            break
        except ToolTimeout:
            continue          # không biết đã ghi hay chưa: thử lại với CÙNG khoá
    return sent
