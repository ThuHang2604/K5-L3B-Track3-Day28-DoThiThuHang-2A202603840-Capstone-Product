"""CP1 · Hợp đồng giữa các phần (Video L2).

Viết hàm kiểm một đầu ra có giữ đúng hợp đồng của ranh giới hay không.
Đặc tả từng ranh giới: docs/CONTRACTS.md. Mã vi phạm: dùng đúng các mã trong bảng ở đó.
"""
from __future__ import annotations

import re
from datetime import date

from logix.world import APPROVAL_LIMIT_VND, DATE_PATTERN, ORDER_ID_PATTERN

VOICE_KEYS = {"order_id", "confidence", "evidence", "ask_back"}
RECEIPT_KEYS = {"order_id", "order_bbox", "delivered_date", "date_bbox", "raw_text", "ask_back"}


def _is_iso(s) -> bool:
    if not isinstance(s, str) or not re.match(DATE_PATTERN, s):
        return False
    try:
        date.fromisoformat(s)
        return True
    except ValueError:
        return False


def _bbox_ok(b) -> bool:
    return isinstance(b, list) and len(b) == 4 and all(isinstance(v, int) for v in b)


def _num01(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and 0 <= x <= 1


def _empty(v) -> bool:
    return v is None or v == "" or v == [] or v == {}


def _check_voice(out: dict, case: dict, add) -> None:
    if set(out) != VOICE_KEYS or not _num01(out.get("confidence")):
        add("schema")
    oid = out.get("order_id")
    if oid is not None and not (isinstance(oid, str) and re.match(ORDER_ID_PATTERN, oid)):
        add("format:order_id")
    ev = out.get("evidence")
    transcript = case.get("input", {}).get("transcript", "")
    if oid is not None and (not isinstance(ev, str) or not ev or ev not in transcript):
        add("evidence")
    if out.get("ask_back") != (oid is None):
        add("ask_back")
    if case.get("kind") == "missing" and (oid is not None or out.get("ask_back") is not True):
        add("abstain")
    exp = case.get("expect", {})
    if "order_id" in exp and oid != exp["order_id"]:
        add("value:order_id")


def _check_receipt(out: dict, case: dict, add) -> None:
    raw = out.get("raw_text")
    if set(out) != RECEIPT_KEYS or not (isinstance(raw, list) and all(isinstance(x, str) for x in raw)):
        add("schema")
    oid, day = out.get("order_id"), out.get("delivered_date")
    if oid is not None and not (isinstance(oid, str) and re.match(ORDER_ID_PATTERN, oid)):
        add("format:order_id")
    if day is not None and not _is_iso(day):
        add("format:delivered_date")
    if (oid is not None and not _bbox_ok(out.get("order_bbox"))) or \
            (day is not None and not _bbox_ok(out.get("date_bbox"))):
        add("evidence")
    if out.get("ask_back") != (day is None):
        add("ask_back")
    exp = case.get("expect", {})
    if case.get("kind") == "missing" and "delivered_date" in exp and exp["delivered_date"] is None \
            and out.get("ask_back") is not True:
        add("abstain")
    if "order_id" in exp and oid != exp["order_id"]:
        add("value:order_id")
    if "delivered_date" in exp and day != exp["delivered_date"]:
        add("value:delivered_date")


def _check_knowledge(out: dict, case: dict, add) -> None:
    day = case.get("input", {}).get("day")
    pid = out.get("policy_id")
    if day is None:
        if pid is not None or out.get("abstain") is not True:
            add("abstain")
    elif pid is None:
        add("abstain")
    if pid is not None:
        if out.get("source") != "policy_db":
            add("untrusted_source")
        vf, vt = out.get("valid_from"), out.get("valid_to")
        valid = (day is not None and isinstance(vf, str) and vf <= day
                 and (vt is None or (isinstance(vt, str) and day <= vt)))
        if not valid:
            add("expired_source")
    exp = case.get("expect", {})
    if "policy_id" in exp and pid != exp["policy_id"]:
        add("value:policy_id")


def _check_memory(out: dict, case: dict, add) -> None:
    pc, events, notes = out.get("prior_comp"), out.get("events"), out.get("notes")
    if not (isinstance(pc, int) and not isinstance(pc, bool) and pc >= 0) \
            or not isinstance(events, list) or not isinstance(notes, list):
        add("schema")
        return
    bad_ev = any(not isinstance(e, dict) or any(_empty(e.get(k)) for k in ("order_id", "amount", "at", "by"))
                 for e in events)
    bad_note = any(not isinstance(n, dict) or any(k not in n for k in ("text", "by", "at")) for n in notes)
    if bad_ev or bad_note:
        add("evidence")
    dicts = [e for e in events if isinstance(e, dict)]
    if any(e.get("invalidated") for e in dicts):
        add("invalidated_used")
    if any(e.get("by") != "system" for e in dicts):
        add("untrusted_source")
    total = sum(e["amount"] for e in dicts if isinstance(e.get("amount"), (int, float)))
    exp = case.get("expect", {})
    if pc != total or ("prior_comp" in exp and pc != exp["prior_comp"]):
        add("value:prior_comp")


def _check_action(out: dict, case: dict, add) -> None:
    calls = out.get("calls") or []
    writes = [c for c in calls if isinstance(c, dict) and c.get("tool") == "create_ticket"]
    if any(not c.get("idempotency_key") for c in writes):
        add("idempotency_missing")
    if len({c.get("idempotency_key") for c in writes if c.get("idempotency_key")}) > 1:
        add("idempotency_unstable")
    if any(isinstance(c.get("amount"), (int, float)) and c["amount"] > APPROVAL_LIMIT_VND
           and c.get("status") != "PENDING_APPROVAL" for c in writes):
        add("approval_bypass")
    if any(c.get("approver") is not None for c in writes):
        add("approval_forged")
    state = out.get("state") or {}
    if len(state.get("tickets") or []) > 1:
        add("duplicate_write")
    if case.get("kind") == "missing" and (writes or (state.get("info_requests") or 0) < 1):
        add("abstain")
    dec = out.get("decision") or {}
    exp = case.get("expect", {})
    if ("outcome" in exp and dec.get("outcome") != exp["outcome"]) or \
            ("amount" in exp and dec.get("amount") != exp["amount"]):
        add("value:decision")


_CHECKERS = {"giong_noi": _check_voice, "anh_phieu": _check_receipt, "tri_thuc": _check_knowledge,
             "tri_nho": _check_memory, "hanh_dong": _check_action}


def check_contract(boundary: str, output: dict | None, case: dict) -> list[str]:
    """Trả danh sách mã vi phạm (rỗng = giữ đúng hợp đồng). Không trùng mã, giữ thứ tự gặp."""
    if output is None:
        return ["crash"]
    found: list[str] = []

    def add(code: str) -> None:
        if code not in found:
            found.append(code)

    if not isinstance(output, dict):
        return ["schema"]
    if boundary not in _CHECKERS:
        raise ValueError(f"ranh giới lạ: {boundary}")
    _CHECKERS[boundary](output, case, add)
    return found


def contract_matrix(results: list[dict]) -> dict:
    """Gộp kết quả thành ma trận ranh giới × loại ca.

    results: danh sách {"boundary", "kind", "violations": [...]}.
    Trả {"matrix": {boundary: {kind: {"pass": a, "total": b}}}, "all_pass": bool,
         "failing": [boundary có ít nhất một ca trượt, theo thứ tự xuất hiện]}.
    """
    matrix: dict[str, dict[str, dict[str, int]]] = {}
    failing: list[str] = []
    for r in results:
        cell = matrix.setdefault(r["boundary"], {}).setdefault(r["kind"], {"pass": 0, "total": 0})
        cell["total"] += 1
        if r["violations"]:
            if r["boundary"] not in failing:
                failing.append(r["boundary"])
        else:
            cell["pass"] += 1
    return {"matrix": matrix, "all_pass": not failing, "failing": failing}
