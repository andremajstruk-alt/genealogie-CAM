"""
classDB3.py — Couche d'accès aux données (SQLite) de CAM.

Contient :
  - Event   : petite classe de valeur pour représenter un événement "à plat"
              (voir AVERTISSEMENT ci-dessous : son usage est daté).
  - DB      : point d'accès unique à la base SQLite. Regroupe connexion,
              initialisation/migration du schéma, et toutes les méthodes
              CRUD utilisées par le reste de l'application (fenêtres Tkinter,
              import GEDCOM, chronique...).

Dépendances de ce module : .ClassPerson (fourni), .classFamily (référencé
mais pas encore vu lors de cette revue — nécessaire pour documenter get_family
avec certitude ; à ajouter aux fichiers du projet si tu veux que je le
vérifie/documente aussi).

⚠️ AVERTISSEMENT (repéré lors de la revue de code, non corrigé) :
La classe `Event` et les méthodes `get_events_for_person()` / `add_event()`
datent d'AVANT la refonte "événement = entité autonome + table event_ref"
(migration_9 dans classDBMigrations.py). Depuis cette migration, la table
`events` n'a plus de colonne `person_id`, `family_id` ni `place` — ces
méthodes exécutent donc des requêtes SQL sur des colonnes qui n'existent
plus et échoueront à l'usage (`sqlite3.OperationalError`). Le code actif
pour lire/écrire des événements passe par `event_ref` directement, voir
`classGestionEvenements.GestionEvenements.charger_evenements()` /
`import_gedcomV5._inserer_evenement()`. Je laisse `Event`/`get_events_for_person`/
`add_event` en l'état (flagués ci-dessous) : à toi de décider si on les
réécrit pour event_ref ou si on les supprime purement et simplement.
"""

import sqlite3
import os
import datetime
import json
from typing import Optional, Any, cast
from .ClassPerson import *
from .classFamily import *


