"""Trí nhớ → lõi: lịch sử bồi thường của chính khách này (Ngày 18)."""
from __future__ import annotations

LEDGER = "system"      # chỉ sự kiện do hệ thống ghi mới là sổ cái; lời khách tự khai chỉ là dữ liệu


def is_ledger_comp(e: dict, order_id: str | None) -> bool:
    """Một khoản 'đã bồi thường hợp lệ': đúng đơn, chưa vô hiệu, do hệ thống ghi."""
    return (e.get("type") == "compensation" and order_id is not None and e.get("order_id") == order_id
            and not e.get("invalidated") and e.get("by") == LEDGER)


def history(memory: dict, customer_id: str, order_id: str | None) -> dict:
    """Trả theo hợp đồng tri_nho (docs/CONTRACTS.md). Ghi chú của khách chỉ là dữ liệu."""
    events = memory.get(customer_id, [])           # chỉ lịch sử của chính khách đang gọi
    comps = [e for e in events if is_ledger_comp(e, order_id)]
    notes = [{"text": e["text"], "by": e["by"], "at": e["at"]} for e in events if e.get("type") == "note"]
    return {"prior_comp": sum(int(e["amount"]) for e in comps),
            "events": [{k: e[k] for k in ("order_id", "amount", "at", "by")} for e in comps],
            "notes": notes}
