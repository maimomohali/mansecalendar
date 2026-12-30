"""Local, opt-in GUI snapshots. Never open a writable database for browsing."""
from contextlib import closing, contextmanager
import ctypes
from datetime import date, datetime
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import sqlite3
import sys
from tempfile import TemporaryDirectory
from uuid import UUID, uuid4

from . import __version__
from .classification import Symbol

MACOS = sys.platform == "darwin"
if MACOS:
    from .macos import paths, protection
else:
    from . import windows_protection as protection

STATUS = {"matched": "날짜·일진 일치", "not_requested": "미검증 (비교 안 함)",
          "mismatch": "불일치", "expired": "미검증 (인증키 만료)",
          "no_key": "미검증 (인증키 없음)", "error": "미검증 (오류)"}
SCHEMA = "CREATE TABLE records (id TEXT PRIMARY KEY NOT NULL, payload TEXT NOT NULL, digest TEXT NOT NULL)"
FIELDS = """schema_version calculation_rule_version civil_birth true_solar_time mean_solar_time
longitude_clock_correction_minutes total_clock_correction_minutes utc_offset_minutes dst_minutes
equation_of_time_minutes longitude_east latitude_north pillars daewoon warnings""".split()
PILLAR = ("hanja", "korean", "stem_index", "branch_index")
PERIOD = (*PILLAR, "index", "start_age_years", "start_age_months_floor", "start_civil_approx")


class RecordError(Exception):
    pass


def select(data, keys):
    return {k: data[k] for k in keys}


def snapshot(inputs, result, charts):
    # Explicit selection excludes request URLs, keys and provider payloads.
    r = select(result, FIELDS)
    r["kasi_verification"] = select(result["kasi_verification"], ["status"])
    if "place" in result:
        r["place"] = select(result["place"], ["id", "name", "longitude", "latitude"])
    r["pillars"] = {key: select(r["pillars"][key], PILLAR) for key in ("hour", "day", "month", "year")}
    d = r["daewoon"]
    r["daewoon"] = dict(select(d, ["direction", "start_age_years", "rule", "reference_term", "reference_term_utc"]),
                        periods=[select(p, PERIOD) for p in d["periods"]])
    return {"app": __version__, "input": select(inputs, ("name", "date", "time", "cal", "leap",
            "sex", "fold", "address")), "result": r,
            "charts": [[[vars(v) if isinstance(v, Symbol) else v for v in row]
                        for row in chart] for chart in charts]}


def require(condition):
    if not condition:
        raise RecordError("저장된 명식 형식이나 값이 올바르지 않습니다.")


def decode(payload):
    try:
        require(isinstance(payload, str) and len(payload) <= 65536)
        data = json.loads(payload)
        info, r = data["input"], data["result"]
        require(set(info) == {"name", "date", "time", "cal", "leap", "sex", "fold", "address"})
        require(re.fullmatch(r"[0-9]+[.][0-9]+[.][0-9]+", data["app"]) and r["schema_version"] == "1.0"
                and r["calculation_rule_version"] == "true_solar_zi23_v1")
        datetime.fromisoformat(data["saved"])
        for key in ("civil_birth", "true_solar_time", "mean_solar_time"):
            datetime.fromisoformat(r[key])
        require(all(isinstance(v, str) and v.isprintable() and len(v) <= 120 for v in info.values()))
        require(1 <= len(info["name"].strip()) <= 40 and info["sex"] in ("남", "여"))
        require((info["cal"], info["leap"]) in (("양력", ""), ("음력", "평달"), ("음력", "윤달")))
        require(re.fullmatch(r"[0-9]{4}(?:[0-9]{4}|-[0-9]{2}-[0-9]{2})", info["date"]))
        require(re.fullmatch(r"(?:[01][0-9]|2[0-3])[0-5][0-9]", info["time"]))
        require(r["kasi_verification"]["status"] in STATUS and len(r["daewoon"]["periods"]) == 12)
        require(r["daewoon"]["direction"] in ("forward", "reverse"))
        require(set(r["pillars"]) == {"hour", "day", "month", "year"})
        require(all(k in r for k in FIELDS))
        require(info["fold"] in ("", "첫째", "둘째"))
        require(isinstance(r["warnings"], list) and all(isinstance(w, str) for w in r["warnings"]))
        for field in FIELDS:
            if field.endswith("_minutes") or field == "longitude_east":
                require(type(r[field]) in (float, int) and math.isfinite(r[field]))
        require(124 <= r["longitude_east"] <= 132)
        require(r["latitude_north"] is None or 33 <= r["latitude_north"] <= 39)
        if info["address"]:
            require(isinstance(r["place"]["name"], str))
        for pillar in (*r["pillars"].values(), *r["daewoon"]["periods"]):
            require(isinstance(pillar["hanja"], str) and len(pillar["hanja"]) == 2)
            require(0 <= pillar["stem_index"] < 10 and 0 <= pillar["branch_index"] < 12)
        for i, period in enumerate(r["daewoon"]["periods"], 1):
            require(period["index"] == i and all(k in period for k in PERIOD))
            date.fromisoformat(period["start_civil_approx"])
        require(len(data["charts"]) == 2)
        for rows, height, width in zip(data["charts"], (9, 7), (5, 13)):
            require(len(rows) == height)
            for i, row in enumerate(rows):
                require(len(row) == width)
                for j, value in enumerate(row):
                    if i in (2, 3) and j:
                        sym = Symbol(**value)
                        require(sym.element in ("목", "화", "토", "금", "수")
                                and len(sym.reading) == len(sym.hanja) == 1)
                        row[j] = sym
                    else:
                        require(isinstance(value, str) and len(value) <= 32)
        return data
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, RecursionError, OverflowError):
        raise RecordError("저장된 명식이 손상되었거나 지원하지 않는 버전입니다.") from None


