"""Isolated macOS test keychains. No default/search-list setters or shell secrets."""
from contextlib import contextmanager
import ctypes as ct
import os
from pathlib import Path
from secrets import token_hex
import sys
from tempfile import TemporaryDirectory
from threading import RLock
from unittest.mock import patch

from mansecalendar.macos import keychain


# Fixture patches are process-wide so GUI worker threads see only this keychain.
# Serialize competing fixtures and allow a nested one for lost-key tests.
_fixtures = RLock()


@contextmanager
def _isolated(ref):
    with _fixtures, patch.object(keychain, "_user_keychain", lambda stack: ref.value), \
            patch.object(keychain, "_SERVICE", b"com.example.synthetic-mansecalendar-test"):
        yield


@contextmanager
def temporary_keychain():
    """Use a disposable non-login keychain on Mac, no changes on Windows."""
    if sys.platform != "darwin":
        yield None
        return
    cf, sec = keychain._frameworks()
    ref = ct.c_void_p()
    create = keychain._bind(sec, "SecKeychainCreate", ct.c_int32, ct.c_char_p, ct.c_uint32,
                            ct.c_void_p, ct.c_uint8, ct.c_void_p, ct.POINTER(ct.c_void_p))
    delete = keychain._bind(sec, "SecKeychainDelete", ct.c_int32, ct.c_void_p)
    with TemporaryDirectory() as folder:
        path = Path(folder) / "synthetic.keychain"
        password = token_hex(32).encode("ascii")
        if create(os.fsencode(path), len(password), password, False, None, ct.byref(ref)) or not ref:
            raise RuntimeError("Temporary Keychain creation failed")
        try:
            unlock = keychain._bind(sec, "SecKeychainUnlock", ct.c_int32, ct.c_void_p,
                                    ct.c_uint32, ct.c_void_p, ct.c_uint8)
            if unlock(ref, len(password), password, False):
                raise RuntimeError("Temporary Keychain unlock failed")
            with _isolated(ref):
                yield path
        finally:
            try:
                if delete(ref):
                    raise RuntimeError("Temporary Keychain cleanup failed")
            finally:
                cf.CFRelease(ref)


@contextmanager
def reopen_keychain(path):
    """Reopen only the disposable file for a second Python process."""
    if sys.platform != "darwin" or path.name != "synthetic.keychain":
        raise RuntimeError("Expected a temporary Mac keychain")
    cf, sec = keychain._frameworks()
    ref = ct.c_void_p()
    open_keychain = keychain._bind(sec, "SecKeychainOpen", ct.c_int32,
                                  ct.c_char_p, ct.POINTER(ct.c_void_p))
    if open_keychain(os.fsencode(path), ct.byref(ref)) or not ref:
        raise RuntimeError("Temporary Keychain reopen failed")
    try:
        with _isolated(ref):
            yield
    finally:
        cf.CFRelease(ref)
