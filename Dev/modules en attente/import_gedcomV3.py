# modules/import_gedcomV3.py
"""
Import GEDCOM v3
================
Importe depuis un fichier .ged :
  - Les individus  (persons)
  - Les familles   (families + family_children)
  - Les evenements (events) de chaque individu ET de chaque famille
  - Les lieux      (places) extraits du tag PLAC

Regles :
  - type = 'gedcom' si le code est present dans la table gedcom_events
  - type = 'perso'  sinon (evenement non standard)
  - Doublons ignores (INSERT OR IGNORE) : un re-import ne cree pas de doublon
  - Le lieu est stocke dans la table places (entite independante)
    et reference par place_id dans events
  - Les evenements de famille (MARR, DIV...) sont lies via family_id
"""

import sqlite3
from tkinter import filedialog, messagebox
from gedcom.element.individual import IndividualElement
from gedcom.parser import Parser


# ==============================================================================
#  CODES GEDCOM STANDARD (pour distinguer type='gedcom' vs type='perso')
#  Liste exhaustive des tags individuels et familiaux du standard GEDCOM 5.5.1
# ==============================================================================
GEDCOM_STANDARD_CODES = {
    # Evenements individuels
    "BIRT", "CHR",  "DEAT", "BURI", "CREM", "ADOP", "BAPM", "BARM",
    "BASM", "BLES", "CHRA", "CONF", "FCOM", "ORDN", "NATU", "EMIG",
    "IMMI", "CENS", "PROB", "WILL", "GRAD", "RETI", "EVEN",
    # Attributs individuels (traites comme evenements)
    "CAST", "DSCR", "EDUC", "IDNO", "NATI", "NCHI", "NMR",  "OCCU",
    "PROP", "RELI", "RESI", "SSN",  "TITL",
    # Evenements familiaux
    "ANUL", "CENS", "DIV",  "DIVF", "ENGA", "MARB", "MARC", "MARR",
    "MARL", "MARS", "SLGS",
}

# Tags a ignorer completement (ne sont pas des evenements)
TAGS_NON_EVENEMENTS = {
    "NAME", "SEX", "FAMS", "FAMC", "NOTE", "SOUR", "OBJE",
    "CHAN", "RIN",  "REFN", "AFN",  "RFN",  "SUBM", "ALIA",
    "ANCI", "DESI", "HUSB", "WIFE", "CHIL", "NCHI", "MARR",
    "_UID", "_FSFTID",
}

# Tags familiaux qui portent des evenements
TAGS_EVENEMENTS_FAMILLE = {
    "MARR", "DIV", "DIVF", "ANUL", "ENGA", "CENS",
    "MARB", "MARC", "MARL", "MARS", "SLGS", "EVEN",
}


# ==============================================================================
#  HELPERS
# ==============================================================================

def _upsert_place(cursor: sqlite3.Cursor, nom: str) -> int | None:
    """
    Retourne l'id du lieu dans la table places.
    Cree la ligne si elle n'existe pas encore.
    Retourne None si nom est vide.
    """
    if not nom or not nom.strip():
        return None
    nom = nom.strip()
    cursor.execute("SELECT id FROM places WHERE nom = ?", (nom,))
    row = cursor.fetchone()
    if row:
        return row[0]
    cursor.execute("INSERT INTO places (nom) VALUES (?)", (nom,))
    return cursor.lastrowid


def _get_known_gedcom_codes(cursor: sqlite3.Cursor) -> set:
    """
    Charge les codes connus depuis la table gedcom_events.
    Sert a enrichir GEDCOM_STANDARD_CODES avec les codes deja en base.
    """
    try:
        cursor.execute("SELECT code FROM gedcom_events")
        return {row[0] for row in cursor.fetchall()}
    except Exception:
        return set()


