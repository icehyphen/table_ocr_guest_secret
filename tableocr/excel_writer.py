from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.drawing.image import Image as ExcelImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from .types import TableResult


LOW_CONFIDENCE_FILL = PatternFill("solid", fgColor="FFF2CC")
HEADER_FILL = PatternFill("solid", fgColor="D9EAD3")
THIN_SIDE = Side(style="thin", color="808080")
DEFAULT_BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)


def write_excel(table: TableResult, image_path: Path, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = _safe_sheet_name(image_path.stem)
    sheet.freeze_panes = "A2"

    if table.cells:
        _write_cells(sheet, table)
    else:
        sheet["A1"] = "未识别到可写入的表格文字，请确认 PaddleOCR 是否安装成功，或图片是否清晰。"
        sheet["A1"].fill = LOW_CONFIDENCE_FILL
        sheet["A1"].alignment = Alignment(wrap_text=True, vertical="center")
        sheet.row_dimensions[1].height = 42
        sheet.column_dimensions["A"].width = 68

    _add_source_preview(sheet, image_path, table.cols + 3 if table.cols else 3)
    workbook.save(output_path)


def _write_cells(sheet, table: TableResult) -> None:
    for cell in table.cells:
        target = sheet.cell(row=cell.row, column=cell.col)
        target.value = cell.value if cell.value is not None else cell.text
        target.alignment = Alignment(
            horizontal=cell.align,
            vertical=cell.valign,
            wrap_text=_should_wrap(cell),
        )
        target.border = DEFAULT_BORDER
        if cell.fill:
            target.fill = PatternFill("solid", fgColor=cell.fill)
        if cell.row == 1:
            target.fill = HEADER_FILL
            target.font = Font(bold=True)
        if cell.needs_review:
            target.fill = LOW_CONFIDENCE_FILL
            target.comment = Comment(cell.note or "需要人工复核", "OCR")
        if cell.number_format:
            target.number_format = cell.number_format
        if cell.row_span > 1 or cell.col_span > 1:
            sheet.merge_cells(
                start_row=cell.row,
                start_column=cell.col,
                end_row=cell.row + cell.row_span - 1,
                end_column=cell.col + cell.col_span - 1,
            )

    for row in range(1, table.rows + 1):
        sheet.row_dimensions[row].height = table.row_heights[row - 1] if row - 1 < len(table.row_heights) else 24
    for col in range(1, table.cols + 1):
        letter = get_column_letter(col)
        base_width = table.column_widths[col - 1] if col - 1 < len(table.column_widths) else 16
        data_width = _data_width_for_column(table, col)
        sheet.column_dimensions[letter].width = max(base_width, data_width)


def _add_source_preview(sheet, image_path: Path, start_col: int) -> None:
    try:
        preview = ExcelImage(str(image_path))
    except Exception:
        return
    max_width = 420
    if preview.width > max_width:
        ratio = max_width / preview.width
        preview.width = int(preview.width * ratio)
        preview.height = int(preview.height * ratio)
    anchor = f"{get_column_letter(max(start_col, 3))}1"
    sheet.add_image(preview, anchor)


def _safe_sheet_name(name: str) -> str:
    for char in "[]:*?/\\":
        name = name.replace(char, "_")
    return (name or "Sheet1")[:31]


def _should_wrap(cell) -> bool:
    if cell.number_format:
        return False
    value = cell.value if cell.value is not None else cell.text
    return "\n" in str(value)


def _data_width_for_column(table: TableResult, col: int) -> float:
    width = 0.0
    for cell in table.cells:
        if cell.col != col:
            continue
        if cell.number_format or isinstance(cell.value, (int, float)):
            width = max(width, min(24.0, max(12.0, len(str(cell.value)) + 2)))
    return width
