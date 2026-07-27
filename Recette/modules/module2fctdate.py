from datetime import date
import datetime as dt
from typing import Optional, Union
import locale

def normalize_to_date(value: Union[str, date, dt.datetime, None]) -> Optional[date]:
    if value is None:
        return None
    # si c'est déjà une date (mais pas datetime) on la renvoie
    if isinstance(value, date) and not isinstance(value, dt.datetime):
        return value

    if isinstance(value, dt.datetime):
        return value.date()

    if not isinstance(value, str):
        return None

    s = " ".join(value.strip().split())
    if s == "":
        return None

    fmts = ["%Y-%m-%d", "%d %b %Y", "%d/%m/%Y", "%d %B %Y", "%d-%m-%Y", "%Y%m%d"]
    for fmt in fmts:
        try:
            return dt.datetime.strptime(s, fmt).date()
        except ValueError:
            continue

    # tolérance pour formats jour/mois à un chiffre (ex: 1/1/1980)
    try:
        parts = s.split('/')
        if len(parts) == 3:
            d, m, y = parts
            d = d.zfill(2); m = m.zfill(2)
            return dt.datetime.strptime(f"{d}/{m}/{y}", "%d/%m/%Y").date()
    except Exception:
        pass

    return None

def calcul_age(birth_val: Union[str, date, dt.datetime, None],
                death_val: Union[str, date, dt.datetime, None]=None,
                ref_date: Optional[date]=None) -> Optional[int]:
    birth = normalize_to_date(birth_val)
    if birth is None:
        return None
    death = normalize_to_date(death_val) if death_val is not None else None
    if ref_date is None:
        ref_date = dt.date.today()
    ref = death or ref_date
    if birth > ref:
        return None
    age = ref.year - birth.year - ((ref.month, ref.day) < (birth.month, birth.day))
    return age

def get_weekday(date_value, lang="fr", short=False):
    """
    Renvoie le nom du jour de la semaine pour une date donnée.
    - date_value : objet datetime.date ou chaîne 'YYYY-MM-DD' ou 'DD/MM/YYYY'
    - lang : code langue ('fr', 'en', 'pl', etc.)
    - short : si True => version abrégée (ex: 'lun.')
    """
    # --- 1️⃣ Convertir la date en datetime.date ---
    if isinstance(date_value, str):
        for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d %b %Y", "%d %B %Y"):
            try:
                date_value = dt.datetime.strptime(date_value, fmt).date()
                break
            except ValueError:
                continue
        else:
            return None  # format inconnu
    elif not isinstance(date_value, dt.date):
        return None

    # --- 2️⃣ Dictionnaires de traduction manuelle ---
    weekdays = {
        "fr": {
            0: ("lundi", "lun."),
            1: ("mardi", "mar."),
            2: ("mercredi", "mer."),
            3: ("jeudi", "jeu."),
            4: ("vendredi", "ven."),
            5: ("samedi", "sam."),
            6: ("dimanche", "dim."),
        },
        "en": {
            0: ("Monday", "Mon."),
            1: ("Tuesday", "Tue."),
            2: ("Wednesday", "Wed."),
            3: ("Thursday", "Thu."),
            4: ("Friday", "Fri."),
            5: ("Saturday", "Sat."),
            6: ("Sunday", "Sun."),
        },
        "pl": {
            0: ("poniedziałek", "pon."),
            1: ("wtorek", "wto."),
            2: ("środa", "śr."),
            3: ("czwartek", "czw."),
            4: ("piątek", "pt."),
            5: ("sobota", "sob."),
            6: ("niedziela", "nie."),
        },
    }

    # --- 3️⃣ Récupération du jour ---
    day_index = date_value.weekday()  # 0 = lundi
    lang_data = weekdays.get(lang, weekdays["fr"])
    full, abbr = lang_data.get(day_index, ("", ""))

    return abbr if short else full


