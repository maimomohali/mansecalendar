"""Inspect real request construction, replacing only HTTPS transport with local XML."""
from contextlib import closing
from email.message import Message
from io import BytesIO
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import parse_qsl, urlsplit, quote_plus
from uuid import uuid4
from urllib.response import addinfourl

from mansecalendar.classification import tables
from mansecalendar.records import protection
from mansecalendar.engine import calculate, from_input
from mansecalendar.places import resolve
from mansecalendar.records import Records, snapshot
from mansecalendar.verification import KEY_NAME, URL, verify




def response(req, redirect=False):
    headers = Message()
    if redirect:
        headers["Location"] = "https://example.invalid/forbidden"
        body = b""
    else:
        day = int(dict(parse_qsl(urlsplit(req.full_url).query))["solDay"])
        name = {1: "甲子", 2: "乙丑"}[day]
        body = (f"<response><resultCode>00</resultCode><item><solYear>2024</solYear>"
                f"<solMonth>1</solMonth><solDay>{day}</solDay><lunYear>2023</lunYear>"
                f"<lunMonth>11</lunMonth><lunDay>{19+day}</lunDay>"
                f"<lunLeapmonth>평</lunLeapmonth><lunIljin>{name}</lunIljin></item></response>").encode()
    reply = addinfourl(BytesIO(body), headers, req.full_url, 302 if redirect else 200)
    reply.msg = "Found" if redirect else "OK"
    return reply


class Privacy(unittest.TestCase):
    def setUp(self):
        if sys.platform == "darwin":
            from tests.mac_keychain import temporary_keychain
            self.enterContext(temporary_keychain())
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.enterContext(patch("mansecalendar.verification.documents", return_value=self.folder))
        self.enterContext(patch("urllib.request.getproxies", return_value={}))
        self.http = self.enterContext(patch("urllib.request.HTTPSHandler.https_open", side_effect=response))
        self.enterContext(patch("socket.socket", side_effect=AssertionError("Unexpected socket")))
        self.location = resolve("경기도 화성시 향남읍")

    def test_portal_allowlist_and_database(self):
        store = Records(self.folder / "local_data" / "saju_records.sqlite3")
        markers = []
        for custom, time, days in ((False, "1200", ["01"]), (True, "2340", ["01", "02"])):
            path = self.folder / ("session-private.fixture" if custom else KEY_NAME)
            token = "synthetic+" + uuid4().hex + "/="  # Never a credential
            markers.extend((token, quote_plus(token)))
            path.write_text(token, encoding="utf-8")
            info = dict(name="합성 예제", sex="여", date="20240101", time=time, cal="양력",
                        leap="", fold="", address=self.location["name"], key_path=str(path))
            result = calculate(from_input(info["date"], time), "female", self.location["longitude"],
                               self.location["latitude"])
            result["place"] = self.location
            verification = verify(result, "required", key_path=path if custom else None)
            self.assertEqual(verification["status"], "matched")
            self.assertEqual(self.http.call_count, len(days))
            for call, day in zip(self.http.call_args_list, days, strict=True):
                req, = call.args
                url = urlsplit(req.full_url)
                self.assertEqual(url.scheme, "https")
                self.assertEqual(url.hostname, "apis.data.go.kr")
                self.assertEqual(url._replace(query="").geturl(), URL)
                self.assertEqual(req.get_method(), "GET")
                self.assertIsNone(req.data)
                self.assertEqual(dict(req.header_items()), {
                    "Accept": "application/xml", "User-agent": "mansecalendar/0.1", "Host": "apis.data.go.kr"})
                self.assertCountEqual(parse_qsl(url.query, keep_blank_values=True, strict_parsing=True),
                                      [("serviceKey", token), ("solYear", "2024"),
                                       ("solMonth", "01"), ("solDay", day)])
            self.http.reset_mock()
            result["kasi_verification"] = verification
            store.save(snapshot(info, result, tables(result)))
            self.http.assert_not_called()

        with closing(sqlite3.connect(store.path.as_uri()+"?mode=ro", uri=True)) as db:
            rows = db.execute("SELECT id,payload FROM records").fetchall()
        self.assertEqual(len(rows), 2)
        for key, payload in rows:
            raw = protection.unprotect(payload, key)
            data = json.loads(raw)
            self.assertEqual(data["result"]["kasi_verification"], {"status": "matched"})
            for marker in (*markers, KEY_NAME, "session-private.fixture",
                           self.folder.name, "serviceKey", "key_path", "api_key", "http:", "https:"):
                self.assertNotIn(marker, raw)
                self.assertNotIn(marker.encode(), store.path.read_bytes())

    def test_portal_redirect_is_not_followed(self):
        (self.folder / KEY_NAME).write_text(uuid4().hex, encoding="utf-8")
        self.http.side_effect = lambda req: response(req, redirect=True)
        result = calculate(from_input("20240101", "1200"), "male", 127)
        comparison = verify(result, "required")
        self.assertEqual(comparison["status"], "error")
        self.assertEqual(self.http.call_count, 1)
        self.assertNotIn("mock-redirect", str(comparison))
