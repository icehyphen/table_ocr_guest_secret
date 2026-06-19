from __future__ import annotations

import os
import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from tableocr.converter import IMAGE_EXTENSIONS, convert_image
from tableocr.licensing import device_code, save_license, verify_license


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("tableocr 图片表格识别")
        self.geometry("900x580")
        self.minsize(780, 500)

        self.input_dir = tk.StringVar(value=str(PROJECT_ROOT / "picture"))
        self.output_dir = tk.StringVar(value=str(PROJECT_ROOT / "outputs"))
        self.status_text = tk.StringVar(value="请选择图片文件夹，然后点击开始转换。")
        self._queue: queue.Queue[tuple[str, object]] = queue.Queue()
        self._worker: threading.Thread | None = None

        self._build_ui()
        self.after(150, self._drain_queue)
        self.after(0, self._enforce_license)

    def _enforce_license(self) -> None:
        status = verify_license()
        if status.valid:
            return
        ActivationDialog(self, status.message)


    def _build_ui(self) -> None:
        root = ttk.Frame(self, padding=16)
        root.pack(fill=tk.BOTH, expand=True)

        title = ttk.Label(root, text="tableocr 图片表格识别", font=("Microsoft YaHei UI", 16, "bold"))
        title.pack(anchor=tk.W)

        form = ttk.Frame(root)
        form.pack(fill=tk.X, pady=(16, 10))
        form.columnconfigure(1, weight=1)

        ttk.Label(form, text="图片文件夹").grid(row=0, column=0, sticky=tk.W, padx=(0, 8), pady=5)
        ttk.Entry(form, textvariable=self.input_dir).grid(row=0, column=1, sticky=tk.EW, pady=5)
        ttk.Button(form, text="选择", command=self._choose_input).grid(row=0, column=2, padx=(8, 0), pady=5)

        ttk.Label(form, text="输出文件夹").grid(row=1, column=0, sticky=tk.W, padx=(0, 8), pady=5)
        ttk.Entry(form, textvariable=self.output_dir).grid(row=1, column=1, sticky=tk.EW, pady=5)
        ttk.Button(form, text="选择", command=self._choose_output).grid(row=1, column=2, padx=(8, 0), pady=5)

        actions = ttk.Frame(root)
        actions.pack(fill=tk.X, pady=(4, 10))
        self.start_button = ttk.Button(actions, text="开始转换", command=self._start)
        self.start_button.pack(side=tk.LEFT)
        ttk.Button(actions, text="打开输出文件夹", command=self._open_output).pack(side=tk.LEFT, padx=(8, 0))
        ttk.Label(actions, textvariable=self.status_text).pack(side=tk.LEFT, padx=(16, 0))

        columns = ("file", "status", "message")
        self.table = ttk.Treeview(root, columns=columns, show="headings")
        self.table.heading("file", text="图片")
        self.table.heading("status", text="状态")
        self.table.heading("message", text="说明")
        self.table.column("file", width=280, anchor=tk.W)
        self.table.column("status", width=110, anchor=tk.CENTER)
        self.table.column("message", width=470, anchor=tk.W)
        self.table.pack(fill=tk.BOTH, expand=True)

        yscroll = ttk.Scrollbar(self.table, orient=tk.VERTICAL, command=self.table.yview)
        self.table.configure(yscrollcommand=yscroll.set)
        yscroll.pack(side=tk.RIGHT, fill=tk.Y)

    def _choose_input(self) -> None:
        path = filedialog.askdirectory(initialdir=self.input_dir.get() or str(PROJECT_ROOT))
        if path:
            self.input_dir.set(path)

    def _choose_output(self) -> None:
        path = filedialog.askdirectory(initialdir=self.output_dir.get() or str(PROJECT_ROOT))
        if path:
            self.output_dir.set(path)

    def _open_output(self) -> None:
        output = Path(self.output_dir.get())
        output.mkdir(parents=True, exist_ok=True)
        os.startfile(output)

    def _start(self) -> None:
        if self._worker and self._worker.is_alive():
            return

        input_dir = Path(self.input_dir.get())
        output_dir = Path(self.output_dir.get())
        if not input_dir.exists():
            messagebox.showerror("无法开始", "图片文件夹不存在。")
            return

        for item in self.table.get_children():
            self.table.delete(item)

        images = [p for p in sorted(input_dir.iterdir()) if p.suffix.lower() in IMAGE_EXTENSIONS]
        if not images:
            messagebox.showinfo("没有图片", "所选文件夹里没有可处理的图片。")
            return

        for image in images:
            self.table.insert("", tk.END, iid=str(image), values=(image.name, "待处理", ""))

        self.start_button.configure(state=tk.DISABLED)
        self.status_text.set(f"开始处理 {len(images)} 张图片...")
        self._worker = threading.Thread(target=self._run_worker, args=(images, output_dir), daemon=True)
        self._worker.start()

    def _run_worker(self, images: list[Path], output_dir: Path) -> None:
        for image in images:
            self._queue.put(("status", (image, "识别中", "")))
            result = convert_image(image, output_dir)
            status = "需复核" if result.needs_review else "成功"
            if not result.ok:
                status = "失败"
            self._queue.put(("status", (image, status, result.message)))
        self._queue.put(("done", None))

    def _drain_queue(self) -> None:
        try:
            while True:
                kind, payload = self._queue.get_nowait()
                if kind == "status":
                    image, status, message = payload  # type: ignore[misc]
                    self.table.item(str(image), values=(Path(image).name, status, message))
                elif kind == "done":
                    self.start_button.configure(state=tk.NORMAL)
                    self.status_text.set("转换完成。标记为“需复核”的文件，请打开 Excel 检查黄色单元格。")
        except queue.Empty:
            pass
        self.after(150, self._drain_queue)


