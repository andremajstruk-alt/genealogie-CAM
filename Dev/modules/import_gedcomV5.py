# modules/import_gedcomV5.py
"""
Import GEDCOM v5
================
Nouveautes vs v4 :
  - Correction du decodage des evenements generiques EVEN
    Le sous-tag TYPE "CODE: description" est maintenant parse correctement
    ex: "EVEN / TYPE VEND: vendredi" -> event_code=VEND, description=vendredi
  - Le vrai code evenement est toujours utilise (jamais "EVEN" generique)

Herite de v4 :
  - Detection intelligente des doublons (personnes ET familles)
  - Scoring de confiance : CERTAIN / PROBABLE / DIFFERENT
  - Dialog interactif pour les cas PROBABLE
  - Tracabilite : colonne gedcom_pointer dans persons
  - Migration douce integree

Scores :
  Individus :
    nom identique          +40
    prenom identique       +30
    date exacte identique  +30
    date partielle proche  +15
    date absente des deux  +10
    ─────────────────────────
    >= 90  -> CERTAIN  -> ignorer silencieusement
    60-89  -> PROBABLE -> dialog utilisateur
    < 60   -> DIFFERENT -> injecter

  Familles :
    pere_id identique      +50
    mere_id identique      +50
    ─────────────────────────
    >= 90  -> CERTAIN  -> ignorer
    50-89  -> PROBABLE -> dialog
    < 50   -> DIFFERENT -> injecter
"""

import re
import sqlite3
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import Optional
from gedcom.element.individual import IndividualElement
from gedcom.parser import Parser


# ==============================================================================
#  CODES GEDCOM STANDARD
# ==============================================================================
GEDCOM_STANDARD_CODES = {
    "BIRT","CHR","DEAT","BURI","CREM","ADOP","BAPM","BARM","BASM","BLES",
    "CHRA","CONF","FCOM","ORDN","NATU","EMIG","IMMI","CENS","PROB","WILL",
    "GRAD","RETI","EVEN","CAST","DSCR","EDUC","IDNO","NATI","NCHI","NMR",
    "OCCU","PROP","RELI","RESI","SSN","TITL","ANUL","DIV","DIVF","ENGA",
    "MARB","MARC","MARR","MARL","MARS","SLGS",
}

TAGS_NON_EVENEMENTS = {
    "NAME","SEX","FAMS","FAMC","NOTE","SOUR","OBJE","CHAN","RIN","REFN",
    "AFN","RFN","SUBM","ALIA","ANCI","DESI","HUSB","WIFE","CHIL","NCHI",
    "_UID","_FSFTID",
}

TAGS_EVENEMENTS_FAMILLE = {
    "MARR","DIV","DIVF","ANUL","ENGA","CENS","MARB","MARC","MARL","MARS",
    "SLGS","EVEN",
}

# Seuils de score
SEUIL_CERTAIN  = 90
SEUIL_PROBABLE = 60


# ==============================================================================
#  MIGRATION DOUCE
# ==============================================================================

def _migration_douce(cursor: sqlite3.Cursor) -> None:
    """Ajoute les colonnes/tables manquantes sans casser l'existant."""
    # gedcom_pointer dans persons
    try:
        cursor.execute("ALTER TABLE persons ADD COLUMN gedcom_pointer TEXT")
    except Exception:
        pass

    # Index sur gedcom_pointer pour recherche rapide
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_persons_gedcom_pointer
        ON persons(gedcom_pointer)
    """)

    # Table places
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS places (
            id  INTEGER PRIMARY KEY AUTOINCREMENT,
            nom TEXT NOT NULL UNIQUE
        )
    """)

    # Table misc_data (informations diverses libres, ex: anciennes notes "Description : ...")
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS misc_data (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            texte TEXT NOT NULL UNIQUE
        )
    """)

    # Table event_types
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS event_types (
            code        TEXT PRIMARY KEY,
            label       TEXT,
            description TEXT
        )
    """)

    # Colonnes avancees dans events
    for col, defn in [
        ("date_type",  "TEXT DEFAULT 'normal'"),
        ("date_libre", "TEXT"),
        ("place_id",   "INTEGER"),
        ("misc_id",    "INTEGER"),
        ("certitude",  "TEXT DEFAULT '1'"),
        ("sensible",   "INTEGER DEFAULT 0"),
    ]:
        try:
            cursor.execute(f"ALTER TABLE events ADD COLUMN {col} {defn}")
        except Exception:
            pass


