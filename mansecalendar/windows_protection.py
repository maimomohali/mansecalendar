'''Protect a complete snapshot with Windows DPAPI for the current user.'''
from base64 import b64decode, b64encode
import ctypes

CRYPTPROTECT_UI_FORBIDDEN = 0x01


class _Blob(ctypes.Structure):
    _fields_ = [("size", ctypes.c_uint32), ("data", ctypes.c_void_p)]


def _transform(data, record_id, *, decrypt):
    if not data:
        raise ValueError("Missing data")
    crypt = ctypes.WinDLL("crypt32")
    operation = crypt.CryptUnprotectData if decrypt else crypt.CryptProtectData
    operation.argtypes = (ctypes.POINTER(_Blob), ctypes.c_void_p, ctypes.POINTER(_Blob),
                          ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(_Blob))
    operation.restype = ctypes.c_int
    free = ctypes.WinDLL("kernel32").LocalFree
    free.argtypes = (ctypes.c_void_p,)
    free.restype = ctypes.c_void_p

    # Bind the protected bytes to this row. The ID is context, not a secret.
    context = b"MomoManseCalendar/v2/" + record_id.encode("ascii")
    extra = ctypes.create_string_buffer(context)
    entropy = _Blob(len(context), ctypes.addressof(extra))
    buffer = ctypes.create_string_buffer(data)
    source = _Blob(len(data), ctypes.addressof(buffer))
    result = _Blob()
    try:
        ok = operation(ctypes.byref(source), None, ctypes.byref(entropy), None, None,
                       CRYPTPROTECT_UI_FORBIDDEN, ctypes.byref(result))
        if not ok or not result.data or not result.size:
            raise OSError("Windows data protection failed")
        return ctypes.string_at(result.data, result.size)
    finally:
        ctypes.memset(source.data, 0, source.size)
        if result.data:
            ctypes.memset(result.data, 0, result.size)
            free(result.data)


def protect(text, record_id):
    encrypted = _transform(text.encode("utf-8"), record_id, decrypt=False)
    return b64encode(encrypted).decode("ascii")


def unprotect(payload, record_id):
    encrypted = b64decode(payload, validate=True)
    if b64encode(encrypted).decode("ascii") != payload:
        raise ValueError("Invalid record encoding")
    return _transform(encrypted, record_id, decrypt=True).decode("utf-8")
