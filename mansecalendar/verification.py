"""Optional KASI date cross-check. No client names, times or coordinates leave PC."""
import ctypes
from datetime import date
from pathlib import Path
import re
from urllib.request import urlopen, Request
from urllib.parse import urlencode, unquote
from xml.etree import ElementTree as ET
import os
from .engine import lunar_info,day_ganzhi,K_STEMS,K_BRANCHES,STEMS,BRANCHES

URL="https://apis.data.go.kr/B090041/openapi/service/LrsrCldInfoService/getLunCalInfo"
KEY_NAME="saju_dataportal_api_key.txt"

def documents():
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

def api_key():
    path=documents()/KEY_NAME
    if not path.is_file(): return None
    with path.open(encoding="utf-8-sig") as f:
        key=f.read(4097).strip()
    if not key or len(key)>4096 or any(x.isspace() for x in key):
        raise ValueError("인증키 파일 형식 오류. 한 줄에 키만 넣으세요.")
    # Portal may show encoded or decoded key; exactly one encoding for HTTP.
    return unquote(key)

def fetch(d,key):
    q=urlencode({"serviceKey":key,"solYear":f"{d.year:04d}","solMonth":f"{d.month:02d}","solDay":f"{d.day:02d}"})
    # Don't log URI or exception: URI contains the credential.
    with urlopen(Request(URL+"?"+q,headers={"Accept":"application/xml","User-Agent":"mansecalendar/0.1"}),timeout=10) as r:
        data=r.read(256*1024+1)
    if len(data)>256*1024: raise ValueError("응답 크기 초과")
    if b"<!DOCTYPE" in data.upper() or b"<!ENTITY" in data.upper(): raise ValueError("허용되지 않은 XML")
    return parse(data,d)

def parse(data,d):
    root=ET.fromstring(data)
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

def verify(result, mode="auto"):
    if mode=="off": return {"status":"not_requested"}
    try: key=api_key()
    except Exception: return {"status":"error","reason":"인증키 파일을 확인하세요."}
    if key is None: return {"status":"no_key"}
    try:
        dates=sorted({date.fromisoformat(result["civil_birth"][:10]),date.fromisoformat(result["day_pillar_date"])})
        checks=[fetch(d,key) for d in dates]
        ok=all(c["lunar_match"] and c["day_ganzhi_match"] for c in checks)
        return {"status":"matched" if ok else "mismatch","checks":checks,
                "scope":"음양력 및 일진만 비교; 절입·시주·대운 공식 인증 아님"}
    except Exception:
        return {"status":"error","reason":"공공 API 요청/응답 오류. 키와 활용 승인, 연결을 확인하세요."}
