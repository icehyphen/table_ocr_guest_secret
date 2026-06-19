"""Offline, device-bound licence verification.

The application contains only the Ed25519 public key.  Keep the matching
private key on the administrator's machine and use ``app.license_generator``
to sign licences; never distribute that private key with the application.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import platform
import subprocess
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import load_pem_public_key


APP_NAME = "tableocr"
PUBLIC_KEY_FILE = Path(__file__).with_name("license_public_key.pem")
# LocalAppData is writable for a normal Windows user; ProgramData would make
# activation unnecessarily require administrator rights.
LICENSE_FILE = Path(os.environ.get("LOCALAPPDATA", Path.home())) / APP_NAME / "license.key"
STATE_FILE = Path(os.environ.get("LOCALAPPDATA", Path.home())) / APP_NAME / "license_state.json"


@dataclass(frozen=True)
class LicenseStatus:
    valid: bool
    message: str
    expires_at: datetime | None = None


def _read_windows_value(command: list[str]) -> str:
    """Read a stable Windows identifier without making activation depend on MAC."""
    try:
        completed = subprocess.run(command, capture_output=True, text=True, timeout=4, creationflags=0x08000000)
        lines = [line.strip() for line in completed.stdout.splitlines() if line.strip()]
        return lines[-1] if len(lines) > 1 else (lines[0] if lines else "")
    except (OSError, subprocess.SubprocessError):
        return ""


def device_code() -> str:
    """A privacy-preserving, stable hardware fingerprint for one Windows PC."""
    parts = [platform.system(), platform.machine(), _read_windows_value(["wmic", "csproduct", "get", "uuid"])]
    try:
        import winreg  # Windows only
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography") as key:
            parts.append(winreg.QueryValueEx(key, "MachineGuid")[0])
    except (ImportError, OSError):
        pass
    # A final fallback stops empty fingerprints on unusual Windows images.
    parts.append(str(uuid.getnode()))
    digest = hashlib.sha256("|".join(value.strip().upper() for value in parts if value).encode("utf-8")).hexdigest().upper()
    return "-".join(("TOCR", digest[:8], digest[8:16], digest[16:24], digest[24:32]))


def _canonical_payload(payload: dict[str, object]) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")


def _decode_license(token: str) -> tuple[dict[str, object], bytes]:
    try:
        body, signature = token.strip().split(".", 1)
        payload = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
        return payload, base64.urlsafe_b64decode(signature + "=" * (-len(signature) % 4))
    except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("授权码格式无效") from exc


def _now() -> datetime:
    return datetime.now(timezone.utc)


def verify_license(token: str | None = None, *, update_state: bool = True) -> LicenseStatus:
    if token is None:
        try:
            token = LICENSE_FILE.read_text(encoding="utf-8").strip()
        except OSError:
            return LicenseStatus(False, "尚未激活。请向软件提供方索取授权码。")
    try:
        payload, signature = _decode_license(token)
        public_key = load_pem_public_key(PUBLIC_KEY_FILE.read_bytes())
        if not isinstance(public_key, Ed25519PublicKey):
            raise ValueError("授权公钥类型不正确")
        public_key.verify(signature, _canonical_payload(payload))
    except (OSError, ValueError, InvalidSignature):
        return LicenseStatus(False, "授权码无效或已被篡改。")

    if payload.get("version") != 1 or payload.get("device") != device_code():
        return LicenseStatus(False, "此授权码不属于当前电脑。")
    if payload.get("lifetime") is True:
        expires_at = None
    else:
        try:
            expires_at = datetime.fromisoformat(str(payload["expires_at"]).replace("Z", "+00:00"))
        except (KeyError, ValueError):
            return LicenseStatus(False, "授权码中的有效期无效。")
        if _now() >= expires_at:
            return LicenseStatus(False, "授权已到期，请联系软件提供方续期。", expires_at)

    # Detect simple clock rollback.  This is deliberately a secondary layer;
    # the Ed25519 signature and device binding are the actual trust boundary.
    now = _now()
    try:
        previous = datetime.fromisoformat(json.loads(STATE_FILE.read_text(encoding="utf-8"))["last_seen"])
        if now < previous:
            return LicenseStatus(False, "检测到系统时间被调回，无法验证授权。请校准时间后重试。", expires_at)
    except (OSError, KeyError, ValueError, json.JSONDecodeError):
        pass
    if update_state:
        try:
            STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
            STATE_FILE.write_text(json.dumps({"last_seen": now.isoformat()}), encoding="utf-8")
        except OSError:
            # A read-only application directory must not prevent legitimate use.
            pass
    label = "永久授权" if expires_at is None else f"有效至 {expires_at.astimezone().strftime('%Y-%m-%d %H:%M')}"
    return LicenseStatus(True, label, expires_at)


def save_license(token: str) -> LicenseStatus:
    status = verify_license(token, update_state=False)
    if not status.valid:
        return status
    try:
        LICENSE_FILE.parent.mkdir(parents=True, exist_ok=True)
        LICENSE_FILE.write_text(token.strip(), encoding="utf-8")
    except OSError:
        return LicenseStatus(False, "无法保存授权码；请以可写权限运行软件。")
    return verify_license()
