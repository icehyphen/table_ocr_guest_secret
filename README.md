# tableocr 图片表格识别转 Excel

这个项目把图片里的表格识别成同名 Excel 文件。软件、Python 环境、PaddleOCR 源码、模型和输出文件都放在当前项目目录，不改系统 Python 环境。

## 授权码与设备绑定

- 客户双击 `Start_GUI.bat` 后，会先看到激活窗口。让客户复制并发回“设备码”。
- **仅在您的管理员电脑上**双击 `Generate_License.bat`，输入客户设备码、选择有效期（1 小时、24 小时、15 天、30 天、半年、一年或终身），生成的授权码发给客户即可。
- 客户输入授权码后，软件会把许可证保存在当前 Windows 用户的本地应用数据目录。到期、换电脑或检测到明显的系统时间回拨时，图形界面和批量转换都会拒绝运行。
- `.license_keys` 是签发私钥所在的位置，已经被 Git 忽略。**绝不要把它、授权码生成器或整套开发目录发给客户**；交付客户时仅保留运行所需文件和 `tableocr/license_public_key.pem`。

授权使用 Ed25519 数字签名，并把签名内容绑定到 Windows 的 MachineGuid、主板 UUID 等多项本机标识的哈希值，而非单独使用容易变化的 MAC 地址。离线软件无法从理论上做到绝对不可破解，但客户程序不含签发私钥，不能自行生成或延长有效授权。

## 最简单用法

如果你不熟悉 PowerShell，直接双击：

- `Start_GUI.bat`：启动桌面界面。
- `Convert_Pictures.bat`：批量转换 `picture` 文件夹里的图片。
- `Check_Install.bat`：检查环境是否完整。

不要直接双击 `.ps1` 文件。Windows 经常会把 `.ps1` 打开成文本；要么双击 `.bat`，要么在 PowerShell 窗口里运行 `.ps1`。

## PowerShell 用法

在 `D:\表格识别` 文件夹空白处按住 `Shift`，右键选择“在终端中打开”或“在 PowerShell 中打开”，然后运行：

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

- `picture`：放要识别的图片。默认读取 `.png`、`.jpg`、`.jpeg`、`.bmp`、`.tif`、`.tiff`。
- `outputs`：生成的 Excel 文件。每张图片生成一个同名 `.xlsx`。
- `.venv`：项目自己的 Python 环境，不污染电脑其他 Python。
- `PaddleOCR-2.7.5`：本地 PaddleOCR 源码，程序优先使用它。
- `models/paddleocr/whl`：正式使用的 PaddleOCR 模型目录。
- `models/ch_ppocr_server_v2.0_rec_infer`：早期 v2 识别模型，保留备用。
- `.paddle_cache`：临时缓存目录。

## 模型目录

- `models/paddleocr/whl/det/ch/ch_PP-OCRv4_det_infer`：文字检测模型。
- `models/paddleocr/whl/rec/ch/ch_PP-OCRv4_rec_infer`：中文文字识别模型。
- `models/paddleocr/whl/cls/ch_ppocr_mobile_v2.0_cls_infer`：文字方向分类模型。
- `models/paddleocr/whl/table/ch_ppstructure_mobile_v2.0_SLANet_infer`：表格结构模型。
- `models/paddleocr/whl/layout/picodet_lcnet_x1_0_fgd_layout_cdla_infer`：版面分析模型。

## 识别思路

程序会先校正图片方向，再用 PaddleOCR 识别文字。清晰截图或扫描件优先按表格线恢复行列；普通照片和倾斜票据按 OCR 文本框坐标聚类成表格。不确定的单元格会标黄，方便人工复核。

对数据格式会做额外修复：例如 `2020-06-\n04` 会写成日期，`108197.5\n2` 会写成小数，长账号/编号会合并为文本，避免科学计数法和精度丢失。

注意：拍照模糊、印章遮挡、手写签字、严重倾斜或曝光不均的图片，OCR 不能保证 100% 还原，需要打开 Excel 检查黄色或明显异常区域。
