import csv
import gzip
from functools import lru_cache
from pathlib import Path
import re
import unicodedata

DATA = Path(__file__).with_name("places.csv.gz")

def norm(t):
    return re.sub(r"\s+","",unicodedata.normalize("NFC",t)).casefold()

@lru_cache(maxsize=1)
def rows():
    with gzip.open(DATA,"rt",encoding="utf-8",newline="") as f:
        return list(csv.DictReader(f))

def search(query):
    # Administrative locality only; never pass house number or full street address.
    q=norm(query)
    if not q or len(q)>120:
        raise ValueError("시·군·구·읍·면·동 명칭을 입력하세요.")
    results=[]
    for r in rows():
        aliases = r["aliases"].split("|")
        groups = [g.split("|") for g in r["parent_aliases"].split(";") if g]
        prefixes={""}
        for group in groups:
            prefixes |= {p+norm(a) for p in prefixes for a in group}
        if any(prefix+norm(alias)==q for prefix in prefixes for alias in aliases):
            results.append({"id":r["id"],"name":(r["parents"]+" "+r["name"]).strip(),
                            "latitude":float(r["latitude"]),"longitude":float(r["longitude"]),
                            "source":"GeoNames CC BY 4.0, administrative representative point",
                            "updated":r["updated"]})
    return sorted(results,key=lambda r:(r["name"],r["id"]))

def resolve(query, place_id=None):
    hits=search(query)
    if place_id is not None:
        hits=[h for h in hits if h["id"]==str(place_id)]
    if len(hits)!=1:
        raise ValueError("주소 일치 결과가 없거나 여러 곳입니다. --search-place로 확인하거나 경도를 직접 입력하세요.")
    return hits[0]