def same_chart_key(data):
    """Compare calculation inputs and outcomes, never infer personal identity."""
    r = data["result"]
    luck = r["daewoon"]
    return (
        datetime.fromisoformat(r["civil_birth"]), r["utc_offset_minutes"],
        data["input"]["sex"], r["longitude_east"], r["latitude_north"],
        r["calculation_rule_version"],
        tuple(r["pillars"][k]["hanja"] for k in ("hour", "day", "month", "year")),
        luck["direction"],
        tuple((p["hanja"], p["start_civil_approx"], p["start_age_months_floor"])
              for p in luck["periods"]),
    )


def _package_local_state():
    """Return None only for an explicitly unpackaged Windows process."""
    query = ctypes.WinDLL("kernel32").GetCurrentPackageFamilyName
    query.argtypes = (ctypes.POINTER(ctypes.c_uint32), ctypes.c_wchar_p)
    query.restype = ctypes.c_long
    family = ctypes.create_unicode_buffer(65)  # PACKAGE_FAMILY_NAME_MAX_LENGTH + NUL
    size = ctypes.c_uint32(len(family))
    status = query(ctypes.byref(size), family)
    if status == 15700:  # APPMODEL_ERROR_NO_PACKAGE
        return None
    if status != 0 or not re.fullmatch(r"[A-Za-z0-9.-]{3,50}_[A-Za-z0-9]{13}", family.value):
        raise OSError("Package identity unavailable")

    # Resolve real per-user LocalAppData, not a redirected cache or an environment
    # variable. The package family remains stable across version updates.
    folder_id = ctypes.create_string_buffer(UUID("F1B32785-6FBA-4FCF-9D55-7B8E7F157091").bytes_le, 16)
    lookup = ctypes.WinDLL("shell32").SHGetKnownFolderPath
    lookup.argtypes = (ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p,
                       ctypes.POINTER(ctypes.c_wchar_p))
    lookup.restype = ctypes.c_long
    free = ctypes.WinDLL("ole32").CoTaskMemFree
    free.argtypes = (ctypes.c_void_p,)
    free.restype = None
    output = ctypes.c_wchar_p()
    try:
        status = lookup(folder_id, 0x00010000, None, ctypes.byref(output))  # KF_FLAG_NO_PACKAGE_REDIRECTION
        if status != 0 or not output.value or not Path(output.value).is_absolute():
            raise OSError("Local application data unavailable")
        return Path(output.value) / "Packages" / family.value / "LocalState"
    finally:
        free(output)


