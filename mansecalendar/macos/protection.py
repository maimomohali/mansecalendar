"""Record protection using Apple CommonCrypto and a per-user Keychain item.

Envelope v1: magic || random IV || AES-256-CBC/PKCS7 ciphertext || HMAC-SHA256.
The MAC binds the version, IV and complete ciphertext to the row's identifier.
"""
from base64 import b64decode, b64encode
import ctypes as ct
from functools import cache
import hmac
from secrets import token_bytes
import sys

from .keychain import load_key as _key


_MAGIC = b"MMAC\x01"
_BLOCK = 16
_TAG = 32


@cache
def _cccrypt():
    if sys.platform != "darwin":
        raise OSError("CommonCrypto unavailable")
    fn = ct.CDLL("/usr/lib/libSystem.B.dylib").CCCrypt
    size, ptr = ct.c_size_t, ct.c_void_p
    fn.argtypes = (ct.c_uint32, ct.c_uint32, ct.c_uint32, ptr, size, ptr,
                   ptr, size, ptr, size, ct.POINTER(size))
    fn.restype = ct.c_int32
    return fn


def _aes(data, key, iv, *, decrypt):
    if len(key) != 32 or len(iv) != _BLOCK or not data:
        raise ValueError("Invalid encryption input")
    output = ct.create_string_buffer(len(data) + _BLOCK)
    count = ct.c_size_t()
    try:
        # kCCDecrypt / kCCEncrypt, kCCAlgorithmAES, kCCOptionPKCS7Padding.
        status = _cccrypt()(int(decrypt), 0, 1, key, len(key), iv, data, len(data),
                           output, len(output), ct.byref(count))
        if status or not 0 < count.value <= len(output):
            raise OSError("Record protection failed")
        return ct.string_at(output, count.value)
    finally:
        ct.memset(output, 0, len(output))


def _tag(mac_key, record_id, envelope):
    context = b"MomoManseCalendar/mac/v3/" + record_id.encode("ascii") + b"\0"
    return hmac.digest(mac_key, context + envelope, "sha256")


def protect(text, record_id, *, create=True):
    if not text:
        raise ValueError("Missing record")
    key = _key(create=create)
    iv = token_bytes(_BLOCK)
    body = _MAGIC + iv + _aes(text.encode("utf-8"), key[:32], iv, decrypt=False)
    return b64encode(body + _tag(key[32:], record_id, body)).decode("ascii")


def batch_reader():
    """One lazy Keychain request per scan, even with one-time access grants."""
    secret = None

    def read_key():
        nonlocal secret
        if secret is None:
            secret = _key(create=False)
        return secret

    def read(payload, record_id):
        return _unprotect(payload, record_id, read_key)

    return read


def unprotect(payload, record_id):
    return _unprotect(payload, record_id, lambda: _key(create=False))


def _unprotect(payload, record_id, read_key):
    blob = b64decode(payload, validate=True)
    start = len(_MAGIC) + _BLOCK
    if (b64encode(blob).decode("ascii") != payload or not blob.startswith(_MAGIC)
            or len(blob) < start + _BLOCK + _TAG or (len(blob) - start - _TAG) % _BLOCK):
        raise ValueError("Invalid protected record")
    key = read_key()
    body, tag = blob[:-_TAG], blob[-_TAG:]
    if not hmac.compare_digest(_tag(key[32:], record_id, body), tag):
        raise ValueError("Record authentication failed")
    return _aes(body[start:], key[:32], body[len(_MAGIC):start], decrypt=True).decode("utf-8")
