from __future__ import annotations

import argparse
from pathlib import Path

from tableocr.converter import convert_folder
from tableocr.licensing import device_code, verify_license


def main() -> int:
    license_status = verify_license()
    if not license_status.valid:
        print(f"授权不可用：{license_status.message}")
        print(f"本机设备码：{device_code()}")
        return 3
    parser = argparse.ArgumentParser(description="批量把图片表格识别成 Excel 文件")
    parser.add_argument("--input", default="picture", help="输入图片文件夹")
    parser.add_argument("--output", default="outputs", help="输出 Excel 文件夹")
    parser.add_argument("--confidence", type=float, default=0.80, help="低置信度标黄阈值")
    args = parser.parse_args()

    results = convert_folder(Path(args.input), Path(args.output), low_confidence=args.confidence)
    for result in results:
        status = "成功" if result.ok else "失败"
        review = "，需复核" if result.needs_review else ""
        print(f"{status}{review}: {result.image_path.name} -> {result.output_path}")
        if result.message:
            print(f"  {result.message}")
    return 0 if all(result.ok for result in results) else 2


if __name__ == "__main__":
    raise SystemExit(main())
