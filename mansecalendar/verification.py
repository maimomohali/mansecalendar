"""Optional KASI date cross-check. No client names, times or coordinates leave PC."""
import ctypes
from datetime import date
from pathlib import Path
import re
from urllib.request import build_opener, HTTPRedirectHandler, Request
from urllib.error import HTTPError
from urllib.parse import urlencode, unquote
from xml.etree import ElementTree as ET
import os
import sys
from .engine import lunar_info,day_ganzhi,K_STEMS,K_BRANCHES,STEMS,BRANCHES

URL="https://apis.data.go.kr/B090041/openapi/service/LrsrCldInfoService/getLunCalInfo"
KEY_NAME="saju_dataportal_api_key.txt"
EXPIRED_REASON="공공데이터포털 API 인증키 또는 활용기간이 만료되었습니다. 마이페이지에서 해당 서비스의 활용기간을 갱신하고 필요하면 인증키 파일을 교체하세요."
MAX_RESPONSE_BYTES=256*1024

class KeyExpiredError(ValueError):
    """Explicit provider code 31, never inferred from a network failure."""


def documents():
    if sys.platform == "darwin":
        from .macos import paths
        return paths.documents()
    if os.name=="nt":
        # FOLDERID_Documents (redirected/OneDrive locations included).
        from uuid import UUID
        class GUID(ctypes.Structure):
            _fields_=[("d1",ctypes.c_uint32),("d2",ctypes.c_uint16),("d3",ctypes.c_uint16),("d4",ctypes.c_ubyte*8)]
        guid=GUID.from_buffer_copy(UUID("FDD39AD0-238F-46AF-ADB4-6C85480369C7").bytes_le)
        out=ctypes.c_wchar_p()
        hr=ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(guid),0,None,ctypes.byref(out))
        if hr==0:
            try: return Path(out.value)
            finally: ctypes.windll.ole32.CoTaskMemFree(out)
    return Path.home()/"Documents"

def api_key(path=None):
    path = documents()/KEY_NAME if path is None else Path(path)
    if not path.is_file(): return None
    with path.open(encoding="utf-8-sig") as f:
        key=f.read(4097).strip()
    if not key or len(key)>4096 or any(x.isspace() for x in key):
        raise ValueError("인증키 파일 형식 오류. 한 줄에 키만 넣으세요.")
    # Portal may show encoded or decoded key; exactly one encoding for HTTP.
    return unquote(key)

class _NoRedirect(HTTPRedirectHandler):
    # A comparison is limited to the configured portal endpoint.
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def urlopen(request, timeout):
    if sys.platform == "darwin":
        # A frozen python.org interpreter may not have its own CA bundle.
        import ssl
        from urllib.request import HTTPSHandler
        context = ssl.create_default_context(cafile="/etc/ssl/cert.pem")
        return build_opener(_NoRedirect(), HTTPSHandler(context=context)).open(request, timeout=timeout)
    return build_opener(_NoRedirect()).open(request, timeout=timeout)


def fetch(d,key):
    q=urlencode({"serviceKey":key,"solYear":f"{d.year:04d}","solMonth":f"{d.month:02d}","solDay":f"{d.day:02d}"})
    # Don't log URI or exception: URI contains the credential.
    try:
        with urlopen(Request(URL+"?"+q,headers={"Accept":"application/xml","User-Agent":"mansecalendar/0.1"}),timeout=10) as r:
            data=r.read(MAX_RESPONSE_BYTES+1)
    except HTTPError as err:
        # Some gateways return an error XML with non-200 HTTP status.
        try:
            with err:
                root=_xml_root(err.read(MAX_RESPONSE_BYTES+1))
                _raise_if_expired(root)
        except KeyExpiredError:
            raise
        except Exception:
            pass
        raise ValueError("공공 API HTTP 오류") from None
    return parse(data,d)

def _xml_root(data):
    if len(data)>MAX_RESPONSE_BYTES: raise ValueError("응답 크기 초과")
    if b"<!DOCTYPE" in data.upper() or b"<!ENTITY" in data.upper(): raise ValueError("허용되지 않은 XML")
    return ET.fromstring(data)

def _raise_if_expired(root):
    # Official portal authentication error code 31 / DEADLINE_HAS_EXPIRED_ERROR.
    # Check only known error fields and exact values; 401/403 alone are NOT expiry.
    for node in root.iter():
        field=node.tag.rsplit("}",1)[-1].lower()
        value=(node.text or "").strip().upper()
        if ((field in ("resultcode","returnreasoncode") and value=="31")
                or (field in ("resultmsg","returnauthmsg","errmsg","resultcode","returnreasoncode")
                    and value=="DEADLINE_HAS_EXPIRED_ERROR")):
            raise KeyExpiredError(EXPIRED_REASON)

def parse(data,d):
    root=_xml_root(data)
    _raise_if_expired(root)
    if root.findtext(".//resultCode") not in ("00","0000"):
        raise ValueError("공공 API 응답 오류")
    matches=[]
    for item in root.findall(".//item"):
        found=date(int(item.findtext("solYear")),int(item.findtext("solMonth")),int(item.findtext("solDay")))
        if found==d: matches.append(item)
    if len(matches)!=1: raise ValueError("일치하는 날짜 응답 없음")
    x=matches[0]
    lunar={"year":int(x.findtext("lunYear")),"month":int(x.findtext("lunMonth")),
           "day":int(x.findtext("lunDay")),"leap":x.findtext("lunLeapmonth")=="윤"}
    if x.findtext("lunLeapmonth") not in ("윤","평"): raise ValueError("윤달 구분 오류")
    s,b=day_ganzhi(d)
    raw=x.findtext("lunIljin") or ""
    expected_ko=K_STEMS[s]+K_BRANCHES[b]; expected_cn=STEMS[s]+BRANCHES[b]
    # Require every supplied representation to agree, not only one.
    chars=re.findall(r"[甲乙丙丁戊己庚辛壬癸子丑寅卯辰巳午未申酉戌亥]",raw)
    hangul=re.findall(r"[가-힣]",raw)
    day_match=(bool(chars) or bool(hangul)) and (not chars or "".join(chars)==expected_cn) and (not hangul or "".join(hangul)==expected_ko)
    return {"date":d.isoformat(),"lunar_match":lunar==lunar_info(d),"day_ganzhi_match":bool(day_match)}

def default_mode():
    return "off" if sys.platform == "darwin" else "auto"


def verify(result, mode=None, *, key_path=None):
    if mode is None:
        mode = default_mode()
    if mode not in ("auto", "required"):
        return {"status":"not_requested"}
    try: key=api_key() if key_path is None else api_key(key_path)
    except Exception: return {"status":"error","reason":"인증키 파일을 확인하세요."}
    if key is None:
        if key_path is not None:
            return {"status":"error", "reason":"선택한 인증키 파일을 확인하세요."}
        return {"status":"no_key"}
    try:
        dates=sorted({date.fromisoformat(result["civil_birth"][:10]),date.fromisoformat(result["day_pillar_date"])})
        checks=[fetch(d,key) for d in dates]
        ok=all(c["lunar_match"] and c["day_ganzhi_match"] for c in checks)
        return {"status":"matched" if ok else "mismatch","checks":checks,
                "scope":"음양력 및 일진만 비교; 절입·시주·대운 공식 인증 아님"}
    except KeyExpiredError:
        return {"status":"expired","error_code":"31","reason":EXPIRED_REASON}
    except Exception:
        return {"status":"error","reason":"공공 API 요청/응답 오류. 키와 활용 승인, 연결을 확인하세요."}
