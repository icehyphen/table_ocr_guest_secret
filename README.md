# tableocr

tableocr 会把图片里的表格识别成同名 Excel 文件。软件、Python 环境、PaddleOCR 源码、模型和输出文件都放在当前项目目录，不需要改系统 Python 环境。

## 最简单用法

如果你不熟悉 PowerShell，直接双击这些文件：

- `Start_GUI.bat`：启动桌面界面。
- `Convert_Pictures.bat`：直接批量转换 `picture` 文件夹里的图片。
- `Check_Install.bat`：检查环境是否完整。

双击 `.ps1` 文件通常会打开成文本，这是 Windows 的正常行为；要么双击 `.bat`，要么在 PowerShell 里运行 `.ps1`。

## PowerShell 用法

在 tableocr 项目目录空白处按住 `Shift`，右键选择“在终端中打开”或“在 PowerShell 中打开”，然后运行：

```powershell
.\check_install.ps1
```

看到下面几项都是 `True`，说明环境可用：

```text
paddle True
cv2 True
openpyxl True
PIL True
paddleocr True
numpy True
```

启动桌面界面：

```powershell
.\run_gui.ps1
```

批量转换默认图片目录：

```powershell
.\run_batch.ps1
```

## 文件夹规则

- `picture`：放要识别的图片。默认会读取这里的 `.png`、`.jpg`、`.jpeg` 等图片。
- `outputs`：生成的 Excel 文件。每张图片生成一个同名 `.xlsx`。
- `.venv`：项目自己的 Python 环境，不污染电脑其他 Python。
- `PaddleOCR-2.7.5`：你放入的 PaddleOCR 开源源码，程序优先使用它。
- `models/ch_ppocr_server_v2.0_rec_infer`：你原来放入的 PaddleOCR v2 识别模型，保留作备用。
- `models/paddleocr/whl`：正式使用的 PaddleOCR 模型目录。
  - `det/ch/ch_PP-OCRv4_det_infer`：文字检测模型。
  - `rec/ch/ch_PP-OCRv4_rec_infer`：中文文字识别模型。
  - `cls/ch_ppocr_mobile_v2.0_cls_infer`：文字方向分类模型。
  - `table/ch_ppstructure_mobile_v2.0_SLANet_infer`：表格结构模型。
  - `layout/picodet_lcnet_x1_0_fgd_layout_cdla_infer`：版面分析模型。
- `.paddle_cache`：临时缓存目录。以后模型会优先放 `models/paddleocr`，这里只是缓存。

## 识别思路

程序会先自动校正图片方向，然后用 PaddleOCR 识别文字。清晰截图或扫描件会优先按表格线恢复行列；普通照片和倾斜票据会按 OCR 文本框坐标聚类成表格。识别不确定的单元格会标黄，方便人工复核。

注意：拍照模糊、印章遮挡、手写签字、严重倾斜或曝光不均的图片，OCR 不能保证 100% 还原，需要打开 Excel 检查黄色或明显异常的区域。
