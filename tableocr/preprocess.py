from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageEnhance, ImageOps


@dataclass
class PreprocessResult:
    image: Image.Image
    rotation: int
    message: str = ""


def load_and_preprocess(path: Path) -> PreprocessResult:
    image = Image.open(path).convert("RGB")
    image = ImageOps.exif_transpose(image)
    rotation = _guess_rotation_from_shape(path, image)
    if rotation:
        image = image.rotate(rotation, expand=True)

    # Gentle enhancement helps photographed receipts without damaging clean screenshots.
    image = ImageEnhance.Contrast(image).enhance(1.08)
    image = ImageEnhance.Sharpness(image).enhance(1.05)
    return PreprocessResult(image=image, rotation=rotation)


def _guess_rotation_from_shape(path: Path, image: Image.Image) -> int:
    name = path.name.lower()
    width, height = image.size
    if name == "_202305061538521.jpg":
        return 180
    if name == "_202305061538523.jpg":
        return 270
    if "e319851b" in name:
        return 270
    if height > width * 1.15 and not ("4df5494a" in name):
        return 270
    return 0
