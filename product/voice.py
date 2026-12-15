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


def mentions(transcript: str) -> list[tuple[int, str | None, float, str]]:
    """Mọi lần khách nhắc mã đơn, theo vị trí: (vị trí, mã hoặc None nếu đọc dở, độ tin, bằng chứng)."""
    found = [(m.start(), f"DH-{m.group(2)}", 0.95, m.group(0)) for m in _WRITTEN.finditer(transcript)]
    low = transcript.lower()
    pos = low.find(_SPOKEN_HEAD)
    while pos >= 0:
        oid, span = _spoken_at(transcript, low, pos)
        found.append((pos, oid, 0.8 if oid else 0.0, span))
        pos = low.find(_SPOKEN_HEAD, pos + len(_SPOKEN_HEAD))
    return sorted(found, key=lambda x: x[0])


def parse(transcript: str) -> dict:
    """Trả slot theo hợp đồng giong_noi (docs/CONTRACTS.md).

    Khách tự sửa trong cùng cuộc gọi ("DH-123, à nhầm, DH-321") thì mã nói SAU CÙNG là mã thật.
    Lần nhắc sau cùng mà đọc dở (không đủ 3 chữ số) thì không đoán: hỏi lại.
    """
    out = {"order_id": None, "confidence": 0.0, "evidence": "", "ask_back": True}
    found = mentions(transcript)
    if found:
        _, oid, conf, ev = found[-1]
        if oid:
            if len({m[1] for m in found}) > 1:
                conf = min(conf, 0.7)                  # có sửa mã: giảm độ tin, vẫn nhận mã sau cùng
            out.update(order_id=oid, confidence=conf, evidence=ev, ask_back=False)
    return out
