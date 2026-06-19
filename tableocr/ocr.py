from __future__ import annotations

import tempfile
import sys
from pathlib import Path
from typing import Any

from PIL import Image

from .config import LOCAL_PADDLEOCR_SOURCE, configure_local_environment, local_model_dirs
from .html_table import table_from_html
from .types import OcrBox, TableResult


class OcrUnavailable(RuntimeError):
    pass


class PaddleOcrEngine:
    def __init__(self) -> None:
        configure_local_environment()
        if LOCAL_PADDLEOCR_SOURCE.exists():
            source = str(LOCAL_PADDLEOCR_SOURCE)
            if source not in sys.path:
                sys.path.insert(0, source)
        try:
            from paddleocr import PaddleOCR
        except Exception as exc:  # pragma: no cover - depends on optional install
            raise OcrUnavailable(f"PaddleOCR 无法导入：{exc}。请先运行 install.ps1") from exc

        model_kwargs = local_model_dirs()
        common_kwargs = {
            "use_angle_cls": True,
            "lang": "ch",
            "use_gpu": False,
            "show_log": False,
            **model_kwargs,
        }
        self._ocr = _create_paddleocr(PaddleOCR, common_kwargs)
        self._structure = None
        try:
            from paddleocr import PPStructure

            structure_kwargs = {
                "show_log": False,
                "lang": "ch",
                "table": True,
                "ocr": True,
                "use_gpu": False,
                **model_kwargs,
            }
            self._structure = _create_ppstructure(PPStructure, structure_kwargs)
        except Exception as exc:
            self._structure_error = str(exc)
            self._structure = None
        else:
            self._structure_error = ""

    def recognize(self, image: Image.Image) -> list[OcrBox]:
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
            temp_path = Path(tmp.name)
            image.save(temp_path)
        try:
            raw = self._ocr.ocr(str(temp_path), cls=True)
        finally:
            temp_path.unlink(missing_ok=True)
        return _parse_paddle_ocr(raw)

    def recognize_table(self, image: Image.Image) -> TableResult | None:
        if self._structure is None:
            return None
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
            temp_path = Path(tmp.name)
            image.save(temp_path)
        try:
            raw = self._structure(str(temp_path))
        finally:
            temp_path.unlink(missing_ok=True)
        return _parse_structure_result(raw)


def _parse_paddle_ocr(raw: Any) -> list[OcrBox]:
    boxes: list[OcrBox] = []
    if not raw:
        return boxes
    lines = raw[0] if isinstance(raw, list) and raw and isinstance(raw[0], list) else raw
    for item in lines:
        try:
            points = item[0]
            text = str(item[1][0])
            confidence = float(item[1][1])
            xs = [float(p[0]) for p in points]
            ys = [float(p[1]) for p in points]
        except Exception:
            continue
        boxes.append(OcrBox(text=text, confidence=confidence, box=(min(xs), min(ys), max(xs), max(ys))))
    return boxes


def _create_paddleocr(cls: Any, kwargs: dict[str, Any]) -> Any:
    try:
        return cls(**kwargs)
    except TypeError:
        trimmed = {k: v for k, v in kwargs.items() if k not in {"show_log"}}
        return cls(**trimmed)


def _create_ppstructure(cls: Any, kwargs: dict[str, Any]) -> Any:
    try:
        return cls(**kwargs)
    except TypeError:
        trimmed = {k: v for k, v in kwargs.items() if k not in {"show_log", "use_angle_cls"}}
        return cls(**trimmed)


def _parse_structure_result(raw: Any) -> TableResult | None:
    if not raw:
        return None
    for item in raw:
        if not isinstance(item, dict):
            continue
        html = None
        res = item.get("res")
        if isinstance(res, dict):
            html = res.get("html") or res.get("pred_html")
        html = html or item.get("html") or item.get("pred_html")
        if isinstance(html, str) and "<table" in html.lower():
            parsed = table_from_html(html)
            if parsed:
                return parsed
    return None
