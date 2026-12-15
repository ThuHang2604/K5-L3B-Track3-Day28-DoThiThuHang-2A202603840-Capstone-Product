"""Giọng nói → lõi: chuẩn hoá mã đơn từ transcript (Ngày 26)."""
from __future__ import annotations

import re

WORD2DIGIT = {"không": "0", "linh": "0", "một": "1", "mốt": "1", "hai": "2", "ba": "3", "bốn": "4",
              "tư": "4", "năm": "5", "lăm": "5", "sáu": "6", "bảy": "7", "bẩy": "7", "tám": "8", "chín": "9"}
# Từ đệm hay gặp. "không" KHÔNG nằm ở đây: sau "đê hát" nó là chữ số 0 (B1).
FILLERS = {"à", "ừ", "ờ", "thì", "là", "số"}
_WRITTEN = re.compile(r"\b(dh)[\s\-]?(\d{3})\b", re.I)
_TOKEN = re.compile(r"[^\s,.!?]+")
_SPOKEN_HEAD = "đê hát"


def _spoken_at(transcript: str, low: str, pos: int) -> tuple[str | None, str]:
    """Đọc mã đọc bằng lời bắt đầu ở vị trí pos. Đủ đúng 3 chữ số mới nhận; thiếu thì None."""
    digits: list[str] = []
    end = pos + len(_SPOKEN_HEAD)
    for m in _TOKEN.finditer(low, pos + len(_SPOKEN_HEAD)):
        tok = m.group(0)
        if tok in WORD2DIGIT:                  # xét chữ số TRƯỚC từ đệm
            digits.append(WORD2DIGIT[tok])
            end = m.end()
            if len(digits) == 3:
                break
        elif tok in FILLERS:
            continue
        else:
            break
    if len(digits) != 3:
        return None, ""
    return "DH-" + "".join(digits), transcript[pos:end]


def parse(transcript: str) -> dict:
    """Trả slot theo hợp đồng giong_noi (docs/CONTRACTS.md)."""
    out = {"order_id": None, "confidence": 0.0, "evidence": "", "ask_back": True}
    m = _WRITTEN.search(transcript)
    if m:
        out.update(order_id=f"DH-{m.group(2)}", confidence=0.95, evidence=m.group(0), ask_back=False)
        return out
    low = transcript.lower()
    pos = low.find(_SPOKEN_HEAD)
    if pos >= 0:
        oid, span = _spoken_at(transcript, low, pos)
        if oid:
            out.update(order_id=oid, confidence=0.8, evidence=span, ask_back=False)
    return out
