from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class OcrBox:
    text: str
    confidence: float
    box: tuple[float, float, float, float]


@dataclass
class TableCell:
    row: int
    col: int
    text: str = ""
    confidence: float = 1.0
    row_span: int = 1
    col_span: int = 1
    align: str = "center"
    valign: str = "center"
    fill: str | None = None
    number_format: str | None = None
    value: Any = None
    needs_review: bool = False
    note: str | None = None


@dataclass
class TableResult:
    cells: list[TableCell]
    rows: int
    cols: int
    column_widths: list[float] = field(default_factory=list)
    row_heights: list[float] = field(default_factory=list)
    message: str = ""
    needs_review: bool = False


@dataclass
class ConversionResult:
    image_path: Path
    output_path: Path
    ok: bool
    needs_review: bool = False
    message: str = ""
