"""The key store's file (data/secrets.json) encrypted at rest.

API keys and sign-in tokens (Google, GitHub, MCP OAuth...) used to sit in data/secrets.json as plain JSON: anyone or
any program that could read the file had them. Now the file holds only ciphertext:

- Windows: the whole JSON is sealed with DPAPI (CryptProtectData, current user). Only the same Windows account on the
  same computer can open it; no key file, no extra package.
- macOS / Linux: Fernet (cryptography) with a random key kept in the system key store (macOS Keychain, Linux Secret
  Service) through keyring. Where there is no key store (a headless Linux box), the file stays plain JSON with
  owner-only permissions (0600), the best that machine offers.

A plain file from an older version is read as it is and sealed on the next write. A sealed file that cannot be opened
(another Windows account, a lost key) is never overwritten: it is moved aside (secrets.unreadable-<time>.json) and the
app starts with an empty store, so the user re-enters keys instead of losing the file silently."""
from __future__ import annotations

import base64
import hashlib
import json
import logging
import os
import sys
import time
from pathlib import Path

log = logging.getLogger(__name__)
_ENTROPY = b"AI IQ 300 secrets v1"
_SERVICE = "AI IQ 300"


class Unreadable(Exception):
    """The file is sealed but this user / computer cannot open it."""


# ------------------------------------------------------------------------------------------------ Windows DPAPI
if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    class _Blob(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    _crypt32 = ctypes.windll.crypt32
    _kernel32 = ctypes.windll.kernel32
    _UI_FORBIDDEN = 0x1

    def _blob(data: bytes) -> tuple[_Blob, ctypes.Array]:
        buf = ctypes.create_string_buffer(data, len(data))
        return _Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), buf

    def _dpapi(data: bytes, protect: bool) -> bytes:
        src, _keep = _blob(data)
        ent, _keep2 = _blob(_ENTROPY)
        out = _Blob()
        fn = _crypt32.CryptProtectData if protect else _crypt32.CryptUnprotectData
        if not fn(ctypes.byref(src), None, ctypes.byref(ent), None, None, _UI_FORBIDDEN, ctypes.byref(out)):
            raise Unreadable(f"DPAPI error {ctypes.GetLastError()}")
        try:
            return ctypes.string_at(out.pbData, out.cbData)
        finally:
            _kernel32.LocalFree(out.pbData)


# ------------------------------------------------------------------------------------------ macOS / Linux keyring
def _fernet(data_dir: Path, create: bool):
    """A Fernet with this data folder's key from the system key store; None when there is no usable key store."""
    try:
        import keyring
        from cryptography.fernet import Fernet
    except Exception:  # noqa: BLE001 - keyring / cryptography not installed
        return None
    user = "secrets-" + hashlib.sha256(str(data_dir.resolve()).encode()).hexdigest()[:16]
    try:
        key = keyring.get_password(_SERVICE, user)
        if not key and create:
            key = Fernet.generate_key().decode()
            keyring.set_password(_SERVICE, user, key)
            if keyring.get_password(_SERVICE, user) != key:  # a fail-silent backend
                return None
    except Exception as e:  # noqa: BLE001 - no backend (headless Linux), locked keychain
        log.info("secret store: no system key store (%s)", e)
        return None
    return Fernet(key.encode()) if key else None


# ------------------------------------------------------------------------------------------------------ the file
def method() -> str:
    """How this computer seals the file: dpapi | keyring | plain (shown in Settings / the privacy docs)."""
    return "dpapi" if sys.platform == "win32" else "keyring"


def open_text(text: str, data_dir: Path) -> dict:
    """The secrets in the file's text (sealed or an older plain file)."""
    obj = json.loads(text) if text.strip() else {}
    if not isinstance(obj, dict):
        return {}
    kind = obj.get("_enc")
    if not kind:
        return obj  # plain JSON (older version, or no key store on this machine)
    raw = base64.b64decode(obj.get("data") or "")
    if kind == "dpapi-v1":
        if sys.platform != "win32":
            raise Unreadable("sealed with Windows DPAPI")
        plain = _dpapi(raw, protect=False)
    elif kind == "fernet-v1":
        f = _fernet(data_dir, create=False)
        if f is None:
            raise Unreadable("the key is not in this computer's key store")
        try:
            plain = f.decrypt(raw)
        except Exception as e:  # noqa: BLE001 - InvalidToken
            raise Unreadable(str(e)) from e
    else:
        raise Unreadable(f"unknown format {kind!r}")
    out = json.loads(plain.decode("utf-8"))
    return out if isinstance(out, dict) else {}


def seal_text(secrets: dict, data_dir: Path) -> tuple[str, bool]:
    """The file's text for these secrets and whether it is encrypted."""
    plain = json.dumps(secrets, indent=2).encode("utf-8")
    if not secrets:
        return "{}", False
    try:
        if sys.platform == "win32":
            return json.dumps({"_enc": "dpapi-v1", "data": base64.b64encode(_dpapi(plain, protect=True)).decode()}), True
        f = _fernet(data_dir, create=True)
        if f is not None:
            return json.dumps({"_enc": "fernet-v1", "data": base64.b64encode(f.encrypt(plain)).decode()}), True
    except Exception as e:  # noqa: BLE001 - never lose a key because sealing failed
        log.warning("secret store: could not encrypt (%s); writing owner-only plain JSON", e)
    return plain.decode("utf-8"), False


def owner_only(path: Path) -> None:
    """0600 where the OS has it (Windows: the per-user data folder already limits access)."""
    if os.name != "nt":
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass


def set_aside(path: Path, why: str) -> Path | None:
    """Moves a file that cannot be opened out of the way, so the next write does not replace it."""
    dst = path.with_name(f"secrets.unreadable-{time.strftime('%Y%m%d-%H%M%S')}.json")
    try:
        os.replace(path, dst)
        log.warning("secret store: %s could not be opened (%s); kept as %s", path.name, why, dst.name)
        return dst
    except OSError:
        return None