def _extraire_evenement(child_element) -> dict | None:
    """
    Extrait les sous-champs d'un element GEDCOM qui represente un evenement.
    Retourne un dict {date, place, description} ou None si rien d'utile.
    """
    date_val  = None
    place_val = None
    desc_val  = None

    for sub in child_element.get_child_elements():
        tag = sub.get_tag()
        val = sub.get_value().strip() if sub.get_value() else ""
        if tag == "DATE" and val:
            date_val = val
        elif tag == "PLAC" and val:
            place_val = val
        elif tag == "NOTE" and val:
            desc_val = val

    # Valeur directe du tag lui-meme (ex: OCCU Boulanger)
    direct_val = child_element.get_value().strip() if child_element.get_value() else ""
    if direct_val and not desc_val:
        desc_val = direct_val

    return {
        "date":        date_val,
        "place":       place_val,
        "description": desc_val,
    }


def _inserer_evenement(cursor: sqlite3.Cursor,
                       event_code: str,
                       event_type: str,          # 'gedcom' ou 'perso'
                       date_val,
                       place_id,
                       description,
                       person_id=None,
                       family_id=None,
                       is_couple: bool = False,
                       event_order: int = 0):
    """
    Insere un evenement dans la table events.
    INSERT OR IGNORE : si la combinaison (person_id/family_id, event_code, date)
    existe deja, on ignore silencieusement.
    """
    cursor.execute("""
        INSERT OR IGNORE INTO events
            (person_id, family_id, event_code, is_couple, type,
             date, place_id, description, event_order)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        person_id, family_id, event_code, int(is_couple), event_type,
        date_val, place_id, description, event_order,
    ))


# ==============================================================================
#  INSERT PERSON  (remplace la v2)
# ==============================================================================

def insert_person(cursor: sqlite3.Cursor, element,
                  known_codes: set) -> int:
    """
    Insere une personne et TOUS ses evenements.
    Retourne le db_id de la personne inseree.
    """
    data = {
        "first_name": "?",
        "last_name":  "",
        "gender":     "U",
        "birth_date": None,
        "death_date": None,
    }

    # --- Parcours 1 : extraire les champs de base (nom, sexe, dates) ---
    for child in element.get_child_elements():
        tag = child.get_tag()

        if tag == "NAME":
            parts = child.get_value().split("/")
            fn = parts[0].strip() if parts else ""
            ln = parts[1].strip() if len(parts) > 1 else ""
            data["first_name"] = fn if fn else "?"
            data["last_name"]  = ln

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

    # --- Insertion dans persons ---
    cursor.execute("""
        INSERT INTO persons (first_name, last_name, gender, birth_date, death_date)
        VALUES (?, ?, ?, ?, ?)
    """, (data["first_name"], data["last_name"], data["gender"],
          data["birth_date"], data["death_date"]))
    person_id = cursor.lastrowid

    print(f"  → personne #{person_id} : {data['first_name']} {data['last_name']} "
          f"({data['gender']}) {data['birth_date'] or ''}")

    # --- Parcours 2 : inserer les evenements ---
    order = 0
    for child in element.get_child_elements():
        tag = child.get_tag()

        # Ignorer les champs non-evenements
        if tag in TAGS_NON_EVENEMENTS:
            continue

        # Determiner si c'est un evenement connu
        is_gedcom_standard = (tag in GEDCOM_STANDARD_CODES) or (tag in known_codes)
        event_type = "gedcom" if is_gedcom_standard else "perso"

        ev = _extraire_evenement(child)
        place_id = _upsert_place(cursor, ev["place"]) if ev["place"] else None

        order += 1
        _inserer_evenement(
            cursor,
            event_code  = tag,
            event_type  = event_type,
            date_val    = ev["date"],
            place_id    = place_id,
            description = ev["description"],
            person_id   = person_id,
            is_couple   = False,
            event_order = order,
        )
        if ev["date"] or ev["place"] or ev["description"]:
            print(f"     evt {tag} ({event_type}) : {ev['date'] or ''} "
                  f"| {ev['place'] or ''} | {ev['description'] or ''}")

    return person_id


# ==============================================================================
#  INSERT FAMILY  (remplace la v2)
# ==============================================================================

def insert_family(cursor: sqlite3.Cursor, element,
                  indi_to_dbid: dict, known_codes: set) -> int:
    """
    Insere une famille (parents + enfants) et ses evenements familiaux.
    Retourne le db_id de la famille inseree.
    """
    father_id = None
    mother_id = None
    children  = []

    for child in element.get_child_elements():
        tag = child.get_tag()
        if tag == "HUSB":
            ref = child.get_value().strip()
            father_id = indi_to_dbid.get(ref)
        elif tag == "WIFE":
            ref = child.get_value().strip()
            mother_id = indi_to_dbid.get(ref)
        elif tag == "CHIL":
            ref = child.get_value().strip()
            cid = indi_to_dbid.get(ref)
            if cid:
                children.append(cid)

    # Inserer la famille
    cursor.execute(
        "INSERT INTO families (father_id, mother_id) VALUES (?, ?)",
        (father_id, mother_id)
    )
    family_id = cursor.lastrowid

    # Inserer les enfants
    for child_id in children:
        cursor.execute(
            "INSERT INTO family_children (family_id, child_id) VALUES (?, ?)",
            (family_id, child_id)
        )

    print(f"  → famille #{family_id} : père={father_id} mère={mother_id} "
          f"enfants={children}")

    # --- Evenements de la famille ---
    # On lie l'evenement aux DEUX conjoints (person_id) ET a la famille (family_id)
    order = 0
    for child in element.get_child_elements():
        tag = child.get_tag()

        if tag not in TAGS_EVENEMENTS_FAMILLE:
            continue

        is_gedcom_standard = (tag in GEDCOM_STANDARD_CODES) or (tag in known_codes)
        event_type = "gedcom" if is_gedcom_standard else "perso"

        ev = _extraire_evenement(child)
        place_id = _upsert_place(cursor, ev["place"]) if ev["place"] else None

        order += 1

        # Inserer l'evenement lie a la famille
        _inserer_evenement(
            cursor,
            event_code  = tag,
            event_type  = event_type,
            date_val    = ev["date"],
            place_id    = place_id,
            description = ev["description"],
            family_id   = family_id,
            person_id   = father_id,   # reference au conjoint principal
            is_couple   = True,
            event_order = order,
        )

        # Si on a les deux conjoints, dupliquer l'evenement pour la mere
        # (pour qu'il apparaisse dans la fiche des deux personnes)
        if mother_id and father_id:
            _inserer_evenement(
                cursor,
                event_code  = tag,
                event_type  = event_type,
                date_val    = ev["date"],
                place_id    = place_id,
                description = ev["description"],
                family_id   = family_id,
                person_id   = mother_id,
                is_couple   = True,
                event_order = order,
            )

        print(f"     evt famille {tag} ({event_type}) : {ev['date'] or ''} "
              f"| {ev['place'] or ''}")

    return family_id


# ==============================================================================
#  FONCTION PRINCIPALE
# ==============================================================================

def import_gedcom(file_path: str, db_path: str = "genealogie.db") -> dict:
    """
    Importe un fichier GEDCOM complet dans la base SQLite.

    Retourne un dict de statistiques :
        {persons, families, events, places, skipped}
    """
    parser = Parser()
    parser.parse_file(file_path)
    root_elements = parser.get_root_child_elements()

    conn   = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Activer les foreign keys
    cursor.execute("PRAGMA foreign_keys = ON")

    # S'assurer que la colonne place_id existe dans events
    # (migration douce si la base vient de la v2)
    _migration_douce(cursor)

    # Charger les codes GEDCOM connus depuis la base
    known_codes = _get_known_gedcom_codes(cursor)

    stats = {"persons": 0, "families": 0, "events": 0, "places": 0, "skipped": 0}
    indi_to_dbid: dict = {}

    print(f"\n{'='*60}")
    print(f"Import GEDCOM : {file_path}")
    print(f"{'='*60}")

    # --- Passe 1 : individus ---
    print("\n[1/2] Import des individus...")
    for element in root_elements:
        if isinstance(element, IndividualElement):
            gedcom_id = element.get_pointer()
            try:
                db_id = insert_person(cursor, element, known_codes)
                indi_to_dbid[gedcom_id] = db_id
                stats["persons"] += 1
            except Exception as e:
                print(f"  ⚠ Erreur individu {gedcom_id} : {e}")
                stats["skipped"] += 1

    # --- Passe 2 : familles ---
    print(f"\n[2/2] Import des familles...")
    for element in root_elements:
        if element.get_tag() == "FAM":
            try:
                insert_family(cursor, element, indi_to_dbid, known_codes)
                stats["families"] += 1
            except Exception as e:
                print(f"  ⚠ Erreur famille : {e}")
                stats["skipped"] += 1

    # --- Comptage final ---
    cursor.execute("SELECT COUNT(*) FROM events WHERE rowid > 0")
    row = cursor.fetchone()
    stats["events"] = row[0] if row else 0

    cursor.execute("SELECT COUNT(*) FROM places")
    row = cursor.fetchone()
    stats["places"] = row[0] if row else 0

    conn.commit()
    conn.close()

    print(f"\n{'='*60}")
    print(f"Import termine :")
    print(f"  Personnes  : {stats['persons']}")
    print(f"  Familles   : {stats['families']}")
    print(f"  Evenements : {stats['events']}")
    print(f"  Lieux      : {stats['places']}")
    print(f"  Ignores    : {stats['skipped']}")
    print(f"{'='*60}\n")

    return stats


def _migration_douce(cursor: sqlite3.Cursor):
    """
    Ajoute les colonnes manquantes dans events si on tourne sur
    une base creee avec la v2 (qui n'avait pas place_id, date_type, etc.).
    Chaque ALTER est dans un try/except : si la colonne existe deja, on ignore.
    """
    colonnes_a_ajouter = [
        ("place_id",   "INTEGER"),
        ("date_type",  "TEXT DEFAULT 'normal'"),
        ("date_libre", "TEXT"),
        ("misc_id",    "INTEGER"),
        ("certitude",  "TEXT DEFAULT '1'"),
        ("sensible",   "INTEGER DEFAULT 0"),
    ]
    for col, col_type in colonnes_a_ajouter:
        try:
            cursor.execute(f"ALTER TABLE events ADD COLUMN {col} {col_type}")
        except Exception:
            pass  # colonne deja presente, on ignore

    # S'assurer que la table places existe
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS places (
            id  INTEGER PRIMARY KEY AUTOINCREMENT,
            nom TEXT NOT NULL UNIQUE
        )
    """)


# ==============================================================================
#  POINT D ENTREE DEPUIS L IHM  (remplace ouvrir_gedcom de la v2)
# ==============================================================================

def ouvrir_gedcom(db_name: str):
    """
    Ouvre un selecteur de fichier puis lance l'import.
    Affiche une boite de dialogue de resultat.
    Appele depuis le menu de l'application principale.
    """
    fichier = filedialog.askopenfilename(
        title="Ouvrir un fichier GEDCOM",
        filetypes=[("Fichiers GEDCOM", "*.ged"), ("Tous les fichiers", "*.*")]
    )
    if not fichier:
        return  # annulation

    try:
        stats = import_gedcom(fichier, db_name)
        messagebox.showinfo(
            "Import termine",
            f"Fichier : {fichier}\n\n"
            f"Personnes importees  : {stats['persons']}\n"
            f"Familles importees   : {stats['families']}\n"
            f"Evenements importes  : {stats['events']}\n"
            f"Lieux importes       : {stats['places']}\n"
            f"Elements ignores     : {stats['skipped']}"
        )
    except Exception as e:
        messagebox.showerror("Erreur d'import", str(e))
