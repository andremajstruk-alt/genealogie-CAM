import sqlite3
import os
import datetime
import json
from typing import Optional


# ======================================================
# ==========  CLASSE PERSON  ===========================
# ======================================================
class Person:
    def __init__(self, id, first_name, last_name, gender,
                 birth_date=None, birth_place=None,
                 death_date=None, death_place=None, occupation=None, note=None):
        self.id = id
        self.first_name = first_name
        self.last_name = last_name
        self.gender = gender
        self.birth_date = birth_date
        self.birth_place = birth_place
        self.death_date = death_date
        self.death_place = death_place
        self.occupation = occupation
        self.note = note

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    @property
    def is_alive(self):
        return self.death_date is None

    @property
    def birth_weekday(self):
        return self._get_weekday(self.birth_date)

    @property
    def birth_weekday_short(self):
        return self._get_weekday(self.birth_date, short=True)

    @staticmethod
    def _get_weekday(date_value, lang="fr", short=False):
        if not date_value:
            return None

        if isinstance(date_value, str):
            for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d %b %Y"):
                try:
                    date_value = datetime.datetime.strptime(date_value, fmt).date()
                    break
                except ValueError:
                    continue
            else:
                return None

        weekdays = {
            "fr": ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"],
            "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
            "pl": ["poniedziałek", "wtorek", "środa", "czwartek", "piątek", "sobota", "niedziela"]
        }
        short_days = {lang: [d[:3] + "." for d in days] for lang, days in weekdays.items()}
        day_index = date_value.weekday()
        return short_days.get(lang, short_days["fr"])[day_index] if short else weekdays.get(lang, weekdays["fr"])[day_index]

    def to_dict(self):
        return self.__dict__

    def __repr__(self):
        return f"Person({self.full_name}, id={self.id})"


# ======================================================
# ==========  CLASSE FAMILY  ===========================
# ======================================================
class Family:
    def __init__(self, id, father_id=None, mother_id=None, children=None):
        self.id = id
        self.father_id = father_id
        self.mother_id = mother_id
        self.children = children or []

    def add_child(self, child_id):
        if child_id not in self.children:
            self.children.append(child_id)

    def __repr__(self):
        return f"Family(id={self.id}, father={self.father_id}, mother={self.mother_id}, children={self.children})"


# ======================================================
# ==========  CLASSE EVENT  ============================
# ======================================================
class Event:
    def __init__(self, id, type, date=None, place=None, person_id=None, family_id=None, description=None):
        self.id = id
        self.type = type
        self.date = date
        self.place = place
        self.person_id = person_id
        self.family_id = family_id
        self.description = description

    def __repr__(self):
        who = f"Person {self.person_id}" if self.person_id else f"Family {self.family_id}"
        return f"Event({self.type}, {self.date}, {self.place}, {who})"


