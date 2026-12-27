"""Local, opt-in GUI snapshots. Never open a writable database for browsing."""
from contextlib import closing, contextmanager
from datetime import date, datetime
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import sqlite3
import sys
from uuid import uuid4

from . import __version__
from .classification import Symbol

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


def default_path():
    # Bundled modules live in the replaceable _internal directory, not the app root.
    if getattr(sys, "frozen", False):
        folder = Path(sys.executable).resolve().parent
    else:
        folder = Path(__file__).resolve().parent.parent
    return folder / "local_data" / "saju_records.sqlite3"


class Records:
    def __init__(self, path=None):
        self.path = default_path() if path is None else Path(path).absolute()

    @contextmanager
    def connect(self, mode):
        try:
            if mode == "rwc":
                self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            new = mode == "rwc" and not self.path.exists()
            with closing(sqlite3.connect(self.path.as_uri()+"?mode="+mode, uri=True, timeout=2)) as db:
                db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 262144)
                db.execute("PRAGMA trusted_schema=OFF")
                with db:
                    db.execute("BEGIN" if mode == "ro" else "BEGIN IMMEDIATE")
                    if new:
                        db.execute(SCHEMA)
                        db.execute("PRAGMA user_version=1")
                    if (db.execute("PRAGMA user_version").fetchone() != (1,) or
                            db.execute("SELECT sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'").fetchall()
                            != [(SCHEMA,)]):
                        raise RecordError("지원하지 않는 저장 DB 형식입니다. 백업과 앱 버전을 확인하세요.")
                    yield db
        except (OSError, sqlite3.Error):
            raise RecordError("저장 DB를 열거나 처리할 수 없습니다. 권한·잠금·손상 여부를 확인하세요.") from None

    def _read_all(self):
        try:
            self.path.stat()
        except FileNotFoundError:
            return
        except OSError:
            raise RecordError("저장 경로에 접근할 수 없습니다.") from None
        with self.connect("ro") as db:
            for key, raw, digest in db.execute("SELECT id,payload,digest FROM records ORDER BY rowid DESC"):
                yield key, self.checked(key, raw, digest)

    def summaries(self):
        return [(key, data["input"], data["saved"]) for key, data in self._read_all()]

    def duplicates(self, pending):
        target = same_chart_key(pending)
        return [(data["input"]["name"], data["saved"]) for _, data in self._read_all()
                if same_chart_key(data) == target]

    @staticmethod
    def checked(key, raw, digest):
        require(isinstance(key, str) and re.fullmatch("[0-9a-f]{32}", key) and isinstance(raw, str))
        require(sha256((key + raw).encode()).hexdigest() == digest)
        return decode(raw)

    def get(self, key):
        with self.connect("ro") as db:
            row = db.execute("SELECT payload,digest FROM records WHERE id=?", (key,)).fetchone()
            if not row:
                raise RecordError("기록이 없습니다. 목록을 새로 열어 주세요.")
            return self.checked(key, *row)

    def save(self, data):
        key = uuid4().hex
        raw = json.dumps(dict(data, saved=datetime.now().astimezone().isoformat(timespec="seconds")),
                         ensure_ascii=False, allow_nan=False)
        decode(raw)
        digest = sha256((key + raw).encode()).hexdigest()
        with self.connect("rwc") as db:
            db.execute("INSERT INTO records VALUES (?,?,?)", (key, raw, digest))
        return key

    def delete(self, key):
        with self.connect("rw") as db:
            if db.execute("DELETE FROM records WHERE id=?", (key,)).rowcount != 1:
                raise RecordError("삭제할 기록이 없습니다.")