# ==============================================================================
#  HELPERS
# ==============================================================================

def _upsert_place(cursor: sqlite3.Cursor, nom: str) -> Optional[int]:
    if not nom or not nom.strip():
        return None
    nom = nom.strip()
    cursor.execute("SELECT id FROM places WHERE nom = ?", (nom,))
    row = cursor.fetchone()
    if row:
        return row[0]
    cursor.execute("INSERT INTO places (nom) VALUES (?)", (nom,))
    return cursor.lastrowid


def _get_known_codes(cursor: sqlite3.Cursor) -> set:
    try:
        cursor.execute("SELECT code FROM gedcom_events")
        return {row[0] for row in cursor.fetchall()}
    except Exception:
        return set()


def _upsert_misc(cursor: sqlite3.Cursor, texte: Optional[str]) -> Optional[int]:
    """
    Retourne l'id de l'info diverse (table misc_data).
    Cree la ligne si le texte est nouveau, retourne None si texte vide.
    Symetrique de _upsert_place.
    """
    if not texte or not texte.strip():
        return None
    texte = texte.strip()
    cursor.execute("SELECT id FROM misc_data WHERE texte = ?", (texte,))
    row = cursor.fetchone()
    if row:
        return row[0]
    cursor.execute("INSERT INTO misc_data (texte) VALUES (?)", (texte,))
    return cursor.lastrowid


# Préfixe "Description :" (ou variantes de casse/espacement) en tête d'une NOTE.
# Ex. matché : "Description : x", "description: x", "DESCRIPTION   :x"
_RE_PREFIXE_DESCRIPTION = re.compile(r"^\s*description\s*:\s*", re.IGNORECASE)

# Marqueur "sensitive:0" / "sensitive:1" dans une NOTE.
# Insensible a la casse : la donnee reelle utilise "Sensitive:0" (S majuscule).
_RE_SENSITIVE = re.compile(r"^sensitive:([01])$", re.IGNORECASE)


def _extraire_evenement(child_element) -> dict:
    """
    Extrait les sous-champs d'un element GEDCOM representant un evenement.

    Gestion speciale du tag EVEN generique :
      Le sous-tag TYPE contient le vrai code et une description optionnelle.
      Formats possibles :
        "VEND: vendredi"   -> code=VEND, description=vendredi
        "AGEM: Age mariage" -> code=AGEM, description=Age mariage
        "CONFIRMATION"     -> code=CONFIRMATION, description=None

    Gestion speciale du prefixe "Description : " dans une NOTE :
      Certaines NOTE du fichier source commencent par "Description : <texte>".
      Le mot "Description" fait partie du texte libre saisi par l'utilisateur,
      ce n'est pas une cle structurelle GEDCOM. On le retire et on route le
      texte nettoye vers misc_text (destine a la table misc_data), plutot que
      vers la description structurelle de l'evenement (events.description).

    Gestion speciale du marqueur "sensitive:0" / "sensitive:1" dans une NOTE :
      Format fixe, sans variante de casse/espacement. C'est une valeur
      structurelle (booleen) destinee a events.sensible, pas du texte libre.
      Chaque NOTE est examinee independamment : une NOTE "sensitive:1" ne doit
      pas empecher la detection d'une autre NOTE "Description : ..." sur le
      meme evenement.

    Retourne un dict :
        date               : valeur du tag DATE
        place              : valeur du tag PLAC
        description        : description structurelle (issue du TYPE), pour events.description
        misc_text          : texte libre nettoye du prefixe "Description :", pour misc_data
        sensible           : 0/1 si une NOTE "sensitive:X" a ete trouvee, sinon None
        event_code_override: vrai code extrait du TYPE (None si pas de TYPE)
    """
    date_val     = None
    place_val    = None
    desc_val     = None
    misc_val     = None
    sensible_val = None
    type_val     = None   # contenu brut du sous-tag TYPE

    for sub in child_element.get_child_elements():
        tag = sub.get_tag()
        val = (sub.get_value() or "").strip()
        if tag == "DATE" and val:
            date_val = val
        elif tag == "PLAC" and val:
            place_val = val
        elif tag == "TYPE" and val:
            type_val = val
        elif tag == "NOTE" and val:
            m_sensitive = _RE_SENSITIVE.match(val)
            if m_sensitive:
                # Marqueur structurel : ne consomme pas le slot description/misc,
                # pour permettre a une autre NOTE du meme evenement d'etre traitee.
                sensible_val = int(m_sensitive.group(1))
            elif not desc_val and not misc_val:
                if _RE_PREFIXE_DESCRIPTION.match(val):
                    # Texte libre "Description : ..." -> misc_data, prefixe retire
                    misc_val = _RE_PREFIXE_DESCRIPTION.sub("", val).strip()
                else:
                    desc_val = val

    # Valeur directe du tag lui-meme (ex: 1 OCCU Boulanger)
    direct = (child_element.get_value() or "").strip()
    if direct and not desc_val and not misc_val:
        if _RE_PREFIXE_DESCRIPTION.match(direct):
            misc_val = _RE_PREFIXE_DESCRIPTION.sub("", direct).strip()
        else:
            desc_val = direct

    # --- Parser le TYPE ---
    # Format attendu : "CODE: description" ou juste "CODE"
    event_code_override = None
    if type_val:
        if ":" in type_val:
            parts               = type_val.split(":", 1)
            event_code_override = parts[0].strip().upper()
            desc_from_type      = parts[1].strip()
            # La description du TYPE complete celle de la NOTE
            if desc_from_type and not desc_val:
                desc_val = desc_from_type
        else:
            # Pas de ":" : tout est le code
            event_code_override = type_val.strip().upper()

    return {
        "date":               date_val,
        "place":              place_val,
        "description":        desc_val,
        "misc_text":          misc_val,
        "sensible":           sensible_val,
        "event_code_override": event_code_override,
    }