# ======================================================
# ==========  CLASSE DB ================================
# ======================================================
class DB:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.conn = None
        self.cursor = None

    # --- Connexion et gestion ---
    def connect(self):
        self.conn = sqlite3.connect(self.db_path)
        self.cursor = self.conn.cursor()

    def close(self):
        if self.conn:
            self.conn.close()
            self.conn = None
            self.cursor = None

    def commit(self):
        if self.conn:
            self.conn.commit()

    # --- Initialisation base ---
    def init_db(self):
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()

        # Table personnes
        cur.execute("""
        CREATE TABLE IF NOT EXISTS persons (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            gender TEXT CHECK(gender IN ('M','F','U')) DEFAULT 'U',
            birth_date TEXT,
            birth_place TEXT,
            death_date TEXT,
            death_place TEXT,
            occupation TEXT,
            note TEXT
        );
        """)

        # Table familles
        cur.execute("""
        CREATE TABLE IF NOT EXISTS families (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            father_id INTEGER,
            mother_id INTEGER,
            FOREIGN KEY(father_id) REFERENCES persons(id),
            FOREIGN KEY(mother_id) REFERENCES persons(id)
        );
        """)

        # Table enfants
        cur.execute("""
        CREATE TABLE IF NOT EXISTS family_children (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            family_id INTEGER NOT NULL,
            child_id INTEGER NOT NULL,
            FOREIGN KEY(family_id) REFERENCES families(id),
            FOREIGN KEY(child_id) REFERENCES persons(id)
        );
        """)

        # Table événements
        cur.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            person_id INTEGER,
            family_id INTEGER,
            type TEXT NOT NULL,
            date TEXT,
            place TEXT,
            description TEXT,
            FOREIGN KEY(type) REFERENCES event_types(code),
            FOREIGN KEY(person_id) REFERENCES persons(id),
            FOREIGN KEY(family_id) REFERENCES families(id)
        );
        """)

        conn.commit()
        conn.close()

    # --- Récupération des données ---
    def get_person(self, person_id: int) -> Optional[Person]:
        self.cursor.execute("SELECT * FROM persons WHERE id=?", (person_id,))
        row = self.cursor.fetchone()
        print(row)
        return Person(*row) if row else None

    def get_family(self, family_id: int) -> Optional[Family]:
        self.cursor.execute("SELECT * FROM families WHERE id=?", (family_id,))
        row = self.cursor.fetchone()
        if row:
            self.cursor.execute("SELECT child_id FROM family_children WHERE family_id=?", (family_id,))
            children = [r[0] for r in self.cursor.fetchall()]
            return Family(row[0], row[1], row[2], children)
        return None

    def get_events_for_person(self, person_id: int) -> list[Event]:
        self.cursor.execute("SELECT * FROM events WHERE person_id=?", (person_id,))
        return [Event(*row) for row in self.cursor.fetchall()]

    # --- Méthodes pratiques ---
    def get_parents(self, person_id: int):
        self.cursor.execute("""
            SELECT f.father_id, f.mother_id
            FROM families f
            JOIN family_children c ON f.id = c.family_id
            WHERE c.child_id=?;
        """, (person_id,))
        row = self.cursor.fetchone()
        return {"father": row[0], "mother": row[1]} if row else {"father": None, "mother": None}

    def get_father(self, person_id: int):
        parents = self.get_parents(person_id)
        return parents.get("father")

    def get_mother(self, person_id: int):
        parents = self.get_parents(person_id)
        return parents.get("mother")

    # --- Propriétés ---
    @property
    def nombre_individus(self):
        if not self.cursor:
            return 0
        try:
            self.cursor.execute("SELECT COUNT(*) FROM persons")
            return self.cursor.fetchone()[0]
        except sqlite3.OperationalError:
            return 0

    @property
    def nombre_familles(self):
        if not self.cursor:
            return 0
        try:
            self.cursor.execute("SELECT COUNT(*) FROM families")
            return self.cursor.fetchone()[0]
        except sqlite3.OperationalError:
            return 0

    @property
    def path(self):
        return self.db_path
    def load_event_types_from_json(self, lang="en"):
        """
        Charge les types d'événements depuis un fichier JSON (dans locals/)
        et initialise la table event_types si nécessaire.
        """
        path = os.path.join("locals", f"{lang}_events.json")
        if not os.path.exists(path):
            print(f"⚠️ Fichier {path} introuvable.")
            return

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        self.connect()
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS event_types (
                code TEXT PRIMARY KEY,
                label TEXT,
                description TEXT
            )
        """)

        for code, content in data.items():
            label = content.get("label", code)
            description = content.get("description", "")
            self.cursor.execute("""
                INSERT OR IGNORE INTO event_types (code, label, description)
                VALUES (?, ?, ?)
            """, (code, label, description))

        self.commit()
        print(f"✅ {len(data)} types d'événements chargés depuis {lang}_events.json")

    def add_event(self, type_code, person_id=None, family_id=None, date=None, place=None, description=None):
        """
        Ajoute un événement concret dans la table events.
        Vérifie que le type d'événement existe.
        """
        if not self.cursor:
            self.connect()

        # Vérifie que le type d’événement existe
        self.cursor.execute("SELECT COUNT(*) FROM event_types WHERE code=?", (type_code,))
        if self.cursor.fetchone()[0] == 0:
            print(f"❌ Type d'événement inconnu : {type_code}")
            return False

        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT NOT NULL,
                person_id INTEGER,
                family_id INTEGER,
                date TEXT,
                place TEXT,
                description TEXT,
                FOREIGN KEY(type) REFERENCES event_types(code),
                FOREIGN KEY(person_id) REFERENCES persons(id),
                FOREIGN KEY(family_id) REFERENCES families(id)
            )
        """)

        self.cursor.execute("""
            INSERT INTO events (type, person_id, family_id, date, place, description)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (type_code, person_id, family_id, date, place, description))

        self.commit()
        print(f"✅ Événement {type_code} ajouté (person_id={person_id}, family_id={family_id})")
        return True
    def export_event_types_to_json(self, lang="en"):
        """
        Exporte les types d'événements de la base vers un fichier JSON.
        (utile après ajout de nouveaux types dans la base)
        """
        if not self.cursor:
            self.connect()

        self.cursor.execute("SELECT code, label, description FROM event_types")
        rows = self.cursor.fetchall()

        data = {}
        for code, label, desc in rows:
            data[code] = {
                "label": label,
                "description": desc,
                # placeholders pour phrases
                "M": "",
                "F": "",
                "WM": "",
                "WF": "",
                "couple": "",
                "Wcouple": ""
            }

        os.makedirs("locals", exist_ok=True)
        path = os.path.join("locals", f"{lang}_events.json")

        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        print(f"💾 Fichier {path} exporté ({len(rows)} événements).")
    def import_new_event_type_from_user(self, code, label, description="", base_lang="en"):
        """
        Ajoute un nouveau type d'événement dans la base et met à jour tous les fichiers JSON de langues.

        Args:
            code (str): Code GEDCOM ou personnalisé (ex: 'BAPT', 'MIL', 'OCCU').
            label (str): Nom lisible de l'événement (ex: 'Baptême', 'Service militaire').
            description (str): Description facultative.
            base_lang (str): Langue de référence pour les fichiers JSON (par défaut 'en').
        """
        code = code.strip().upper()

        # 1️⃣ Vérifie si déjà présent
        if not self.cursor:
            self.connect()
        self.cursor.execute("SELECT COUNT(*) FROM event_types WHERE code=?", (code,))
        if self.cursor.fetchone()[0] > 0:
            print(f"⚠️ L'événement {code} existe déjà dans la base.")
            return False

        # 2️⃣ Ajoute dans la base
        self.cursor.execute("""
            INSERT INTO event_types (code, label, description)
            VALUES (?, ?, ?)
        """, (code, label, description))
        self.commit()
        print(f"✅ Événement {code} ajouté à la base (label: {label})")

        # 3️⃣ Met à jour les JSON de langue
        os.makedirs("locals", exist_ok=True)
        for filename in os.listdir("locals"):
            if not filename.endswith("_events.json"):
                continue

            path = os.path.join("locals", filename)
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
            except json.JSONDecodeError:
                print(f"⚠️ Fichier {filename} illisible, ignoré.")
                continue

            if code in data:
                continue  # déjà présent

            # Ajoute le modèle d’événement
            data[code] = {
                "label": label if filename.startswith(base_lang) else "",
                "description": description if filename.startswith(base_lang) else "",
                "M": "",
                "F": "",
                "WM": "",
                "WF": "",
                "couple": "",
                "Wcouple": ""
            }

            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)

            print(f"💾 {filename} mis à jour avec l’événement {code}")

        return True
    def ensure_gedcom_table(self):
        """Crée la table gedcom_events si elle n'existe pas."""
        conn = self.connect()
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS gedcom_events (
                code TEXT PRIMARY KEY,
                description TEXT
            );
        """)
        conn.commit()
        conn.close()

    def import_gedcom_codes_from_json(self, json_path):
        """
        Importe dans la base les codes GEDCOM depuis un fichier JSON (français par exemple).
        S’il existe déjà, on le laisse inchangé.
        """
        self.ensure_gedcom_table()

        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        conn = self.connect()
        cur = conn.cursor()
        added, skipped = 0, 0

        for code, info in data.items():
            desc = info.get("Standard Event", "").strip()

            cur.execute("SELECT 1 FROM gedcom_events WHERE code = ?", (code,))
            if cur.fetchone():
                skipped += 1
                continue

            cur.execute("INSERT INTO gedcom_events (code, description) VALUES (?, ?)", (code, desc))
            added += 1

        conn.commit()
        conn.close()

        print(f"✅ Import GEDCOM terminé : {added} ajoutés, {skipped} déjà présents.")
        return {"added": added, "skipped": skipped}


