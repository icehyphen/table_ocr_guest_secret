from __future__ import annotations

import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CACHE_DIR = PROJECT_ROOT / ".paddle_cache"
MODEL_DIR = PROJECT_ROOT / "models"
PADDLEOCR_MODEL_DIR = MODEL_DIR / "paddleocr"
OUTPUT_DIR = PROJECT_ROOT / "outputs"
LOCAL_PADDLEOCR_SOURCE = PROJECT_ROOT / "PaddleOCR-2.7.5" / "PaddleOCR-2.7.5"


def configure_local_environment() -> None:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    PADDLEOCR_MODEL_DIR.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("PADDLE_HOME", "models/paddleocr")
    os.environ.setdefault("PPOCR_HOME", "models/paddleocr")
    os.environ.setdefault("PADDLEOCR_HOME", "models/paddleocr")
    os.environ.setdefault("HF_HOME", ".paddle_cache/hf")


def local_model_dirs() -> dict[str, str]:
    candidates = {
        "rec_model_dir": [
            PADDLEOCR_MODEL_DIR / "whl" / "rec" / "ch" / "ch_PP-OCRv4_rec_infer",
            MODEL_DIR / "ch_PP-OCRv4_rec_infer",
            MODEL_DIR / "ch_PP-OCRv3_rec_infer",
            CACHE_DIR / "whl" / "rec" / "ch" / "ch_PP-OCRv4_rec_infer",
        ],
        "det_model_dir": [
            MODEL_DIR / "ch_PP-OCRv4_det_infer",
            MODEL_DIR / "ch_PP-OCRv3_det_infer",
            MODEL_DIR / "ch_ppocr_server_v2.0_det_infer",
            PADDLEOCR_MODEL_DIR / "whl" / "det" / "ch" / "ch_PP-OCRv4_det_infer",
            CACHE_DIR / "whl" / "det" / "ch" / "ch_PP-OCRv4_det_infer",
        ],
        "cls_model_dir": [
            MODEL_DIR / "ch_ppocr_mobile_v2.0_cls_infer",
            MODEL_DIR / "ch_PP-OCRv4_cls_infer",
            PADDLEOCR_MODEL_DIR / "whl" / "cls" / "ch_ppocr_mobile_v2.0_cls_infer",
            CACHE_DIR / "whl" / "cls" / "ch_ppocr_mobile_v2.0_cls_infer",
        ],
        "table_model_dir": [
            MODEL_DIR / "ch_ppstructure_mobile_v2.0_SLANet_infer",
            MODEL_DIR / "ch_ppstructure_mobile_v2.0_table_infer",
            MODEL_DIR / "SLANet",
            PADDLEOCR_MODEL_DIR / "whl" / "table" / "ch_ppstructure_mobile_v2.0_SLANet_infer",
            CACHE_DIR / "whl" / "table" / "ch_ppstructure_mobile_v2.0_SLANet_infer",
        ],
        "layout_model_dir": [
            MODEL_DIR / "picodet_lcnet_x1_0_fgd_layout_cdla_infer",
            MODEL_DIR / "picodet_lcnet_x1_0_layout_infer",
            PADDLEOCR_MODEL_DIR / "whl" / "layout" / "picodet_lcnet_x1_0_fgd_layout_cdla_infer",
            CACHE_DIR / "whl" / "layout" / "picodet_lcnet_x1_0_fgd_layout_cdla_infer",
        ],
    }
    found: dict[str, str] = {}
    for key, paths in candidates.items():
        for path in paths:
            if (path / "inference.pdmodel").exists() and (path / "inference.pdiparams").exists():
                found[key] = _relative_for_paddle(path)
                break
    return found


def _relative_for_paddle(path: Path) -> str:
    try:
        return str(path.relative_to(PROJECT_ROOT)).replace("/", "\\")
    except ValueError:
        return str(path)
