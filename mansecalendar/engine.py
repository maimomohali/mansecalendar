from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from zoneinfo import ZoneInfo
from importlib.resources import files
import math
import re
import astronomy
from korean_lunar_calendar import KoreanLunarCalendar

UTC = timezone.utc
# Pin the same historical rules on systems that also ship a separate tzdb.
with files("tzdata").joinpath("zoneinfo", "Asia", "Seoul").open("rb") as _seoul:
    KOREA = ZoneInfo.from_file(_seoul, key="Asia/Seoul")
STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
K_STEMS = "갑을병정무기경신임계"
K_BRANCHES = "자축인묘진사오미신유술해"
# 12절: January 소한, February 입춘, ...; use physical instant, not local solar date.
TERMS = [(1, 285, "소한"), (2, 315, "입춘"), (3, 345, "경칩"),
         (4, 15, "청명"), (5,45,"입하"),(6,75,"망종"),(7,105,"소서"),
         (8,135,"입추"),(9,165,"백로"),(10,195,"한로"),(11,225,"입동"),(12,255,"대설")]

def _at(dt):
    return astronomy.Time.Parse(dt.astimezone(UTC).isoformat().replace("+00:00","Z"))

@lru_cache(maxsize=512)
def term(year, month):
    _, lon, name = TERMS[month - 1]
    t = astronomy.SearchSunLongitude(lon, _at(datetime(year, month, 1, tzinfo=UTC)), 12)
    if t is None:
        raise RuntimeError("절입 시각 탐색 실패")
    return name, t.Utc().replace(tzinfo=UTC)

class AmbiguousTimeError(ValueError):
    """Historical clock time occurred twice."""

def localize(dt, fold=None):
    if dt.tzinfo is not None:
        raise ValueError("출생시각은 한국의 현지 시계 시각으로 입력하세요.")
    valid = {}
    for f in (0,1):
        c = dt.replace(tzinfo=KOREA, fold=f)
        u = c.astimezone(UTC)
        if u.astimezone(KOREA).replace(tzinfo=None) == dt:
            valid[f] = c
    if not valid:
        raise ValueError("당시 표준시 또는 서머타임 변경으로 존재하지 않는 시각입니다.")
    if len(valid) == 2 and valid[0].utcoffset() != valid[1].utcoffset():
        if fold not in valid:
            raise AmbiguousTimeError("중복된 현지 시각입니다. 첫째 또는 둘째 시각을 확인하세요.")
        return valid[fold]
    return next(iter(valid.values()))

def from_input(day, time, calendar="solar", leap=False):
    if calendar not in ("solar","lunar"):
        raise ValueError("달력 종류 오류")
    # lunar day may be impossible in Gregorian month; parse integers first.
    day=day.strip()
    if re.fullmatch(r"[0-9]{8}",day):
        day=day[:4]+"-"+day[4:6]+"-"+day[6:]
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",day):
        raise ValueError("생년월일은 YYYYMMDD 또는 YYYY-MM-DD 형식으로 입력하세요.")
    y,m,d = map(int,day.split("-"))
    if not 1908 <= y <= 2050:
        raise ValueError("초기 검증 범위는 1908~2050년입니다.")
    if calendar == "lunar":
        c = KoreanLunarCalendar()
        if not c.setLunarDate(y,m,d,leap) or bool(c.isIntercalation) != leap:
            raise ValueError("유효하지 않은 음력 날짜/윤달입니다.")
        y,m,d = c.solarYear,c.solarMonth,c.solarDay
    elif leap:
        raise ValueError("윤달은 음력에서만 지정할 수 있습니다.")
    time=time.strip()
    if re.fullmatch(r"[0-9]{4}",time):
        time=time[:2]+":"+time[2:]
    if not re.fullmatch(r"[0-9]{2}:[0-9]{2}(?::[0-9]{2})?",time):
        raise ValueError("출생시간은 24시간제 HHMM 또는 HH:MM[:SS]로 입력하세요.")
    try:
        t = datetime.strptime(time,"%H:%M:%S" if time.count(":")==2 else "%H:%M").time()
    except ValueError:
        raise ValueError("출생시간은 0000~2359 (24시간제) 범위여야 합니다.") from None
    return datetime.combine(date(y,m,d),t)

def day_ganzhi(d):
    c = KoreanLunarCalendar()
    if not c.setSolarDate(d.year,d.month,d.day):
        raise ValueError("지원 범위를 벗어나는 날짜입니다.")
    g = c.getChineseGapJaString().split()[2][:2]
    return STEMS.index(g[0]), BRANCHES.index(g[1])

def lunar_info(d):
    c = KoreanLunarCalendar()
    if not c.setSolarDate(d.year,d.month,d.day):
        raise ValueError("지원 범위를 벗어나는 날짜입니다.")
    return {"year":c.lunarYear,"month":c.lunarMonth,"day":c.lunarDay,
            "leap":bool(c.isIntercalation)}

def pillar(s,b):
    s,b = s % 10, b % 12
    return {"hanja":STEMS[s]+BRANCHES[b], "korean":K_STEMS[s]+K_BRANCHES[b],
            "stem_index":s,"branch_index":b}

def equation_minutes(utc):
    # Apparent solar hour angle at Greenwich minus mean solar hour angle.
    a = _at(utc)
    vec = astronomy.GeoVector(astronomy.Body.Sun,a,True)
    eq = astronomy.EquatorFromVector(astronomy.RotateVector(astronomy.Rotation_EQJ_EQD(a),vec))
    hour = utc.hour + utc.minute/60 + (utc.second+utc.microsecond/1e6)/3600
    return ((astronomy.SiderealTime(a)-eq.ra+12-hour+12)%24-12)*60