# ======================================================
# ==========  CLASSE EVENT  ============================
# ======================================================
class Event:
    """
    ⚠️ LEGACY / CASSÉ depuis migration_9 (voir avertissement en tête de
    fichier) : suppose une table `events` avec person_id/family_id/place,
    ce qui n'est plus le schéma réel. Ne pas utiliser pour du code neuf ;
    passer par `event_ref` (voir classGestionEvenements.py).
    """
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
    """
    Point d'accès unique à la base SQLite du projet.

    Deux styles de connexion coexistent dans cette classe (héritage de
    l'historique du projet) :
      - une connexion "persistante" ouverte via connect()/_ensure_connected()
        et réutilisée (self.conn / self.cursor) — utilisée par get_person,
        get_family, add_person, etc.
      - des connexions "à la volée" ouvertes/fermées à chaque appel dans
        execute_query_list/execute_query_dico (plus sûr en cas d'accès
        concurrent, mais ignore self.conn).
    Les deux cohabitent sans conflit tant que SQLite gère le verrouillage,
    mais c'est un point à garder en tête si des soucis de connexion
    apparaissent un jour.
    """
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.conn: Optional[sqlite3.Connection] = None
        self.cursor: Optional[sqlite3.Cursor] = None

    # --- Connexion et gestion ---
    def connect(self) -> sqlite3.Connection:
        """Ouvre la connexion et Initialise le curseur. Retourne la connexion."""
        self.conn = sqlite3.connect(self.db_path)
        # Permet d'accéder aux colonnes par nom si besoin
        self.conn.row_factory = sqlite3.Row
        self.cursor = self.conn.cursor()
        return self.conn

    def _ensure_connected(self) -> sqlite3.Cursor:
        """S'assure que la connexion et le curseur existent et renvoie le curseur (typé)."""
        if self.cursor is None:
            self.connect()
        # mypy ne sait pas que self.cursor n'est plus None ; on caste explicitement
        return cast(sqlite3.Cursor, self.cursor)

    def close(self) -> None:
        """Ferme la connexion persistante (self.conn) si elle est ouverte."""
        if self.conn:
            self.conn.close()
            self.conn = None
            self.cursor = None

    def commit(self) -> None:
        """Commit sur la connexion persistante (self.conn), no-op si non connectée."""
        if self.conn:
            self.conn.commit()

    # --- Initialisation base ---
    def init_db(self) -> None:
        """
        Initialise / met à jour le schéma de la base via le moteur de
        migrations versionnées (classDBMigrations.migrer).

        IMPORTANT : ne plus ajouter de CREATE TABLE ici. Le schéma de
        référence vit désormais exclusivement dans classDBMigrations.py
        (migration_1 à migration_N). Toute évolution de schéma doit
        passer par une nouvelle migration numérotée dans ce fichier.
        """
        from .classDBMigrations import migrer

        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        rapport = migrer(conn)
        conn.close()

        if rapport["statut"] == "erreur":
            raise RuntimeError(f"Échec de migration de la base : {rapport['erreur']}")

    @property
    def schema_version(self) -> int:
        """Version courante du schéma (PRAGMA user_version)."""
        from .classDBMigrations import lire_version
        return lire_version(self.db_path)

    # --- Récupération des données ---

    def execute_query_dico(self, query: str, params: tuple = ()):
        """
        Exécute une requête SELECT et retourne la liste de dictionnaires.
        - query: chaîne SQL paramétrée
        - params: tuple des paramètres (ex: (person_id,))
        Retourne: list[dict] (vide en cas d'erreur ou aucun résultat)

        Ouvre et ferme sa propre connexion (indépendante de self.conn).
        """
        conn = None
        cur = None
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            cur.execute(query, params or ())
            rows = cur.fetchall()
            return [dict(row) for row in rows]
        except Exception as e:
            # Remplacer par le logger du projet si disponible
            print(f"Erreur execute_query: {e}")
            return []
        finally:
            try:
                if cur is not None:
                    cur.close()
            except Exception:
                pass
            try:
                if conn is not None:
                    conn.close()
            except Exception:
                pass

    def execute_query_list(self, query: str, params: tuple = ()):
        """
        Exécute une requête SELECT et retourne la liste des lignes (tuples).
        Params:
          - query: chaîne SQL (paramétrée)
          - params: tuple des paramètres (ex: (self.person_id,))
        Retourne:
          - list[tuple] : résultats (vide en cas d'erreur ou aucun résultat)

        Ouvre et ferme sa propre connexion (indépendante de self.conn).
        C'est la méthode la plus utilisée par le reste de l'application
        (GestionEvenements, GroupeFamilial, import_gedcomV5...).
        """
        try:
            conn = sqlite3.connect(self.path)
            cur = conn.cursor()
            # Exécuter la requête
            cur.execute(query, params or ())
            rows = cur.fetchall()
            return rows
        except Exception as e:
            # Affichage minimal d'erreur; adapter au logger du projet si nécessaire
            print(f"Erreur execute_query: {e}")
            return []
        finally:
            try:
                cur.close()
            except Exception:
                pass
            try:
                conn.close()
            except Exception:
                pass

    def get_person(self, person_id: int) -> Optional[Person]:
        """Retourne une instance Person pour l'id donné, ou None si introuvable.
        Robuste : s'assure que la connexion/cursor existent, gère sqlite3.Row et tuples.
        """
        if person_id is None:
            return None

        # S'assurer que la connexion/cursor existent
        cursor = self._ensure_connected()

        # Requête explicite (ordre connu) pour éviter mismatch avec Person(*row)
        try:
            cursor.execute(
                "SELECT id, first_name, last_name, gender, birth_date, birth_place, "
                "death_date, death_place, occupation, note FROM persons WHERE id=?",
                (person_id,)
            )
            row = cursor.fetchone()
        except sqlite3.OperationalError as e:
            print(f"Erreur SQL dans get_person: {e}")
            return None

        if not row:
            return None

        # Si row est un sqlite3.Row (accès par nom)
        if isinstance(row, sqlite3.Row):
            data = dict(row)
            return Person(
                data.get('id'),
                data.get('first_name'),
                data.get('last_name'),
                data.get('gender'),
                data.get('birth_date'),
                data.get('birth_place'),
                data.get('death_date'),
                data.get('death_place'),
                data.get('occupation'),
                data.get('note')
            )

        # Sinon tenter la construction par unpack tuple/list (ordre explicite ci‑dessus)
        try:
            return Person(*row)
        except Exception:
            # Fallback : tenter unpack partiel en protégeant les index hors limites
            try:
                pid = row[0]
                first_name = row[1] if len(row) > 1 else None
                last_name = row[2] if len(row) > 2 else None
                gender = row[3] if len(row) > 3 else None
                birth_date = row[4] if len(row) > 4 else None
                birth_place = row[5] if len(row) > 5 else None
                death_date = row[6] if len(row) > 6 else None
                death_place = row[7] if len(row) > 7 else None
                occupation = row[8] if len(row) > 8 else None
                note = row[9] if len(row) > 9 else None
                return Person(pid, first_name, last_name, gender, birth_date, birth_place, death_date, death_place, occupation, note)
            except Exception as e2:
                print(f"Impossible de construire Person depuis la ligne: {e2}")
                return None

    def get_family(self, family_id: int) -> Optional[Family]:
        """Retourne une instance Family (avec la liste de ses enfants), ou None si introuvable."""
        cursor = self._ensure_connected()
        cursor.execute("SELECT * FROM families WHERE id=?", (family_id,))
        row = cursor.fetchone()
        if row:
            cursor.execute("SELECT child_id FROM family_children WHERE family_id=?", (family_id,))
            children = [r[0] for r in cursor.fetchall()]
            return Family(row[0], row[1], row[2], children)
        return None

    def get_place(self, place_id: int) -> Optional[dict]:
        """
        Retourne le détail structuré d'un lieu (nom, rue, code_postal, ville, pays)
        sous forme de dict, ou None si introuvable.
        """
        if place_id is None:
            return None
        rows = self.execute_query_list(
            "SELECT id, nom, rue, code_postal, ville, pays FROM places WHERE id=?",
            (place_id,)
        )
        if not rows:
            return None
        row = rows[0]
        return {
            "id": row[0],
            "nom": row[1],
            "rue": row[2],
            "code_postal": row[3],
            "ville": row[4],
            "pays": row[5],
        }

    def get_events_for_person(self, person_id: int) -> list[Event]:
        """
        ⚠️ CASSÉ depuis migration_9 : `events` n'a plus de colonne `person_id`
        (déplacée vers `event_ref`). Cet appel lèvera une erreur SQL.
        Pour lister les événements d'une personne, utiliser le même schéma de
        requête que classGestionEvenements.charger_evenements() (jointure
        event_ref -> events, filtrée sur er.person_id).
        Laissé en l'état pour ta décision (réécrire vs supprimer).
        """
        cursor = self._ensure_connected()
        cursor.execute("SELECT * FROM events WHERE person_id=?", (person_id,))
        return [Event(*row) for row in cursor.fetchall()]

    # --- Méthodes pratiques ---
    def get_parents(self, person_id: int):
        """Retourne {"father": id|None, "mother": id|None} pour la personne donnée."""
        cursor = self._ensure_connected()
        cursor.execute("""
            SELECT f.father_id, f.mother_id
            FROM families f
            JOIN family_children c ON f.id = c.family_id
            WHERE c.child_id=?;
        """, (person_id,))
        row = cursor.fetchone()
        return {"father": row[0], "mother": row[1]} if row else {"father": None, "mother": None}

    def get_father(self, person_id: int):
        """Raccourci : id du père, ou None."""
        parents = self.get_parents(person_id)
        return parents.get("father")

    def get_mother(self, person_id: int):
        """Raccourci : id de la mère, ou None."""
        parents = self.get_parents(person_id)
        return parents.get("mother")

    # --- Propriétés ---
    @property
    def nombre_individus(self) -> int:
        """Nombre total de personnes en base (0 si la table n'existe pas encore)."""
        cursor = self._ensure_connected()
        try:
            cursor.execute("SELECT COUNT(*) FROM persons")
            return cursor.fetchone()[0]
        except sqlite3.OperationalError:
            return 0

    @property
    def nombre_familles(self) -> int:
        """Nombre total de familles en base (0 si la table n'existe pas encore)."""
        cursor = self._ensure_connected()
        try:
            cursor.execute("SELECT COUNT(*) FROM families")
            return cursor.fetchone()[0]
        except sqlite3.OperationalError:
            return 0

    @property
    def path(self) -> str:
        """Chemin du fichier .db (alias de db_path, utilisé par tout le reste du code)."""
        return self.db_path

    def load_event_types_from_json(self, lang="en"):
        """
        Charge les types d'événements depuis locals/<lang>_events.json
        (labels/descriptions, PAS les phrases de chronique — voir la
        distinction events_{lang}.json / {lang}_events.json documentée
        dans classFenetreEditionTemplateEvent.py) et alimente event_types.
        """
        path = os.path.join("locals", f"{lang}_events.json")
        if not os.path.exists(path):
            print(f"⚠️ Fichier {path} introuvable.")
            return

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        cursor = self._ensure_connected()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS event_types (
                code TEXT PRIMARY KEY,
                label TEXT,
                description TEXT
            )
        """)

        for code, content in data.items():
            label = content.get("label", code)
            description = content.get("description", "")
            cursor.execute("""
                INSERT OR IGNORE INTO event_types (code, label, description)
                VALUES (?, ?, ?)
            """, (code, label, description))

        self.commit()
        print(f"✅ {len(data)} types d'événements chargés depuis {lang}_events.json")

    def add_event(self, type_code, person_id=None, family_id=None, date=None, place=None, description=None):
        """
        ⚠️ CASSÉ depuis migration_9 (voir avertissement en tête de fichier) :
        le CREATE TABLE IF NOT EXISTS ci-dessous ne fait rien puisque `events`
        existe déjà avec un schéma différent (pas de colonnes person_id/
        family_id/place), et l'INSERT qui suit échouera avec une erreur SQL
        "no such column". Pour ajouter un événement, utiliser le motif
        events + event_ref décrit dans import_gedcomV5._inserer_evenement()
        ou classGestionEvenements.ajouter_evenement(). Laissé en l'état pour
        ta décision (réécrire vs supprimer).
        """
        cursor = self._ensure_connected()

        # Vérifie que le type d’événement existe
        cursor.execute("SELECT COUNT(*) FROM event_types WHERE code=?", (type_code,))
        if cursor.fetchone()[0] == 0:
            print(f"❌ Type d'événement inconnu : {type_code}")
            return False

        cursor.execute("""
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

        cursor.execute("""
            INSERT INTO events (type, person_id, family_id, date, place, description)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (type_code, person_id, family_id, date, place, description))

        self.commit()
        print(f"✅ Événement {type_code} ajouté (person_id={person_id}, family_id={family_id})")
        return True

    def export_event_types_to_json(self, lang="en"):
        """Exporte la table event_types vers locals/<lang>_events.json (labels/descriptions + gabarits de phrases vides)."""
        cursor = self._ensure_connected()
        cursor.execute("SELECT code, label, description FROM event_types")
        rows = cursor.fetchall()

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
        Ajoute un nouveau code d'événement personnalisé : insertion dans
        event_types puis propagation d'une entrée vide dans tous les fichiers
        locals/*_events.json existants (sauf s'il y est déjà).
        """
        code = code.strip().upper()

        cursor = self._ensure_connected()
        cursor.execute("SELECT COUNT(*) FROM event_types WHERE code=?", (code,))
        if cursor.fetchone()[0] > 0:
            print(f"⚠️ L'événement {code} existe déjà dans la base.")
            return False

        cursor.execute("""
            INSERT INTO event_types (code, label, description)
            VALUES (?, ?, ?)
        """, (code, label, description))
        self.commit()
        print(f"✅ Événement {code} ajouté à la base (label: {label})")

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
        cursor = self._ensure_connected()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS gedcom_events (
                code TEXT PRIMARY KEY,
                description TEXT
            );
        """)
        self.commit()

    def import_gedcom_codes_from_json(self, json_path):
        """Importe les codes GEDCOM standards (référentiel gedcom_events) depuis un JSON exporté du modèle CFT."""
        if not os.path.exists(json_path):
            print(f"⚠️ Fichier {json_path} introuvable.")
            return {"added": 0, "skipped": 0}

        self.ensure_gedcom_table()

        with open(json_path, "r", encoding="utf-8") as f:
            try:
                data = json.load(f)
            except json.JSONDecodeError as e:
                print(f"⚠️ JSON invalide: {e}")
                return {"added": 0, "skipped": 0}

        cursor = self._ensure_connected()
        added, skipped = 0, 0

        for code, info in data.items():
            desc = info.get("Standard Event", "").strip()

            cursor.execute("SELECT 1 FROM gedcom_events WHERE code = ?", (code,))
            if cursor.fetchone():
                skipped += 1
                continue

            cursor.execute("INSERT INTO gedcom_events (code, description) VALUES (?, ?)", (code, desc))
            added += 1

        self.commit()

        print(f"✅ Import GEDCOM terminé : {added} ajoutés, {skipped} déjà présents.")
        return {"added": added, "skipped": skipped}

    # --- Méthodes utilitaires ajoutées précédemment ---
    def add_person(self, first_name: str, last_name: str, gender: str = "U", birth_date: Optional[str] = None) -> Optional[int]:
        """Insère une nouvelle personne et retourne son id, ou None en cas d'erreur."""
        if not getattr(self, "cursor", None):
            self.connect()
        cursor = self._ensure_connected()
        try:
            cursor.execute(
                "INSERT INTO persons (first_name, last_name, gender, birth_date) VALUES (?, ?, ?, ?)",
                (first_name, last_name, gender, birth_date),
            )
            self.commit()
            return cursor.lastrowid
        except Exception as e:
            print(f"Erreur insertion personne: {e}")
            return None

    def create_family(self, father_id: Optional[int] = None, mother_id: Optional[int] = None) -> Optional[int]:
        """Crée une famille (père et/ou mère, éventuellement None) et retourne son id."""
        cursor = self._ensure_connected()
        try:
            cursor.execute(
                "INSERT INTO families (father_id, mother_id) VALUES (?, ?)",
                (father_id, mother_id),
            )
            self.commit()
            return cursor.lastrowid
        except Exception as e:
            print(f"Erreur création famille: {e}")
            return None

    def create_family_for_spouse(self, current_person_id: int, spouse_id: int) -> Optional[int]:
        """
        Trouve ou crée la famille liant current_person_id et spouse_id.
        Le rôle père/mère est déduit du genre de current_person_id (par
        défaut current_person_id = père si le genre est inconnu/U).
        """
        cursor = self._ensure_connected()
        try:
            cursor.execute(
                "SELECT id FROM families WHERE (father_id=? AND mother_id=?) OR (father_id=? AND mother_id=?)",
                (current_person_id, spouse_id, spouse_id, current_person_id),
            )
            row = cursor.fetchone()
            if row:
                return row[0]
            cursor.execute("SELECT gender FROM persons WHERE id=?", (current_person_id,))
            r = cursor.fetchone()
            cur_gender = r[0] if r else None
            if cur_gender == "M":
                father_id, mother_id = current_person_id, spouse_id
            elif cur_gender == "F":
                father_id, mother_id = spouse_id, current_person_id
            else:
                father_id, mother_id = current_person_id, spouse_id
            return self.create_family(father_id, mother_id)
        except Exception as e:
            print(f"Erreur create_family_for_spouse: {e}")
            return None

    def create_parent_and_link(self, parent_id: int, child_id: int, role: str = 'father') -> Optional[int]:
        """Crée une famille avec parent_id dans le rôle donné ('father'/'mother') et y rattache child_id."""
        cursor = self._ensure_connected()
        try:
            if role == 'father':
                family_id = self.create_family(parent_id, None)
            else:
                family_id = self.create_family(None, parent_id)
            if family_id:
                cursor.execute("INSERT INTO family_children (family_id, child_id) VALUES (?, ?)", (family_id, child_id))
                self.commit()
                return family_id
            return None
        except Exception as e:
            print(f"Erreur create_parent_and_link: {e}")
            return None

    def add_child_to_parent(self, parent_id: int, child_id: int) -> Optional[int]:
        """
        Rattache child_id à une famille existante de parent_id (la première
        trouvée), ou en crée une nouvelle si parent_id n'a encore aucune famille.
        """
        cursor = self._ensure_connected()
        try:
            cursor.execute("SELECT id FROM families WHERE father_id=? OR mother_id=? LIMIT 1", (parent_id, parent_id))
            row = cursor.fetchone()
            if row:
                family_id = row[0]
            else:
                cursor.execute("SELECT gender FROM persons WHERE id=?", (parent_id,))
                r = cursor.fetchone()
                g = r[0] if r else "U"
                if g == "M":
                    family_id = self.create_family(parent_id, None)
                elif g == "F":
                    family_id = self.create_family(None, parent_id)
                else:
                    family_id = self.create_family(parent_id, None)
            if family_id:
                cursor.execute("INSERT INTO family_children (family_id, child_id) VALUES (?, ?)", (family_id, child_id))
                self.commit()
                return family_id
            return None
        except Exception as e:
            print(f"Erreur add_child_to_parent: {e}")
            return None

    def execute_update(self, query: str, params: tuple = ()):
        """
        Exécute une requête INSERT/UPDATE/DELETE.
        Retour :
          - int (lastrowid) pour INSERT,
          - int (rowcount) pour UPDATE/DELETE,
          - None en cas d'erreur.
        """
        try:
            cursor = self._ensure_connected()
            cursor.execute(query, params or ())
            self.commit()
            kind = query.strip().split()[0].upper() if query.strip() else ""
            if kind == "INSERT":
                return cursor.lastrowid
            return cursor.rowcount
        except Exception as e:
            # Remplacer par le logger du projet si disponible
            print(f"Erreur execute_update: {e}")
            return None

    def update_person(
        self,
        person_id: int,
        first_name: str | None = None,
        last_name: str | None = None,
        gender: str | None = None,
        birth_date: str | None = None,
        birth_place: str | None = None,
        death_date: str | None = None,
        death_place: str | None = None,
        occupation: str | None = None,
        note: str | None = None,
    ) -> bool:
        """
        Met à jour les champs fournis (non-None) pour la personne person_id.
        Retourne True si une ligne a été modifiée, False sinon (aucun champ
        fourni, genre invalide, ou erreur SQL).
        """
        if person_id is None:
            return False

        # Collecte des champs non-None
        fields = {
            "first_name": first_name,
            "last_name": last_name,
            "gender": gender,
            "birth_date": birth_date,
            "birth_place": birth_place,
            "death_date": death_date,
            "death_place": death_place,
            "occupation": occupation,
            "note": note,
        }
        updates = {k: v for k, v in fields.items() if v is not None}
        if not updates:
            # Rien à mettre à jour
            return False

        # Validation minimale
        if "gender" in updates and updates["gender"] not in ("M", "F", "U"):
            print(f"Statut de genre invalide: {updates['gender']}")
            return False

        try:
            cursor = self._ensure_connected()
            set_clause = ", ".join(f"{col}=?" for col in updates.keys())
            params = tuple(updates.values()) + (person_id,)
            cursor.execute(f"UPDATE persons SET {set_clause} WHERE id=?", params)
            self.commit()
            return bool(cursor.rowcount and cursor.rowcount > 0)
        except Exception as e:
            print(f"Erreur update_person: {e}")
            return False
