"""Create an offline index from GeoNames KR.zip; never sends user addresses."""
import csv, sys, re, gzip
from zipfile import ZipFile
from pathlib import Path

def main(source, dest):
    with ZipFile(source) as z:
        rows = [x.decode("utf-8").rstrip("\r\n").split("\t") for x in z.open("KR.txt")]
    rows=[r for r in rows if len(r)==19 and r[8]=="KR" and r[6]=="A" and r[7] in ("ADM1","ADM2","ADM3")]
    def aliases(r):
        names = [x for x in r[3].split(",") if re.fullmatch(r"[가-힣0-9· ]+",x)]
        # Prefer full Korean administrative label; preserve other supplied aliases.
        return sorted(set(names),key=lambda s: (not s.endswith(("특별시","광역시","특별자치시","특별자치도","시","군","구","읍","면","동","도")), -len(s),s))
    idx={}
    for r in rows:
        lvl=int(r[7][-1])
        if aliases(r):
            idx.setdefault(tuple(r[10:10+lvl]),[]).append(r)
    opener=gzip.open if str(dest).endswith(".gz") else open
    with opener(dest,"wt",encoding="utf-8",newline="") as out:
        w=csv.writer(out)
        w.writerow(["id","level","name","parents","aliases","parent_aliases","latitude","longitude","updated"])
        for r in rows:
            a=aliases(r)
            if not a: continue
            lvl=int(r[7][-1]); code=tuple(r[10:10+lvl]); parents=[]; groups=[]
            for l in range(1,lvl):
                par=idx.get(code[:l],[])
                if len(par)==1:
                    pa=aliases(par[0]); parents.append(pa[0]); groups.append("|".join(pa))
                else:
                    parents.append("?"); groups.append("")
            w.writerow([r[0],lvl,a[0]," ".join(parents),"|".join(a),";".join(groups),r[4],r[5],r[18]])
if __name__=="__main__":
    main(*sys.argv[1:])
