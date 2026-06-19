from __future__ import annotations

from statistics import median

from .normalize import normalize_cell_value
from .types import OcrBox, TableCell, TableResult


def build_table_from_ocr(boxes: list[OcrBox], low_confidence: float = 0.80) -> TableResult:
    if not boxes:
        return TableResult(cells=[], rows=0, cols=0, message="没有识别到文字", needs_review=True)

    rows = _cluster_rows(boxes)
    x_centers = sorted((box.box[0] + box.box[2]) / 2 for box in boxes)
    columns = _cluster_values(x_centers, tolerance=max(18.0, _median_width(boxes) * 0.65))

    cells: list[TableCell] = []
    for row_index, row_boxes in enumerate(rows):
        row_boxes = sorted(row_boxes, key=lambda b: b.box[0])
        for box in row_boxes:
            x_center = (box.box[0] + box.box[2]) / 2
            col_index = min(range(len(columns)), key=lambda i: abs(columns[i] - x_center))
            value, number_format, conversion_review, note = normalize_cell_value(box.text)
            low = box.confidence < low_confidence
            cells.append(
                TableCell(
                    row=row_index + 1,
                    col=col_index + 1,
                    text=box.text,
                    confidence=box.confidence,
                    value=value,
                    number_format=number_format,
                    needs_review=low or conversion_review,
                    note=note or ("OCR 置信度较低" if low else None),
                )
            )

    row_count = max(cell.row for cell in cells)
    col_count = max(cell.col for cell in cells)
    return TableResult(
        cells=_merge_duplicate_cells(cells),
        rows=row_count,
        cols=col_count,
        column_widths=[16.0] * col_count,
        row_heights=[24.0] * row_count,
        needs_review=any(cell.needs_review for cell in cells),
    )


def _cluster_rows(boxes: list[OcrBox]) -> list[list[OcrBox]]:
    heights = [box.box[3] - box.box[1] for box in boxes]
    tolerance = max(12.0, median(heights) * 0.75 if heights else 18.0)
    sorted_boxes = sorted(boxes, key=lambda b: (b.box[1] + b.box[3]) / 2)
    rows: list[list[OcrBox]] = []
    centers: list[float] = []
    for box in sorted_boxes:
        y_center = (box.box[1] + box.box[3]) / 2
        match = None
        for index, center in enumerate(centers):
            if abs(center - y_center) <= tolerance:
                match = index
                break
        if match is None:
            rows.append([box])
            centers.append(y_center)
        else:
            rows[match].append(box)
            centers[match] = (centers[match] + y_center) / 2
    return rows


def _cluster_values(values: list[float], tolerance: float) -> list[float]:
    clusters: list[list[float]] = []
    for value in values:
        if not clusters or abs(value - sum(clusters[-1]) / len(clusters[-1])) > tolerance:
            clusters.append([value])
        else:
            clusters[-1].append(value)
    return [sum(cluster) / len(cluster) for cluster in clusters]


def _median_width(boxes: list[OcrBox]) -> float:
    widths = sorted(box.box[2] - box.box[0] for box in boxes)
    if not widths:
        return 40.0
    return median(widths)


def _merge_duplicate_cells(cells: list[TableCell]) -> list[TableCell]:
    by_position: dict[tuple[int, int], TableCell] = {}
    for cell in cells:
        key = (cell.row, cell.col)
        if key not in by_position:
            by_position[key] = cell
            continue
        existing = by_position[key]
        existing.text = "\n".join(part for part in [existing.text, cell.text] if part)
        value, number_format, conversion_review, note = normalize_cell_value(existing.text)
        existing.value = value
        existing.number_format = number_format
        existing.confidence = min(existing.confidence, cell.confidence)
        existing.needs_review = existing.needs_review or cell.needs_review or conversion_review
        existing.note = existing.note or cell.note or note
    return list(by_position.values())
