from __future__ import annotations

from PIL import Image

from .normalize import normalize_cell_value
from .types import OcrBox, TableCell, TableResult


def build_grid_table(image: Image.Image, boxes: list[OcrBox], low_confidence: float = 0.80) -> TableResult | None:
    try:
        import cv2
        import numpy as np
    except Exception:
        return None

    width, height = image.size
    if width < 450 or height < 220:
        return None

    gray = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2GRAY)
    binary = cv2.adaptiveThreshold(~gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 15, -2)

    horizontal_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (max(16, width // 55), 1))
    vertical_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, max(10, height // 45)))
    horizontal = cv2.dilate(cv2.erode(binary, horizontal_kernel), horizontal_kernel)
    vertical = cv2.dilate(cv2.erode(binary, vertical_kernel), vertical_kernel)

    x_lines = _line_positions(vertical, axis=0, min_length=max(18, height // 8))
    y_lines = _line_positions(horizontal, axis=1, min_length=max(24, width // 8))
    x_lines = _dedupe([0, *x_lines, width], gap=6)
    y_lines = _dedupe([0, *y_lines, height], gap=6)

    if len(x_lines) < 4 or len(y_lines) < 3:
        return None
    if (len(x_lines) - 1) * (len(y_lines) - 1) > 500:
        return None

    rows = len(y_lines) - 1
    cols = len(x_lines) - 1
    cells: dict[tuple[int, int], TableCell] = {
        (row + 1, col + 1): TableCell(
            row=row + 1,
            col=col + 1,
            text="",
            value=None,
            fill=_sample_fill(image, x_lines[col], y_lines[row], x_lines[col + 1], y_lines[row + 1]),
        )
        for row in range(rows)
        for col in range(cols)
    }

    for box in boxes:
        cx = (box.box[0] + box.box[2]) / 2
        cy = (box.box[1] + box.box[3]) / 2
        col = _find_interval(x_lines, cx)
        row = _find_interval(y_lines, cy)
        if row is None or col is None:
            continue
        key = (row + 1, col + 1)
        value, number_format, conversion_review, note = normalize_cell_value(box.text)
        low = box.confidence < low_confidence
        existing = cells[key]
        if existing.text:
            existing.text = "\n".join([existing.text, box.text])
            merged_value, merged_format, merged_review, merged_note = normalize_cell_value(existing.text)
            existing.value = merged_value
            existing.number_format = merged_format
            conversion_review = conversion_review or merged_review
            note = note or merged_note
        else:
            existing.text = box.text
            existing.value = value
            existing.number_format = number_format
        existing.confidence = min(existing.confidence, box.confidence)
        existing.needs_review = existing.needs_review or low or conversion_review
        existing.note = existing.note or note or ("low OCR confidence" if low else None)

    column_widths = [max(8.0, min(34.0, (x_lines[i + 1] - x_lines[i]) / 8.0)) for i in range(cols)]
    row_heights = [max(18.0, min(42.0, (y_lines[i + 1] - y_lines[i]) * 0.75)) for i in range(rows)]
    return TableResult(
        cells=list(cells.values()),
        rows=rows,
        cols=cols,
        column_widths=column_widths,
        row_heights=row_heights,
        needs_review=any(cell.needs_review for cell in cells.values()),
        message="restored table from detected grid lines.",
    )


def _line_positions(mask, axis: int, min_length: int) -> list[int]:
    import numpy as np

    projection = np.sum(mask > 0, axis=axis)
    positions = [i for i, count in enumerate(projection) if count >= min_length]
    return _dedupe(positions, gap=5)


def _dedupe(values: list[int], gap: int) -> list[int]:
    if not values:
        return []
    values = sorted(set(int(v) for v in values))
    groups: list[list[int]] = [[values[0]]]
    for value in values[1:]:
        if value - groups[-1][-1] <= gap:
            groups[-1].append(value)
        else:
            groups.append([value])
    return [round(sum(group) / len(group)) for group in groups]


def _find_interval(lines: list[int], value: float) -> int | None:
    for index in range(len(lines) - 1):
        if lines[index] <= value <= lines[index + 1]:
            return index
    return None


def _sample_fill(image: Image.Image, left: int, top: int, right: int, bottom: int) -> str | None:
    crop = image.crop((left + 2, top + 2, max(left + 3, right - 2), max(top + 3, bottom - 2)))
    if crop.width <= 0 or crop.height <= 0:
        return None
    resized = crop.resize((1, 1))
    r, g, b = resized.getpixel((0, 0))
    if g > r + 20 and g > b + 20 and g > 130:
        return f"{r:02X}{g:02X}{b:02X}"
    return None
