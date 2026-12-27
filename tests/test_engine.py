import unittest
from datetime import datetime, date,timedelta
from mansecalendar.engine import *
from mansecalendar.places import search,resolve
from mansecalendar.verification import verify,parse
from mansecalendar.gui import report
from unittest.mock import patch
from pathlib import Path
import tempfile,json,subprocess,sys

class Engine(unittest.TestCase):
    def calc(self,d,t="12:00",**kw):
        return calculate(from_input(d,t),kw.pop("sex","male"),kw.pop("longitude",127),**kw)
    def test_known_day(self):
        r=self.calc("2024-01-01")
        self.assertEqual([r["pillars"][k]["hanja"] for k in ("year","month","day","hour")],["癸卯","甲子","甲子","庚午"])
    def test_kasi_terms(self):
        # KASI 2025 calendar-data preview (minute precision), not formal almanac.
        for month,day,hour,minute in [(1,5,11,33),(2,3,23,10),(3,5,17,7),(4,4,21,49),(5,5,14,57),(6,5,18,57),(7,7,5,5),(8,7,14,52),(9,7,17,52),(10,8,9,41),(11,7,13,4),(12,7,6,5)]:
            expected=datetime(2025,month,day,hour,minute,tzinfo=KOREA)
            self.assertLess(abs((term(2025,month)[1]-expected).total_seconds()),120)
    def test_kasi_lunar_public_reference(self):
        self.assertEqual(day_ganzhi(date(2025,8,23)),(0,0))
        self.assertEqual(lunar_info(date(2025,7,25)),{"year":2025,"month":6,"day":1,"leap":True})
        self.assertEqual(day_ganzhi(date(2025,12,20)),(9,11))
    def test_lichun_boundary(self):
        t=term(2025,2)[1].astimezone(KOREA).replace(tzinfo=None)
        a=calculate(t-timedelta(seconds=5),"male",127)
        b=calculate(t+timedelta(seconds=5),"male",127)
        self.assertEqual(a["pillars"]["year"]["hanja"],"甲辰")
        self.assertEqual(b["pillars"]["year"]["hanja"],"乙巳")
        self.assertEqual(b["pillars"]["month"]["hanja"],"戊寅")
        self.assertTrue(b["warnings"])
    def test_zishi(self):
        a=self.calc("2024-01-01","23:30",solar_time="civil")
        b=self.calc("2024-01-01","23:30",solar_time="civil",day_boundary="23")
        self.assertEqual(a["pillars"]["day"]["hanja"],"甲子")
        self.assertEqual(b["pillars"]["day"]["hanja"],"乙丑")
        self.assertEqual(a["pillars"]["hour"]["hanja"],"甲子")
        self.assertEqual(b["pillars"]["hour"]["hanja"],"丙子")
    def test_longitude(self):
        a=self.calc("2024-01-01","09:25",longitude=125,solar_time="mean")
        b=self.calc("2024-01-01","09:25",longitude=131,solar_time="mean")
        self.assertNotEqual(a["pillars"]["hour"],b["pillars"]["hour"])
    def test_dst(self):
        r=self.calc("1988-07-01")
        self.assertEqual(r["dst_minutes"],60)
        self.assertEqual(r["utc_offset_minutes"],600)
    def test_1954(self):
        self.assertEqual(self.calc("1954-12-01")["utc_offset_minutes"],510)
    def test_ambiguity(self):
        with self.assertRaises(ValueError):localize(datetime(1988,10,9,2,30))
        self.assertNotEqual(localize(datetime(1988,10,9,2,30),0).utcoffset(),localize(datetime(1988,10,9,2,30),1).utcoffset())
    def test_gap(self):
        with self.assertRaises(ValueError):localize(datetime(1988,5,8,2,30))
    def test_lunar(self):
        self.assertEqual(from_input("2024-01-01","12:00","lunar").date(),date(2024,2,10))
        self.assertEqual(from_input("2023-02-01","12:00","lunar",True).date(),date(2023,3,22))
        with self.assertRaises(ValueError):from_input("2024-02-01","12:00","lunar",True)
    def test_direction_and_age(self):
        a=self.calc("2024-06-01",sex="male")
        b=self.calc("2024-06-01",sex="female")
        self.assertEqual(a["daewoon"]["direction"],"forward")
        self.assertEqual(b["daewoon"]["direction"],"reverse")
        for r in (a,b):
            periods=r["daewoon"]["periods"]; self.assertEqual(len(periods),12)
            self.assertAlmostEqual(periods[1]["start_age_years"]-periods[0]["start_age_years"],10)
            self.assertGreaterEqual(r["daewoon"]["start_age_years"],0)
        self.assertEqual(a["daewoon"]["periods"][0]["hanja"],"庚午")
        self.assertEqual(b["daewoon"]["periods"][0]["hanja"],"戊辰")
    def test_invalid(self):
        for lon in (float("nan"),float("inf"),90):
            with self.assertRaises(ValueError):self.calc("2024-01-01",longitude=lon)
    def test_geography(self):
        hit=resolve("경기도 화성시 향남읍")
        self.assertAlmostEqual(hit["longitude"],126.92628)
        self.assertGreater(len(search("동면")),1)
        with self.assertRaises(ValueError):resolve("동면")
        self.assertFalse(search("不存在地址"))
    def test_offline_report(self):
        r=self.calc("2024-01-01");r["kasi_verification"]=verify(r,"off")
        self.assertIn("庚午",report(r))
    def test_official_fixture(self):
        # Synthetic XML containing public example of the already known 2024-01-01 date.
        xml=b"<response><header><resultCode>00</resultCode></header><body><items><item><solYear>2024</solYear><solMonth>01</solMonth><solDay>01</solDay><lunYear>2023</lunYear><lunMonth>11</lunMonth><lunDay>20</lunDay><lunLeapmonth>\xed\x8f\x89</lunLeapmonth><lunIljin>\xea\xb0\x91\xec\x9e\x90</lunIljin></item></items></body></response>"
        r=parse(xml,date(2024,1,1))
        self.assertTrue(r["lunar_match"] and r["day_ganzhi_match"])
        self.assertFalse(parse(xml.replace(b"\xea\xb0\x91\xec\x9e\x90",b"\xea\xb0\x91\xec\x88\xa0"),date(2024,1,1))["day_ganzhi_match"])
    def test_key_and_failures(self):
        from mansecalendar.verification import api_key,KEY_NAME
        with tempfile.TemporaryDirectory() as d, patch("mansecalendar.verification.documents",return_value=Path(d)):
            self.assertIsNone(api_key())
            (Path(d)/KEY_NAME).write_text("abc%2Bdef\n",encoding="utf-8")
            self.assertEqual(api_key(),"abc+def")
            with patch("mansecalendar.verification.fetch",side_effect=RuntimeError("secret")):
                r=verify(self.calc("2024-01-01"))
                self.assertEqual(r["status"],"error")
                self.assertNotIn("secret",str(r))
    def test_expired_xml_and_verify_auto_required(self):
        from mansecalendar.verification import KeyExpiredError,fetch
        from io import BytesIO
        from urllib.error import HTTPError
        expiration=b"<OpenAPI_ServiceResponse><cmmMsgHeader><returnAuthMsg>DEADLINE_HAS_EXPIRED_ERROR</returnAuthMsg><returnReasonCode>31</returnReasonCode></cmmMsgHeader></OpenAPI_ServiceResponse>"
        normal=b"<response><header><resultCode>31</resultCode></header></response>"
        for xml in (expiration,normal):
            with self.assertRaises(KeyExpiredError): parse(xml,date(2024,1,1))
        with patch("mansecalendar.verification.api_key",return_value="test-only"):
            with patch("mansecalendar.verification.urlopen",return_value=BytesIO(expiration)):
                self.assertEqual(verify(self.calc("2024-01-01"),"auto")["status"],"expired")
            for mode in ("auto","required"):
                with patch("mansecalendar.verification.urlopen",side_effect=HTTPError("https://example.invalid/?test-secret",403,"forbidden",{},BytesIO(expiration))):
                    r=verify(self.calc("2024-01-01"),mode)
                self.assertEqual(r["status"],"expired")
                self.assertEqual(r["error_code"],"31")
                self.assertNotIn("test-secret",str(r))
            with patch("mansecalendar.verification.urlopen",side_effect=HTTPError("https://example.invalid/?test-secret",403,"forbidden",{},BytesIO(b"<html>Forbidden</html>"))):
                self.assertEqual(verify(self.calc("2024-01-01"))["status"],"error")
            with patch("mansecalendar.verification.urlopen",side_effect=AssertionError("network forbidden")) as net:
                self.assertEqual(verify(self.calc("2024-01-01"),"off")["status"],"not_requested")
                net.assert_not_called()
        with self.assertRaises(ValueError) as cm:
            parse(b"<response><header><resultCode>30</resultCode></header></response>",date(2024,1,1))
        self.assertNotIsInstance(cm.exception,KeyExpiredError)
    def test_cli_expired(self):
        from mansecalendar.__main__ import main
        from contextlib import redirect_stdout,redirect_stderr
        from io import StringIO
        from mansecalendar.verification import EXPIRED_REASON
        for mode in ("auto","required"):
            out,err=StringIO(),StringIO()
            with patch("mansecalendar.__main__.verify",return_value={"status":"expired","error_code":"31","reason":EXPIRED_REASON}), redirect_stdout(out),redirect_stderr(err):
                rc=main(["--date","2024-01-01","--time","12:00","--sex","male","--longitude","127","--verify",mode])
            self.assertEqual(rc,4)
            self.assertEqual(json.loads(out.getvalue())["kasi_verification"]["status"],"expired")
            self.assertIn("만료",err.getvalue())
    def test_cli(self):
        result=subprocess.run([sys.executable,"-m","mansecalendar","--date","2024-01-01","--time","12:00","--sex","male","--longitude","127","--verify","off"],capture_output=True,check=True)
        self.assertEqual(json.loads(result.stdout)["pillars"]["day"]["hanja"],"甲子")

if __name__=="__main__":
    unittest.main()
