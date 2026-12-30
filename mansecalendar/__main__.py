import argparse,json,sys
from .engine import from_input, calculate
from .places import search,resolve
from .verification import default_mode, verify

def main(argv=None):
    p=argparse.ArgumentParser(description="한국 만세력 원국·대운 산출기")
    p.add_argument("--gui",action="store_true")
    p.add_argument("--search-place")
    p.add_argument("--date",help="YYYYMMDD 또는 YYYY-MM-DD")
    p.add_argument("--time",help="24시간제 HHMM (예: 1440), 또는 HH:MM[:SS]")
    p.add_argument("--calendar",choices=["solar","lunar"],default="solar")
    p.add_argument("--leap",action="store_true")
    p.add_argument("--sex",choices=["male","female"])
    g=p.add_mutually_exclusive_group()
    g.add_argument("--longitude",type=float)
    g.add_argument("--place")
    p.add_argument("--latitude",type=float)
    p.add_argument("--place-id")
    p.add_argument("--solar-time",choices=["true"],default="true",help=argparse.SUPPRESS)
    p.add_argument("--day-boundary",choices=["23"],default="23",help=argparse.SUPPRESS)
    p.add_argument("--fold",type=int,choices=[0,1])
    p.add_argument("--count",type=int,default=12)
    p.add_argument("--verify", choices=["auto", "off", "required"], default=default_mode(),
                   help="KASI 날짜 비교 (기본값 %(default)s)")
    args=p.parse_args(argv)
    if hasattr(sys.stdout,"reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    if args.gui or (argv is None and len(sys.argv)==1):
        from .gui import run
        run();return 0
    try:
        if args.search_place:
            print(json.dumps(search(args.search_place),ensure_ascii=False,indent=2));return 0
        if not args.date or not args.time or not args.sex or (args.longitude is None and not args.place):
            p.error("--date, --time, --sex, --longitude 또는 --place 필요")
        if args.place_id and not args.place: raise ValueError("--place-id에는 --place가 필요합니다.")
        if args.place and args.latitude is not None: raise ValueError("주소와 직접 위도를 함께 지정할 수 없습니다.")
        loc=resolve(args.place,args.place_id) if args.place else None
        result=calculate(from_input(args.date,args.time,args.calendar,args.leap),args.sex,
                         loc["longitude"] if loc else args.longitude, loc["latitude"] if loc else args.latitude,
                         args.solar_time,args.day_boundary,args.fold,args.count)
        if loc: result["place"]=loc
        result["kasi_verification"]=verify(result,args.verify)
        status=result["kasi_verification"]["status"]
        print(json.dumps(result,ensure_ascii=False,indent=2))
        if status=="expired":
            if hasattr(sys.stderr,"reconfigure"): sys.stderr.reconfigure(encoding="utf-8",errors="replace")
            print(result["kasi_verification"]["reason"],file=sys.stderr)
            return 4
        if status=="mismatch" or (args.verify=="required" and status!="matched"): return 3
        return 0
    except (ValueError,RuntimeError,OSError) as e:
        # Input/engine errors only; remote credentials are handled in verification.
        print(f"입력/계산 오류: {e}",file=sys.stderr);return 2

if __name__=="__main__":
    raise SystemExit(main())
