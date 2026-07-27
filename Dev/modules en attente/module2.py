from datetime import datetime, date
from typing import Optional, Union

def normalize_to_date(value: Union[str, date, datetime, None]) -> Optional[date]:
    if value is None:
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if isinstance(value, datetime):
        return value.date()
    if not isinstance(value, str):
        return None
    s = " ".join(value.strip().split())
    if s == "":
        return None
    fmts = ["%Y-%m-%d", "%d %b %Y", "%d/%m/%Y", "%d %B %Y", "%d-%m-%Y", "%Y%m%d"]
    for fmt in fmts:
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    # tolérance pour formats jour/mois à un chiffre
    try:
        parts = s.split('/')
        if len(parts) == 3:
            d, m, y = parts
            d = d.zfill(2); m = m.zfill(2)
            return datetime.strptime(f"{d}/{m}/{y}", "%d/%m/%Y").date()
    except Exception:
        pass
    return None

def calcul_age(birth_val: Union[str, date, datetime, None],
                death_val: Union[str, date, datetime, None]=None,
                ref_date: Optional[date]=None) -> Optional[int]:
    birth = normalize_to_date(birth_val)
    if birth is None:
        return None
    death = normalize_to_date(death_val) if death_val is not None else None
    if ref_date is None:
        ref_date = date.today()
    ref = death or ref_date
    if birth > ref:
        return None
    age = ref.year - birth.year - ((ref.month, ref.day) < (birth.month, birth.day))
    return age