def _inserer_evenement(cursor, event_code, event_type, date_val,
                       place_id, description, person_id=None,
                       family_id=None, role="Principal", event_order=0,
                       misc_id=None, sensible=None):
    """
    Architecture v9 : events = entite autonome + event_ref = lien.
    """
    # 1. Evenement autonome
    if sensible is None:
        sensible = 0
    cursor.execute("""
        INSERT INTO events (event_code, type, date, place_id, description, misc_id, sensible)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (event_code, event_type, date_val, place_id, description, misc_id, sensible))
    event_id = cursor.lastrowid

    # 2. Reference personne / famille
    cursor.execute("""
        INSERT INTO event_ref (event_id, person_id, family_id, role, event_order)
        VALUES (?, ?, ?, ?, ?)
    """, (event_id, person_id, family_id, role, event_order))


# ==============================================================================
#  MOTEUR DE SCORING — INDIVIDUS
# ==============================================================================

def _parser_individu(element) -> dict:
    """Extrait les champs de base d'un element GEDCOM individu."""
    data = {"first_name": "?", "last_name": "", "gender": "U",
            "birth_date": None, "death_date": None}
    for child in element.get_child_elements():
        tag = child.get_tag()
        if tag == "NAME":
            parts = child.get_value().split("/")
            data["first_name"] = parts[0].strip() or "?"
            data["last_name"]  = parts[1].strip() if len(parts) > 1 else ""
        elif tag == "SEX":
            g = (child.get_value() or "").strip().upper()
            data["gender"] = g if g in ("M", "F") else "U"
        elif tag == "BIRT":
            dates = [c for c in child.get_child_elements() if c.get_tag() == "DATE"]
            if dates:
                data["birth_date"] = dates[0].get_value()
        elif tag == "DEAT":
            dates = [c for c in child.get_child_elements() if c.get_tag() == "DATE"]
            if dates:
                data["death_date"] = dates[0].get_value()
    return data


def _score_individu(candidat: tuple, data: dict) -> int:
    """
    Calcule le score de similarite entre un candidat en base et les donnees GEDCOM.
    candidat = (id, first_name, last_name, birth_date)
    """
    _, fn, ln, birth = candidat
    score = 0

    # Nom
    if (ln or "").strip().upper() == (data["last_name"] or "").strip().upper():
        score += 40

    # Prenom
    if (fn or "").strip().upper() == (data["first_name"] or "").strip().upper():
        score += 30

    # Date de naissance
    date_base   = (birth or "").strip()
    date_gedcom = (data["birth_date"] or "").strip()

    if date_base and date_gedcom:
        if date_base.upper() == date_gedcom.upper():
            score += 30          # date exacte identique
        elif _annee(date_base) and _annee(date_base) == _annee(date_gedcom):
            score += 15          # meme annee seulement
    elif not date_base and not date_gedcom:
        score += 10              # les deux absentes, on ne peut pas trancher

    return score


def _annee(date_str: str) -> Optional[str]:
    """Extrait l'annee d'une chaine de date GEDCOM (ex: '01 JAN 1850' -> '1850')."""
    if not date_str:
        return None
    parts = date_str.strip().split()
    for p in reversed(parts):
        if p.isdigit() and len(p) == 4:
            return p
    return None


def _chercher_doublons_individu(cursor: sqlite3.Cursor,
                                data: dict) -> list[tuple]:
    """
    Recherche les candidats potentiels dans persons.
    Filtre large sur nom + prenom pour limiter les comparaisons.
    Retourne une liste de (id, first_name, last_name, birth_date, score).
    """
    cursor.execute("""
        SELECT id, first_name, last_name, birth_date
        FROM persons
        WHERE UPPER(last_name)  = UPPER(?)
          AND UPPER(first_name) = UPPER(?)
    """, (data["last_name"], data["first_name"]))
    candidats = cursor.fetchall()

    resultats = []
    for c in candidats:
        score = _score_individu(c, data)
        if score >= SEUIL_PROBABLE:
            resultats.append((*c, score))

    # Trier par score decroissant
    resultats.sort(key=lambda x: x[-1], reverse=True)
    return resultats


# ==============================================================================
#  MOTEUR DE SCORING — FAMILLES
# ==============================================================================

def _score_famille(candidat: tuple, father_id, mother_id) -> int:
    """
    candidat = (id, father_id, mother_id)
    """
    _, f_id, m_id = candidat
    score = 0
    if father_id and f_id == father_id:
        score += 50
    if mother_id and m_id == mother_id:
        score += 50
    return score


def _chercher_doublons_famille(cursor: sqlite3.Cursor,
                               father_id, mother_id) -> list[tuple]:
    """Recherche les familles candidates avec le meme pere ou la meme mere."""
    conditions = []
    params     = []
    if father_id:
        conditions.append("father_id = ?")
        params.append(father_id)
    if mother_id:
        conditions.append("mother_id = ?")
        params.append(mother_id)
    if not conditions:
        return []

    cursor.execute(f"""
        SELECT id, father_id, mother_id FROM families
        WHERE {" OR ".join(conditions)}
    """, params)
    candidats = cursor.fetchall()

    resultats = []
    for c in candidats:
        score = _score_famille(c, father_id, mother_id)
        if score >= SEUIL_PROBABLE:
            resultats.append((*c, score))

    resultats.sort(key=lambda x: x[-1], reverse=True)
    return resultats


# ==============================================================================
#  DIALOG DOUBLON — INDIVIDU
# ==============================================================================

class DialogDoublonIndividu(tk.Toplevel):
    """
    Affiche cote a cote la fiche GEDCOM et le meilleur candidat en base.
    L'utilisateur choisit : meme personne / personne differente / ignorer tout.
    """

    def __init__(self, parent, data_gedcom: dict, candidat: tuple,
                 gedcom_pointer: str):
        super().__init__(parent)
        self.title("Doublon possible - Individu")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        # Resultat : 'same' | 'different' | 'skip_all'
        self.result = "different"

        self._build(data_gedcom, candidat, gedcom_pointer)
        self.wait_window()

    def _build(self, data: dict, candidat: tuple, pointer: str):
        cid, fn, ln, birth, score = candidat

        frm = ttk.Frame(self, padding=16)
        frm.pack(fill="both", expand=True)

        # Titre
        ttk.Label(frm,
                  text=f"Doublon possible detecte  (score : {score}/100)",
                  font=("Arial", 10, "bold")).grid(
            row=0, column=0, columnspan=3, pady=(0, 12))

        # En-tetes
        ttk.Label(frm, text="Fichier GEDCOM",
                  font=("Arial", 9, "bold"), foreground="#2c5f8a").grid(
            row=1, column=0, padx=20, sticky="w")
        ttk.Label(frm, text="En base",
                  font=("Arial", 9, "bold"), foreground="#8a2c2c").grid(
            row=1, column=2, padx=20, sticky="w")

        ttk.Separator(frm, orient="vertical").grid(
            row=1, column=1, rowspan=6, sticky="ns", padx=8)

        # Lignes de comparaison
        lignes = [
            ("Pointeur",  pointer,                    f"#{cid}"),
            ("Prenom",    data["first_name"] or "",   fn or ""),
            ("Nom",       data["last_name"] or "",    ln or ""),
            ("Naissance", data["birth_date"] or "?",  birth or "?"),
            ("Genre",     data["gender"] or "?",      ""),
        ]
        for i, (label, val_g, val_b) in enumerate(lignes, start=2):
            ttk.Label(frm, text=f"{label} :",
                      font=("Arial", 9, "italic")).grid(
                row=i, column=0, sticky="e", padx=(20, 4), pady=2)
            ttk.Label(frm, text=val_g,
                      font=("Arial", 10, "bold")).grid(
                row=i, column=0, sticky="w", padx=(90, 0), pady=2)
            ttk.Label(frm, text=val_b,
                      font=("Arial", 10, "bold")).grid(
                row=i, column=2, sticky="w", padx=20, pady=2)

        # Boutons
        btn_frm = ttk.Frame(frm)
        btn_frm.grid(row=8, column=0, columnspan=3, pady=(20, 0))

        ttk.Button(btn_frm, text="✅ C'est le meme individu",
                   command=self._same).pack(side="left", padx=6)
        ttk.Button(btn_frm, text="➕ C'est un individu different",
                   command=self._different).pack(side="left", padx=6)
        ttk.Button(btn_frm, text="⏭ Ignorer ce fichier",
                   command=self._skip_all).pack(side="left", padx=6)

    def _same(self):
        self.result = "same"
        self.destroy()

    def _different(self):
        self.result = "different"
        self.destroy()

    def _skip_all(self):
        self.result = "skip_all"
        self.destroy()


# ==============================================================================
#  DIALOG DOUBLON — FAMILLE
# ==============================================================================

class DialogDoublonFamille(tk.Toplevel):

    def __init__(self, parent, father_id, mother_id,
                 candidat: tuple, cursor: sqlite3.Cursor):
        super().__init__(parent)
        self.title("Doublon possible - Famille")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.result = "different"
        self._build(father_id, mother_id, candidat, cursor)
        self.wait_window()

    def _build(self, father_id, mother_id, candidat, cursor):
        cid, f_id, m_id, score = candidat

        def nom_personne(pid):
            if not pid:
                return "Inconnu"
            cursor.execute(
                "SELECT first_name, last_name FROM persons WHERE id=?", (pid,))
            row = cursor.fetchone()
            return f"{row[0]} {row[1]}" if row else f"#{pid}"

        frm = ttk.Frame(self, padding=16)
        frm.pack(fill="both", expand=True)

        ttk.Label(frm,
                  text=f"Famille deja presente en base ?  (score : {score}/100)",
                  font=("Arial", 10, "bold")).grid(
            row=0, column=0, columnspan=3, pady=(0, 12))

        ttk.Label(frm, text="GEDCOM",
                  font=("Arial", 9, "bold"), foreground="#2c5f8a").grid(
            row=1, column=0, padx=20, sticky="w")
        ttk.Label(frm, text="En base",
                  font=("Arial", 9, "bold"), foreground="#8a2c2c").grid(
            row=1, column=2, padx=20, sticky="w")

        ttk.Separator(frm, orient="vertical").grid(
            row=1, column=1, rowspan=4, sticky="ns", padx=8)

        lignes = [
            ("Pere",  nom_personne(father_id), nom_personne(f_id)),
            ("Mere",  nom_personne(mother_id), nom_personne(m_id)),
            ("ID",    "nouveau",               f"#{cid}"),
        ]
        for i, (label, val_g, val_b) in enumerate(lignes, start=2):
            ttk.Label(frm, text=f"{label} :").grid(
                row=i, column=0, sticky="e", padx=(20, 4), pady=2)
            ttk.Label(frm, text=val_g,
                      font=("Arial", 10, "bold")).grid(
                row=i, column=0, sticky="w", padx=(60, 0))
            ttk.Label(frm, text=val_b,
                      font=("Arial", 10, "bold")).grid(
                row=i, column=2, sticky="w", padx=20)

        btn_frm = ttk.Frame(frm)
        btn_frm.grid(row=6, column=0, columnspan=3, pady=(20, 0))

        ttk.Button(btn_frm, text="✅ Meme famille",
                   command=self._same).pack(side="left", padx=6)
        ttk.Button(btn_frm, text="➕ Famille differente",
                   command=self._different).pack(side="left", padx=6)
        ttk.Button(btn_frm, text="⏭ Ignorer ce fichier",
                   command=self._skip_all).pack(side="left", padx=6)

    def _same(self):      self.result = "same";      self.destroy()
    def _different(self): self.result = "different"; self.destroy()
    def _skip_all(self):  self.result = "skip_all";  self.destroy()


# ==============================================================================
#  INSERTION INDIVIDU
# ==============================================================================

def inserer_individu(cursor: sqlite3.Cursor, element,
                     known_codes: set,
                     tk_parent,
                     stats: dict) -> tuple[Optional[int], bool]:
    """
    Insere un individu apres detection de doublons.

    Retourne (db_id, stop_import) :
      - db_id      : id en base (existant ou nouveau), None si erreur
      - stop_import: True si l'utilisateur veut arreter l'import
    """
    gedcom_pointer = element.get_pointer()
    data = _parser_individu(element)

    # --- Detection de doublon ---
    candidats = _chercher_doublons_individu(cursor, data)

    if candidats:
        meilleur = candidats[0]
        score    = meilleur[-1]

        if score >= SEUIL_CERTAIN:
            # CERTAIN : on reutilise l'existant silencieusement
            db_id = meilleur[0]
            stats["doublons_certains"] += 1
            print(f"  ↩ doublon certain (score={score}) "
                  f"→ reutilise #{db_id}")
            return db_id, False

        else:
            # PROBABLE : dialog utilisateur
            stats["doublons_probables"] += 1
            dlg = DialogDoublonIndividu(
                tk_parent, data, meilleur, gedcom_pointer)

            if dlg.result == "same":
                db_id = meilleur[0]
                print(f"  ↩ utilisateur : meme personne → #{db_id}")
                return db_id, False

            elif dlg.result == "skip_all":
                return None, True   # stop import

            # else "different" : on continue et on insere

    # --- Insertion ---
    cursor.execute("""
        INSERT INTO persons
            (first_name, last_name, gender, birth_date, death_date, gedcom_pointer)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (data["first_name"], data["last_name"], data["gender"],
          data["birth_date"], data["death_date"], gedcom_pointer))
    db_id = cursor.lastrowid
    stats["persons"] += 1

    print(f"  → personne #{db_id} : {data['first_name']} {data['last_name']} "
          f"({data['gender']}) {data['birth_date'] or ''}")

    # --- Evenements ---
    order = 0
    for child in element.get_child_elements():
        tag = child.get_tag()
        if tag in TAGS_NON_EVENEMENTS:
            continue

        ev = _extraire_evenement(child)

        # Determiner le vrai code evenement :
        # - tag EVEN generique -> utiliser event_code_override issu du TYPE
        # - autre tag          -> le tag lui-meme est le code
        if tag == "EVEN" and ev.get("event_code_override"):
            real_code = ev["event_code_override"]   # ex: VEND, AGEM, SAME
        else:
            real_code = tag                          # ex: BIRT, OCCU, RESI

        is_std     = (real_code in GEDCOM_STANDARD_CODES) or (real_code in known_codes)
        event_type = "gedcom" if is_std else "perso"
        place_id   = _upsert_place(cursor, ev["place"])
        misc_id    = _upsert_misc(cursor, ev.get("misc_text"))
        order += 1
        _inserer_evenement(cursor, real_code, event_type, ev["date"],
                           place_id, ev["description"],
                           person_id=db_id,
                           role="Principal", event_order=order,
                           misc_id=misc_id, sensible=ev.get("sensible"))
        stats["events"] += 1

    return db_id, False


# ==============================================================================
#  INSERTION FAMILLE
# ==============================================================================

def inserer_famille(cursor: sqlite3.Cursor, element,
                    indi_to_dbid: dict,
                    known_codes: set,
                    tk_parent,
                    stats: dict) -> tuple[Optional[int], bool]:
    """
    Insere une famille apres detection de doublons.
    Retourne (family_id, stop_import).
    """
    father_id = mother_id = None
    children  = []

    for child in element.get_child_elements():
        tag = child.get_tag()
        if tag == "HUSB":
            father_id = indi_to_dbid.get(child.get_value().strip())
        elif tag == "WIFE":
            mother_id = indi_to_dbid.get(child.get_value().strip())
        elif tag == "CHIL":
            cid = indi_to_dbid.get(child.get_value().strip())
            if cid:
                children.append(cid)

    # --- Detection doublon famille ---
    candidats = _chercher_doublons_famille(cursor, father_id, mother_id)

    if candidats:
        meilleur = candidats[0]
        score    = meilleur[-1]

        if score >= SEUIL_CERTAIN:
            family_id = meilleur[0]
            stats["doublons_certains"] += 1
            print(f"  ↩ famille doublon certain (score={score}) → #{family_id}")
            # Ajouter quand meme les enfants manquants
            _ajouter_enfants_manquants(cursor, family_id, children)
            return family_id, False

        else:
            stats["doublons_probables"] += 1
            dlg = DialogDoublonFamille(
                tk_parent, father_id, mother_id, meilleur, cursor)

            if dlg.result == "same":
                family_id = meilleur[0]
                _ajouter_enfants_manquants(cursor, family_id, children)
                return family_id, False
            elif dlg.result == "skip_all":
                return None, True

    # --- Insertion ---
    cursor.execute(
        "INSERT INTO families (father_id, mother_id) VALUES (?, ?)",
        (father_id, mother_id))
    family_id = cursor.lastrowid
    stats["families"] += 1

    for child_id in children:
        cursor.execute(
            "INSERT INTO family_children (family_id, child_id) VALUES (?, ?)",
            (family_id, child_id))

    print(f"  → famille #{family_id} : "
          f"pere={father_id} mere={mother_id} enfants={children}")

    # --- Evenements de la famille ---
    order = 0
    for child in element.get_child_elements():
        tag = child.get_tag()
        if tag not in TAGS_EVENEMENTS_FAMILLE:
            continue

        ev = _extraire_evenement(child)

        # Meme logique que pour les individus :
        # EVEN generique -> lire le TYPE pour le vrai code
        if tag == "EVEN" and ev.get("event_code_override"):
            real_code = ev["event_code_override"]
        else:
            real_code = tag

        is_std     = (real_code in GEDCOM_STANDARD_CODES) or (real_code in known_codes)
        event_type = "gedcom" if is_std else "perso"
        place_id   = _upsert_place(cursor, ev["place"])
        misc_id    = _upsert_misc(cursor, ev.get("misc_text"))
        order += 1

        for pid in filter(None, [father_id, mother_id]):
            _inserer_evenement(cursor, real_code, event_type, ev["date"],
                               place_id, ev["description"],
                               person_id=pid, family_id=family_id,
                               role="Epoux", event_order=order,
                               misc_id=misc_id, sensible=ev.get("sensible"))
            stats["events"] += 1

    return family_id, False


def _ajouter_enfants_manquants(cursor: sqlite3.Cursor,
                               family_id: int, children: list):
    """Ajoute les enfants qui ne sont pas encore dans la famille."""
    cursor.execute(
        "SELECT child_id FROM family_children WHERE family_id=?", (family_id,))
    existants = {row[0] for row in cursor.fetchall()}
    for child_id in children:
        if child_id not in existants:
            cursor.execute(
                "INSERT INTO family_children (family_id, child_id) VALUES (?,?)",
                (family_id, child_id))


# ==============================================================================
#  FONCTION PRINCIPALE
# ==============================================================================

def import_gedcom(file_path: str, db_path: str,
                  tk_parent=None) -> dict:
    """
    Importe un fichier GEDCOM avec detection intelligente des doublons.

    tk_parent : fenetre Tk parente pour les dialogs.
                Si None, un Tk() minimal est cree.
    """
    # Fenetre Tk de support si pas de parent
    _own_root = False
    if tk_parent is None:
        tk_parent = tk.Tk()
        tk_parent.withdraw()
        _own_root = True

    parser = Parser()
    parser.parse_file(file_path)
    root_elements = parser.get_root_child_elements()

    conn   = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("PRAGMA foreign_keys = OFF")   # gere manuellement

    _migration_douce(cursor)
    conn.commit()

    known_codes = _get_known_codes(cursor)

    stats = {
        "persons":           0,
        "families":          0,
        "events":            0,
        "places":            0,
        "doublons_certains": 0,
        "doublons_probables":0,
        "skipped":           0,
    }

    indi_to_dbid: dict = {}
    stop = False

    print(f"\n{'='*60}")
    print(f"Import GEDCOM v5 : {file_path}")
    print(f"{'='*60}")

    # --- Passe 1 : individus ---
    print("\n[1/2] Import des individus...")
    for element in root_elements:
        if stop:
            break
        if not isinstance(element, IndividualElement):
            continue
        gedcom_id = element.get_pointer()
        try:
            db_id, stop = inserer_individu(
                cursor, element, known_codes, tk_parent, stats)
            if db_id:
                indi_to_dbid[gedcom_id] = db_id
            conn.commit()
        except Exception as e:
            conn.rollback()
            print(f"  ⚠ Erreur individu {gedcom_id} : {e}")
            stats["skipped"] += 1

    # --- Passe 2 : familles ---
    if not stop:
        print(f"\n[2/2] Import des familles...")
        for element in root_elements:
            if stop:
                break
            if element.get_tag() != "FAM":
                continue
            try:
                fam_id, stop = inserer_famille(
                    cursor, element, indi_to_dbid,
                    known_codes, tk_parent, stats)
                conn.commit()
            except Exception as e:
                conn.rollback()
                print(f"  ⚠ Erreur famille : {e}")
                stats["skipped"] += 1

    # Comptage lieux
    cursor.execute("SELECT COUNT(*) FROM places")
    row = cursor.fetchone()
    stats["places"] = row[0] if row else 0

    conn.close()

    if _own_root:
        tk_parent.destroy()

    print(f"\n{'='*60}")
    print(f"Import termine :")
    print(f"  Personnes inserees    : {stats['persons']}")
    print(f"  Familles inserees     : {stats['families']}")
    print(f"  Evenements inseres    : {stats['events']}")
    print(f"  Lieux                 : {stats['places']}")
    print(f"  Doublons certains     : {stats['doublons_certains']}")
    print(f"  Doublons soumis user  : {stats['doublons_probables']}")
    print(f"  Elements ignores      : {stats['skipped']}")
    print(f"{'='*60}\n")

    return stats


# ==============================================================================
#  MIGRATION BASE — a ajouter dans classDBMigrations.py
# ==============================================================================
"""
def migration_8(cursor):
    \"\"\"Version 8 — Ajout gedcom_pointer dans persons.\"\"\"
    try:
        cursor.execute("ALTER TABLE persons ADD COLUMN gedcom_pointer TEXT")
    except Exception:
        pass
    cursor.execute(\"\"\"
        CREATE INDEX IF NOT EXISTS idx_persons_gedcom_pointer
        ON persons(gedcom_pointer)
    \"\"\")

MIGRATIONS[8] = migration_8
SCHEMA_VERSION = 8
"""


# ==============================================================================
#  POINT D'ENTREE IHM
# ==============================================================================

def ouvrir_gedcom(db_name: str, tk_parent=None):
    """
    Selecteur de fichier + import + rapport final.
    Appele depuis le menu de l'application principale.
    """
    fichier = filedialog.askopenfilename(
        title="Ouvrir un fichier GEDCOM",
        filetypes=[("Fichiers GEDCOM", "*.ged"),
                   ("Tous les fichiers", "*.*")]
    )
    if not fichier:
        return

    try:
        stats = import_gedcom(fichier, db_name, tk_parent)
        messagebox.showinfo(
            "Import termine",
            f"Fichier : {fichier}\n\n"
            f"Personnes inserees    : {stats['persons']}\n"
            f"Familles inserees     : {stats['families']}\n"
            f"Evenements inseres    : {stats['events']}\n"
            f"Lieux                 : {stats['places']}\n"
            f"Doublons certains     : {stats['doublons_certains']}\n"
            f"Doublons soumis user  : {stats['doublons_probables']}\n"
            f"Elements ignores      : {stats['skipped']}"
        )
    except Exception as e:
        messagebox.showerror("Erreur d'import", str(e))
