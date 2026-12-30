"""macOS Keychain access for locally built apps and Python without provisioning.

Use SecItem in a single file-based keychain (Apple TN3137). Do not search
other keychains, request iCloud sync, update an item, or cache key bytes.
"""
from contextlib import ExitStack
import ctypes as ct
from functools import cache
from secrets import token_bytes
import sys


_SERVICE = b"com.github.maimomohali.mansecalendar.records"
_ACCOUNT = b"local-records-v1"
_KEY_SIZE = 64
_NOT_FOUND = -25300
_DUPLICATE = -25299
_REF = ct.c_void_p


def _bind(lib, name, result, *args):
    fn = getattr(lib, name)
    fn.argtypes, fn.restype = args, result
    return fn


@cache
def _frameworks():
    if sys.platform != "darwin":
        raise OSError("macOS Keychain unavailable")
    cf = ct.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
    sec = ct.CDLL("/System/Library/Frameworks/Security.framework/Security")
    index = ct.c_long
    _bind(cf, "CFRelease", None, _REF)
    _bind(cf, "CFGetTypeID", ct.c_ulong, _REF)
    _bind(cf, "CFDataGetTypeID", ct.c_ulong)
    _bind(cf, "CFDataGetLength", index, _REF)
    _bind(cf, "CFDataGetBytePtr", _REF, _REF)
    _bind(cf, "CFDataCreate", _REF, _REF, _REF, index)
    _bind(cf, "CFStringCreateWithCString", _REF, _REF, ct.c_char_p, ct.c_uint32)
    _bind(cf, "CFArrayCreate", _REF, _REF, ct.POINTER(_REF), index, _REF)
    _bind(cf, "CFDictionaryCreate", _REF, _REF, ct.POINTER(_REF), ct.POINTER(_REF),
          index, _REF, _REF)
    _bind(sec, "SecKeychainCopyDomainDefault", ct.c_int32, ct.c_int, ct.POINTER(_REF))
    _bind(sec, "SecItemCopyMatching", ct.c_int32, _REF, ct.POINTER(_REF))
    _bind(sec, "SecItemAdd", ct.c_int32, _REF, ct.POINTER(_REF))
    return cf, sec


def _user_keychain(stack):
    cf, sec = _frameworks()
    ref = _REF()
    # kSecPreferencesDomainUser, never the daemon or system domain.
    if sec.SecKeychainCopyDomainDefault(0, ct.byref(ref)) or not ref.value:
        raise OSError("User Keychain unavailable")
    stack.callback(cf.CFRelease, ref)
    return ref.value


def load_key(*, create):
    """Create a secret only for a new store with no existing Keychain item."""
    cf, sec = _frameworks()
    with ExitStack() as stack:
        def own(ref):
            if not ref:
                raise OSError("Keychain allocation failed")
            stack.callback(cf.CFRelease, ref)
            return ref

        def constant(name):
            return _REF.in_dll(sec, name).value

        def callbacks(name):
            # These CF globals are structs, unlike the exported string pointers.
            return ct.addressof(ct.c_byte.in_dll(cf, name))

        def query(**attributes):
            fields = dict(common, **attributes)
            array = _REF * len(fields)
            keys = array(*(constant(name) for name in fields))
            values = array(*fields.values())
            return own(cf.CFDictionaryCreate(None, keys, values, len(fields),
                                             callbacks("kCFTypeDictionaryKeyCallBacks"),
                                             callbacks("kCFTypeDictionaryValueCallBacks")))

        keychain = _user_keychain(stack)
        if not keychain:
            raise OSError("Missing Keychain")
        utf8 = 0x08000100
        common = dict(kSecClass=constant("kSecClassGenericPassword"),
                      kSecAttrService=own(cf.CFStringCreateWithCString(None, _SERVICE, utf8)),
                      kSecAttrAccount=own(cf.CFStringCreateWithCString(None, _ACCOUNT, utf8)))
        scope = own(cf.CFArrayCreate(None, (_REF * 1)(keychain), 1,
                                     callbacks("kCFTypeArrayCallBacks")))
        read = query(kSecMatchSearchList=scope, kSecReturnData=_REF.in_dll(cf, "kCFBooleanTrue").value)
        result = _REF()
        status = sec.SecItemCopyMatching(read, ct.byref(result))
        if status == _NOT_FOUND and create:
            secret = own(cf.CFDataCreate(None, token_bytes(_KEY_SIZE), _KEY_SIZE))
            write = query(kSecUseKeychain=keychain, kSecValueData=secret)
            # A simultaneous first save may have just won. In both cases,
            # read the actual persisted value and never replace another key.
            if sec.SecItemAdd(write, None) not in (0, _DUPLICATE):
                raise OSError("Keychain write failed")
            status = sec.SecItemCopyMatching(read, ct.byref(result))
        if status:
            raise OSError("Keychain read failed")
        data = own(result.value)
        if cf.CFGetTypeID(data) != cf.CFDataGetTypeID() or cf.CFDataGetLength(data) != _KEY_SIZE:
            raise OSError("Invalid Keychain entry")
        address = cf.CFDataGetBytePtr(data)
        if not address:
            raise OSError("Empty Keychain entry")
        return ct.string_at(address, _KEY_SIZE)
