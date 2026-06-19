from __future__ import annotations

from html.parser import HTMLParser

from .normalize import normalize_cell_value
from .types import TableCell, TableResult


class _TableParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.rows: list[list[dict[str, object]]] = []
        self._current_row: list[dict[str, object]] | None = None
        self._current_cell: dict[str, object] | None = None
        self._text_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "tr":
            self._current_row = []
        elif tag in {"td", "th"} and self._current_row is not None:
            attr = {key: value for key, value in attrs}
            self._current_cell = {
                "text": "",
                "rowspan": int(attr.get("rowspan") or 1),
                "colspan": int(attr.get("colspan") or 1),
            }
            self._text_parts = []
        elif tag == "br" and self._current_cell is not None:
            self._text_parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._current_cell is not None:
            self._text_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag in {"td", "th"} and self._current_cell is not None and self._current_row is not None:
            self._current_cell["text"] = "".join(self._text_parts).strip()
            self._current_row.append(self._current_cell)
            self._current_cell = None
            self._text_parts = []
        elif tag == "tr" and self._current_row is not None:
            self.rows.append(self._current_row)
            self._current_row = None


def table_from_html(html: str, message: str = "已使用 PaddleOCR 表格结构引擎恢复表格。") -> TableResult | None:
    parser = _TableParser()
    parser.feed(html or "")
    if not parser.rows:
        return None

    occupied: set[tuple[int, int]] = set()
    cells: list[TableCell] = []
    max_col = 0
    for row_index, row in enumerate(parser.rows, start=1):
        col_index = 1
        for raw_cell in row:
            while (row_index, col_index) in occupied:
                col_index += 1
            text = str(raw_cell["text"])
            row_span = int(raw_cell["rowspan"])
            col_span = int(raw_cell["colspan"])
            value, number_format, conversion_review, note = normalize_cell_value(text)
            cells.append(
                TableCell(
                    row=row_index,
                    col=col_index,
                    text=text,
                    value=value,
                    number_format=number_format,
                    row_span=row_span,
                    col_span=col_span,
                    needs_review=conversion_review,
                    note=note,
                )
            )
            for r in range(row_index, row_index + row_span):
                for c in range(col_index, col_index + col_span):
                    occupied.add((r, c))
            col_index += col_span
            max_col = max(max_col, col_index - 1)

    row_count = len(parser.rows)
    return TableResult(
        cells=cells,
        rows=row_count,
        cols=max_col,
        column_widths=[16.0] * max_col,
        row_heights=[24.0] * row_count,
        message=message,
        needs_review=any(cell.needs_review for cell in cells),
    )
