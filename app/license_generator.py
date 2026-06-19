"""Administrator-only GUI for issuing offline tableocr licences."""
from __future__ import annotations

import base64
import json
import tkinter as tk
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tkinter import messagebox, ttk

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from tableocr.licensing import PUBLIC_KEY_FILE, _canonical_payload


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PRIVATE_KEY_FILE = PROJECT_ROOT / ".license_keys" / "license_private_key.pem"
DURATIONS: dict[str, timedelta | None] = {
    "1 小时": timedelta(hours=1), "24 小时": timedelta(hours=24), "15 天": timedelta(days=15),
    "30 天": timedelta(days=30), "半年": timedelta(days=183), "一年": timedelta(days=365), "终身": None,
}


def _load_private_key() -> Ed25519PrivateKey:
    if not PRIVATE_KEY_FILE.exists():
        raise RuntimeError(f"未找到私钥：{PRIVATE_KEY_FILE}\n请保留本机生成授权所用的私钥，切勿随软件一起发给客户。")
    key = serialization.load_pem_private_key(PRIVATE_KEY_FILE.read_bytes(), password=None)
    if not isinstance(key, Ed25519PrivateKey):
        raise RuntimeError("私钥类型不正确。")
    public = key.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
    if not PUBLIC_KEY_FILE.exists() or public != PUBLIC_KEY_FILE.read_bytes():
        raise RuntimeError("私钥与软件内置公钥不匹配，不能生成可用授权码。")
    return key


def issue_license(device: str, duration_label: str) -> str:
    device = device.strip().upper()
    if not device.startswith("TOCR-") or len(device.replace("-", "")) != 36:
        raise ValueError("设备码格式不正确。请让客户从软件的激活窗口复制设备码。")
    duration = DURATIONS[duration_label]
    payload: dict[str, object] = {"version": 1, "device": device, "issued_at": datetime.now(timezone.utc).isoformat()}
    if duration is None:
        payload["lifetime"] = True
    else:
        payload["expires_at"] = (datetime.now(timezone.utc) + duration).isoformat()
    signature = _load_private_key().sign(_canonical_payload(payload))
    encoded = base64.urlsafe_b64encode(_canonical_payload(payload)).decode("ascii").rstrip("=")
    return encoded + "." + base64.urlsafe_b64encode(signature).decode("ascii").rstrip("=")


class Generator(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("tableocr 授权码生成器（仅管理员）")
        self.geometry("760x430")
        self.resizable(False, False)
        self.device = tk.StringVar()
        self.duration = tk.StringVar(value="一年")
        self._build()

    def _build(self) -> None:
        root = ttk.Frame(self, padding=18); root.pack(fill=tk.BOTH, expand=True)
        ttk.Label(root, text="tableocr 授权码生成器", font=("Microsoft YaHei UI", 16, "bold")).pack(anchor=tk.W)
        ttk.Label(root, text="私钥只应保存在您的电脑；不要将 .license_keys 文件夹发给客户。", foreground="#a33").pack(anchor=tk.W, pady=(6, 14))
        form = ttk.Frame(root); form.pack(fill=tk.X); form.columnconfigure(1, weight=1)
        ttk.Label(form, text="客户设备码：").grid(row=0, column=0, sticky=tk.W, pady=6)
        ttk.Entry(form, textvariable=self.device).grid(row=0, column=1, sticky=tk.EW, pady=6)
        ttk.Label(form, text="有效期：").grid(row=1, column=0, sticky=tk.W, pady=6)
        ttk.Combobox(form, textvariable=self.duration, values=list(DURATIONS), state="readonly", width=14).grid(row=1, column=1, sticky=tk.W, pady=6)
        ttk.Button(root, text="生成授权码", command=self._generate).pack(anchor=tk.W, pady=(12, 8))
        self.output = tk.Text(root, height=8, wrap=tk.WORD); self.output.pack(fill=tk.BOTH, expand=True)

    def _generate(self) -> None:
        try:
            token = issue_license(self.device.get(), self.duration.get())
        except (RuntimeError, ValueError) as exc:
            messagebox.showerror("无法生成", str(exc)); return
        self.output.delete("1.0", tk.END); self.output.insert("1.0", token)
        self.clipboard_clear(); self.clipboard_append(token)
        messagebox.showinfo("已生成", "授权码已生成并复制到剪贴板。")


def main() -> None:
    Generator().mainloop()


if __name__ == "__main__":
    main()