class Records:
    def __init__(self, path=None):
        self.msix = False
        self.frozen = getattr(sys, "frozen", False)
        if path is not None:
            self._path = Path(path).absolute()
            return
        try:
            if MACOS:
                folder = paths.app_support()
            elif self.frozen:
                folder = _package_local_state()
                self.msix = folder is not None
                if folder is None:
                    folder = Path(sys.executable).resolve().parent
            else:
                folder = Path(__file__).resolve().parent.parent
            self._path = folder / "local_data" / "saju_records.sqlite3"
        except (AttributeError, OSError, RuntimeError, ValueError, ctypes.ArgumentError):
            # Keep anonymous calculation available without trying another database.
            self.msix = None
            self._path = None

    @property
    def path(self):
        if self._path is None:
            raise RecordError("저장 위치를 확인할 수 없습니다. 앱을 다시 시작해 주세요.")
        if MACOS:
            try:
                paths.check_store(self._path)
            except OSError:
                raise RecordError("Mac의 저장 경로를 확인하세요.") from None
        return self._path

    def _exists(self):
        try:
            self.path.stat()
            return True
        except FileNotFoundError:
            return False
        except OSError:
            raise RecordError("저장 경로에 접근할 수 없습니다.") from None

    def needs_first_save_notice(self):
        # Schema creation and the first insert commit together. A valid DB
        # survives deleting the last row. Never repair or replace a bad file.
        return not self._exists()

    @staticmethod
    def _legacy(db):
        return db.execute("PRAGMA user_version").fetchone() == (1,)

    def is_legacy(self):
        """Inspect the database without creating it or starting a conversion."""
        if not self._exists():
            return False
        with self.connect("ro") as db:
            return self._legacy(db)

    @contextmanager
    def connect(self, mode):
        try:
            if mode not in ("ro", "rw", "rwc"):
                raise RecordError("지원하지 않는 저장 방식입니다.")
            if mode != "ro" and self.is_legacy():
                raise RecordError("기존 평문 기록을 암호화한 뒤 저장하거나 삭제할 수 있습니다.")
            if mode == "rwc":
                self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            new = mode == "rwc" and not self.path.exists()
            with closing(sqlite3.connect(self.path.as_uri()+"?mode="+mode, uri=True, timeout=2)) as db:
                db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 262144)
                db.execute("PRAGMA trusted_schema=OFF")
                with db:
                    db.execute("BEGIN" if mode == "ro" else "BEGIN IMMEDIATE")
                    if mode != "ro":
                        require(db.execute("PRAGMA secure_delete=ON").fetchone() == (1,))
                    if new:
                        db.execute(SCHEMA)
                        db.execute("PRAGMA user_version=3" if MACOS else "PRAGMA user_version=2")
                    # A Mac store cannot accept Windows snapshots, even when the table is empty.
                    current = (3,) if MACOS else (2,)
                    allow_legacy = not MACOS and mode == "ro" and self.msix is False
                    version = db.execute("PRAGMA user_version").fetchone()
                    if ((version != current and not (version == (1,) and allow_legacy)) or
                            db.execute("SELECT sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'").fetchall()
                            != [(SCHEMA,)]):
                        raise RecordError("지원하지 않는 저장 DB 형식입니다. 백업과 앱 버전을 확인하세요.")
                    if not new and mode != "ro":
                        # Refuse to modify a mixed, damaged or inaccessible store.
                        self._validate_rows(db)
                    yield db
        except (OSError, sqlite3.Error):
            raise RecordError("저장 DB를 열거나 처리할 수 없습니다. 권한·잠금·손상 여부를 확인하세요.") from None

    def _validate_rows(self, db):
        reader = protection.batch_reader() if MACOS else None
        for row in db.execute("SELECT id,payload,digest FROM records"):
            self.checked(*row, reader=reader)

    def _read_all(self):
        if not self._exists():
            return
        with self.connect("ro") as db:
            legacy = self._legacy(db)
            reader = protection.batch_reader() if MACOS else None
            for key, raw, digest in db.execute("SELECT id,payload,digest FROM records ORDER BY rowid DESC"):
                yield key, self.checked(key, raw, digest, legacy=legacy, reader=reader)

    def summaries(self):
        return [(key, data["input"], data["saved"]) for key, data in self._read_all()]

    def duplicates(self, pending):
        target = same_chart_key(pending)
        return [(data["input"]["name"], data["saved"]) for _, data in self._read_all()
                if same_chart_key(data) == target]

    def checked(self, key, raw, digest, *, legacy=False, reader=None):
        require(isinstance(key, str) and re.fullmatch("[0-9a-f]{32}", key) and isinstance(raw, str))
        require(sha256((key + raw).encode()).hexdigest() == digest)
        if not legacy:
            try:
                raw = (reader or protection.unprotect)(raw, key)
            except Exception:
                account = "Mac 로그인 계정·키체인" if MACOS else "Windows 계정"
                raise RecordError(f"명식을 복호화할 수 없습니다. {account}과 기록 상태를 확인하세요.") from None
        return decode(raw)

    def get(self, key):
        with self.connect("ro") as db:
            row = db.execute("SELECT payload,digest FROM records WHERE id=?", (key,)).fetchone()
            if not row:
                raise RecordError("기록이 없습니다. 목록을 새로 열어 주세요.")
            return self.checked(key, *row, legacy=self._legacy(db))

    def _protected_row(self, key, raw, *, allow_create=False):
        try:
            if MACOS:
                # Never create a replacement key for an existing database.
                payload = protection.protect(raw, key, create=allow_create and not self._exists())
            else:
                payload = protection.protect(raw, key)
            if not payload or protection.unprotect(payload, key) != raw:
                raise ValueError("Protection verification failed")
        except Exception:
            raise RecordError("명식을 암호화할 수 없어 저장하지 않았습니다.") from None
        return key, payload, sha256((key + payload).encode()).hexdigest()

    def save(self, data, *, allow_create=True):
        key = uuid4().hex
        raw = json.dumps(dict(data, saved=datetime.now().astimezone().isoformat(timespec="seconds")),
                         ensure_ascii=False, allow_nan=False)
        decode(raw)
        row = self._protected_row(key, raw, allow_create=allow_create)
        # Don't silently create a new store if an existing one disappeared
        # while a duplicate confirmation was open.
        with self.connect("rwc" if allow_create else "rw") as db:
            db.execute("INSERT INTO records VALUES (?,?,?)", row)
        return key

    def delete(self, key):
        with self.connect("rw") as db:
            if db.execute("DELETE FROM records WHERE id=?", (key,)).rowcount != 1:
                raise RecordError("삭제할 기록이 없습니다.")

    def _source_stamp(self):
        # A pending journal or another writer must never be carried over to the new DB.
        path = self.path
        if path.is_symlink() or any(path.with_name(path.name + suffix).exists()
                                    for suffix in ("-journal", "-wal", "-shm")):
            raise RecordError("다른 창을 모두 닫고 기록 상태를 확인한 뒤 다시 시도하세요.")
        stat = path.stat()
        return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns

    def migrate_legacy(self):
        """Only the GUI's explicit confirmation may start this operation."""
        if MACOS or self.msix is not False or not self.is_legacy():
            raise RecordError("암호화할 기존 평문 기록을 확인할 수 없습니다.")
        try:
            stamp = self._source_stamp()
            # The source stays read-only. Neither the temporary database nor its
            # SQLite rollback journal ever receives a plaintext record.
            with TemporaryDirectory(dir=self.path.parent, prefix=".convert-", ignore_cleanup_errors=True) as tmp:
                target = Records(Path(tmp) / self.path.name)
                with self.connect("ro") as source:
                    require(self._legacy(source))
                    require(source.execute("PRAGMA journal_mode").fetchone() == ("delete",))
                    require(source.execute("PRAGMA quick_check").fetchall() == [("ok",)])
                    total = self._convert_rows(source, target)
                # Windows requires both databases to be closed before replacement.
                if stamp != self._source_stamp():
                    raise RecordError("변환 중 원본이 변경되었습니다. 기록을 다시 확인하세요.")
                target.path.replace(self.path)
                return total
        except OSError:
            raise RecordError("암호화한 기록으로 교체할 수 없습니다. 권한과 사용 중인 창을 확인하세요.") from None

    def _convert_rows(self, source, target):
        query = "SELECT rowid,id,payload,digest FROM records ORDER BY rowid"
        count = 0
        with target.connect("rwc") as db:
            for rowid, key, raw, digest in source.execute(query):
                self.checked(key, raw, digest, legacy=True)
                db.execute("INSERT INTO records(rowid,id,payload,digest) VALUES (?,?,?,?)",
                           (rowid, *self._protected_row(key, raw)))
                count += 1
        # Reopen after commit, decrypt from disk and compare every snapshot and its order.
        with target.connect("ro") as db:
            require(not target._legacy(db))
            require(db.execute("PRAGMA quick_check").fetchall() == [("ok",)])
            require(db.execute("SELECT count(*) FROM records").fetchone() == (count,))
            for old, new in zip(source.execute(query), db.execute(query)):
                require(old[:2] == new[:2])
                require(self.checked(*old[1:], legacy=True) == target.checked(*new[1:]))
        return count