def year_month_indices(year, month):
    """Gregorian year and month of the opening solar term. January belongs to the prior year."""
    if month == 1:
        year -= 1
    ys, yb = (year - 4) % 10, (year - 4) % 12
    offset = (month - 2) % 12
    return ys, yb, (ys % 5 * 2 + 2 + offset) % 10, (2 + offset) % 12


def daewoon_age(utc, reference):
    # Three elapsed days correspond to one nominal year.
    return abs((reference - utc).total_seconds()) / (86400 * 3)


def daewoon_date(birth, age, index):
    return (birth + timedelta(days=(age + index * 10) * 365.2425)).date()


def calculate(birth, sex, longitude, latitude=None, solar_time="true", day_boundary="23",
              fold=None, count=12):
    if sex not in ("male","female"):
        raise ValueError("전통 대운 순역 계산에는 남/여 구분이 필요합니다.")
    if not math.isfinite(longitude) or not 124 <= longitude <= 132:
        raise ValueError("한국 출생 경도만 지원합니다(124~132°E).")
    if latitude is not None and (not math.isfinite(latitude) or not 33 <= latitude <= 39):
        raise ValueError("한국 출생 위도만 지원합니다.")
    if solar_time!="true" or day_boundary!="23":
        raise ValueError("진태양시·자시 23:00 일주 교체 기준만 지원합니다.")
    if not 1 <= count <= 20:
        raise ValueError("대운 개수는 1~20입니다.")
    if not 1908 <= birth.year <= 2050:
        raise ValueError("지원 범위 밖입니다.")
    local = localize(birth,fold)
    utc = local.astimezone(UTC)
    eq = equation_minutes(utc)
    local_mean = utc.replace(tzinfo=None)+timedelta(minutes=longitude*4)
    true = local_mean+timedelta(minutes=eq)
    corrected = true
    calendar_day = corrected.date()
    # At the first instant of Zi hour, the next day's pillar begins.
    if corrected.hour==23:
        calendar_day += timedelta(days=1)
    # Lunar calendar and official date verification are civil-date based.
    ds,db = day_ganzhi(calendar_day)
    terms = [(term(y,m)[1], y, m, term(y,m)[0])
             for y in range(birth.year-1,birth.year+2) for m in range(1,13)]
    prev = max(x for x in terms if x[0] <= utc)
    nxt = min(x for x in terms if x[0] > utc)
    _, y, mo, _ = prev
    ys, yb, ms, mb = year_month_indices(y, mo)
    hb = ((corrected.hour+1)//2)%12
    hs = (ds%5*2+hb)%10
    forward = (ys%2==0)==(sex=="male")
    selected = nxt if forward else prev
    age = daewoon_age(utc, selected[0])
    age_months = age*12
    # Report exact fractional model alongside calendar approximation. No rounding hidden.
    dows = []
    for i in range(count):
        p = pillar(ms+(i+1)*(1 if forward else -1),mb+(i+1)*(1 if forward else -1))
        p.update({"index":i+1,"start_age_years":round(age+i*10,6),
                  "start_age_months_floor":math.floor(age_months+i*120),
                  "start_civil_approx":daewoon_date(birth, age, i).isoformat()})
        dows.append(p)
    warning=[]
    nearest=min(abs((utc-prev[0]).total_seconds()),abs((nxt[0]-utc).total_seconds()))
    if nearest <= 600:
        warning.append("절입 ±10분: 공식 절입 시각과 교차검증 후 확정하세요.")
    minutes=corrected.hour*60+corrected.minute+corrected.second/60
    if min(abs(minutes-b) for b in [0,*range(60,1440,120),1440]) <= 5:
        warning.append("시주 경계 ±5분: 출생 시각과 위치를 확인하세요. 일주는 진태양시 23:00에 교체됩니다.")
    if birth.year<1970:
        warning.append("1970년 이전 IANA 표준시 이력은 별도 확인 권장.")
    return {"schema_version":"1.0","civil_birth":birth.isoformat(),"utc_birth":utc.isoformat(),
            "sex_for_traditional_direction":sex,"longitude_east":longitude,"latitude_north":latitude,
            "utc_offset_minutes":local.utcoffset().total_seconds()/60,
            "dst_minutes":local.dst().total_seconds()/60,
            "mean_solar_time":local_mean.isoformat(),"true_solar_time":true.isoformat(),
            "longitude_clock_correction_minutes":round((local_mean-birth).total_seconds()/60,6),
            "total_clock_correction_minutes":round((true-birth).total_seconds()/60,6),
            "calculation_rule_version":"true_solar_zi23_v1",
            "equation_of_time_minutes":round(eq,5),
            "time_basis":solar_time,"day_boundary":day_boundary,"day_pillar_date":calendar_day.isoformat(),
            "lunar_civil_date":lunar_info(birth.date()),
            "pillars":{"year":pillar(ys,yb),"month":pillar(ms,mb),"day":pillar(ds,db),"hour":pillar(hs,hb)},
            "previous_term":{"name":prev[3],"utc":prev[0].isoformat()},
            "next_term":{"name":nxt[3],"utc":nxt[0].isoformat()},
            "daewoon":{"direction":"forward" if forward else "reverse",
                       "start_age_years":round(age,6),"rule":"3 elapsed days = 1 nominal year; civil dates approximate",
                       "reference_term":selected[3],"reference_term_utc":selected[0].isoformat(),
                       "periods":dows},"warnings":warning}