class ActivationDialog(tk.Toplevel):
    def __init__(self, app: App, reason: str) -> None:
        super().__init__(app)
        self.app = app
        self.token = tk.StringVar()
        self.title("tableocr 激活")
        self.geometry("650x360")
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self._quit)
        self.transient(app)
        self.grab_set()
        self.lift()
        self.focus_force()
        root = ttk.Frame(self, padding=18)
        root.pack(fill=tk.BOTH, expand=True)
        ttk.Label(root, text="需要有效授权码才能使用", font=("Microsoft YaHei UI", 15, "bold")).pack(anchor=tk.W)
        ttk.Label(root, text=reason, foreground="#a33").pack(anchor=tk.W, pady=(6, 14))
        ttk.Label(root, text="请将以下设备码发送给软件提供方：").pack(anchor=tk.W)
        code = ttk.Entry(root, width=72)
        code.insert(0, device_code())
        code.configure(state="readonly")
        code.pack(fill=tk.X, pady=(5, 14))
        ttk.Button(root, text="复制设备码", command=self._copy_device_code).pack(anchor=tk.W, pady=(0, 10))
        ttk.Label(root, text="收到的授权码：").pack(anchor=tk.W)
        ttk.Entry(root, textvariable=self.token).pack(fill=tk.X, pady=(5, 14))
        actions = ttk.Frame(root); actions.pack(anchor=tk.W)
        ttk.Button(actions, text="激活", command=self._activate).pack(side=tk.LEFT)
        ttk.Button(actions, text="退出", command=self._quit).pack(side=tk.LEFT, padx=(8, 0))

    def _activate(self) -> None:
        status = save_license(self.token.get())
        if not status.valid:
            messagebox.showerror("激活失败", status.message, parent=self)
            return
        messagebox.showinfo("激活成功", status.message, parent=self)
        self.grab_release()
        self.destroy()
        self.app.deiconify()

    def _copy_device_code(self) -> None:
        self.clipboard_clear()
        self.clipboard_append(device_code())
        messagebox.showinfo("已复制", "设备码已复制到剪贴板。", parent=self)

    def _quit(self) -> None:
        self.grab_release()
        self.app.destroy()


def main() -> None:
    App().mainloop()


if __name__ == "__main__":
    main()
