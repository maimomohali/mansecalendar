"""Exercise a real DPAPI record across an installed MSI upgrade on a disposable CI host."""
import argparse
import os
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("create", "verify"))
    parser.add_argument("source", type=Path)
    parser.add_argument("database", type=Path)
    args = parser.parse_args()
    if (sys.platform != "win32" or os.environ.get("GITHUB_ACTIONS") != "true"
            or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted"):
        raise SystemExit("Disposable GitHub-hosted Windows runner required")
    expected = Path(os.environ["LOCALAPPDATA"]) / "Programs" / "MomoManseCalendar" / "local_data" / "saju_records.sqlite3"
    if args.database.resolve() != expected.resolve() or args.database.is_symlink():
        raise SystemExit("Unexpected upgrade test record path")
    sys.path.insert(0, str(args.source.resolve()))
    from mansecalendar import __version__, records
    from mansecalendar.engine import calculate, from_input
    from mansecalendar.classification import tables
    store = records.Records(args.database)
    sample = dict(name="합성 보안 업그레이드", date="20260101", time="2336", cal="양력", leap="",
                  sex="남", fold="", address="")
    if args.action == "create":
        assert __version__ == "0.5.1" and not args.database.exists()
        result = calculate(from_input(sample["date"], sample["time"]), "male", 127.0)
        result["kasi_verification"] = {"status": "not_requested"}
        store.save(records.snapshot(sample, result, tables(result)))
        assert sample["name"].encode("utf-8") not in args.database.read_bytes()
    else:
        assert __version__ == "0.5.2"
        assert not store.is_legacy()
        rows = store.summaries()
        assert len(rows) == 1 and rows[0][1] == sample
        data = store.get(rows[0][0])
        assert data["app"] == "0.5.1" and data["result"]["pillars"]["day"]["hanja"] == "丙子"
        assert data["result"]["pillars"]["hour"]["hanja"] == "戊子"
        print("v0.5.1 encrypted synthetic record opened by v0.5.2 runtime.")


if __name__ == "__main__":
    main()
