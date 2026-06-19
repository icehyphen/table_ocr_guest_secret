from __future__ import annotations

import re
from datetime import datetime
from typing import Any


LONG_IDENTIFIER_RE = re.compile(r"^[A-Za-z0-9\-]{8,}$")
INTEGER_RE = re.compile(r"^[+-]?\d+$")
DECIMAL_RE = re.compile(r"^[+-]?\d+\.\d+$")
DATE_PATTERNS = [
    ("%Y/%m/%d", re.compile(r"^\d{4}/\d{1,2}/\d{1,2}$")),
    ("%Y-%m-%d", re.compile(r"^\d{4}-\d{1,2}-\d{1,2}$")),
    ("%Y年%m月%d日", re.compile(r"^\d{4}年\d{1,2}月\d{1,2}日$")),
    ("%m月%d日", re.compile(r"^\d{1,2}月\d{1,2}日$")),
]


def normalize_cell_value(text: str) -> tuple[Any, str | None, bool, str | None]:
    raw = (text or "").strip()
    if not raw:
        return None, None, False, None

    compact = raw.replace(" ", "")
    data_compact = _compact_wrapped_data(raw)

    if LONG_IDENTIFIER_RE.match(data_compact) and not data_compact.replace("-", "").isdigit():
        return data_compact, "@", False, None

    for fmt, pattern in DATE_PATTERNS:
        candidate = data_compact if pattern.match(data_compact) else compact
        if pattern.match(candidate):
            try:
                value = datetime.strptime(candidate, fmt)
                if fmt == "%m月%d日":
                    value = value.replace(year=datetime.now().year)
                    return value, "m月d日", False, None
                return value, "yyyy/m/d", False, None
            except ValueError:
                return raw, None, True, "疑似日期，但无法可靠转换"

    if data_compact.isdigit() and len(data_compact) >= 8:
        return data_compact, "@", False, None

    normalized_number = (data_compact if _looks_like_wrapped_number(data_compact) else compact).replace(",", "")
    if INTEGER_RE.match(normalized_number):
        return int(normalized_number), "0", False, None
    if DECIMAL_RE.match(normalized_number):
        decimal_places = len(normalized_number.split(".", 1)[1])
        return float(normalized_number), "0." + ("0" * decimal_places), False, None

    return raw.replace("\\n", "\n"), None, False, None


def _compact_wrapped_data(text: str) -> str:
    return (
        text.replace("\r", "")
        .replace("\n", "")
        .replace(" ", "")
        .replace("\t", "")
        .replace("－", "-")
        .replace("—", "-")
        .replace("，", ",")
        .replace("。", ".")
    )


def _looks_like_wrapped_number(text: str) -> bool:
    candidate = text.replace(",", "")
    return bool(INTEGER_RE.match(candidate) or DECIMAL_RE.match(candidate))
