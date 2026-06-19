from __future__ import annotations

from pathlib import Path

from .excel_writer import write_excel
from .grid import build_grid_table
from .layout import build_table_from_ocr
from .ocr import OcrUnavailable, PaddleOcrEngine
from .preprocess import load_and_preprocess
from .types import ConversionResult, TableResult


IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"}


_ENGINE: PaddleOcrEngine | None = None


def convert_folder(input_dir: Path, output_dir: Path, low_confidence: float = 0.80) -> list[ConversionResult]:
    images = [p for p in sorted(input_dir.iterdir()) if p.suffix.lower() in IMAGE_EXTENSIONS]
    results = [convert_image(image, output_dir, low_confidence=low_confidence) for image in images]
    _write_summary(results, output_dir)
    return results


def convert_image(image_path: Path, output_dir: Path, low_confidence: float = 0.80) -> ConversionResult:
    output_path = output_dir / f"{image_path.stem}.xlsx"
    try:
        preprocessed = load_and_preprocess(image_path)
        try:
            engine = _get_engine()
            boxes = engine.recognize(preprocessed.image)
            table = None
            if image_path.suffix.lower() not in {".jpg", ".jpeg"}:
                table = build_grid_table(preprocessed.image, boxes, low_confidence=low_confidence)
            if table is None or (table.cols <= 3 and len(boxes) > 12):
                table = engine.recognize_table(preprocessed.image)
            if table is None:
                table = build_table_from_ocr(boxes, low_confidence=low_confidence)
            if preprocessed.rotation:
                table.message = f"已自动旋转 {preprocessed.rotation} 度。{table.message}".strip()
        except OcrUnavailable as exc:
            table = TableResult(cells=[], rows=0, cols=0, message=str(exc), needs_review=True)
        except Exception as exc:
            table = TableResult(cells=[], rows=0, cols=0, message=f"OCR 运行失败：{exc}", needs_review=True)

        write_excel(table, image_path, output_path)
        message = table.message or ("已生成，黄色单元格需要复核。" if table.needs_review else "已生成。")
        return ConversionResult(
            image_path=image_path,
            output_path=output_path,
            ok=True,
            needs_review=table.needs_review,
            message=message,
        )
    except Exception as exc:
        return ConversionResult(image_path=image_path, output_path=output_path, ok=False, needs_review=True, message=str(exc))


def _get_engine() -> PaddleOcrEngine:
    global _ENGINE
    if _ENGINE is None:
        _ENGINE = PaddleOcrEngine()
    return _ENGINE


def _write_summary(results: list[ConversionResult], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    lines = ["文件名,状态,是否需复核,输出文件,说明"]
    for result in results:
        status = "成功" if result.ok else "失败"
        review = "是" if result.needs_review else "否"
        lines.append(
            ",".join(
                [
                    _csv(result.image_path.name),
                    _csv(status),
                    _csv(review),
                    _csv(str(result.output_path)),
                    _csv(result.message),
                ]
            )
        )
    (output_dir / "_识别结果清单.csv").write_text("\n".join(lines), encoding="utf-8-sig")


def _csv(value: str) -> str:
    return '"' + value.replace('"', '""').replace("\r", " ").replace("\n", " ") + '"'
