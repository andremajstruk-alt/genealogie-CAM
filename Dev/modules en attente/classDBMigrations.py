# modules/classDBMigrations.py
"""
Gestionnaire de migrations de la base de données
=================================================
Principe :
  - La version courante du schema est stockee dans PRAGMA user_version (SQLite natif).
  - Le code definit une constante SCHEMA_VERSION = N (version cible).
  - Au demarrage, on compare les deux et on applique les migrations manquantes dans l'ordre.
  - Chaque migration est une fonction autonome, numerotee, jamais modifiee une fois livree.
  - Une migration qui echoue fait un ROLLBACK complet : la base reste dans son etat precedent.

Utilisation dans classDB3.py :
    from .classDBMigrations import migrer, SCHEMA_VERSION

    class DB:
        def init_db(self):
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
            conn = sqlite3.connect(self.db_path)
            migrer(conn)          # <-- remplace tout le bloc CREATE TABLE
            conn.close()

Ajouter une migration :
    1. Ecrire la fonction migration_N(cursor) ci-dessous.
    2. L'enregistrer dans le dict MIGRATIONS : N: migration_N
    3. Incrementer SCHEMA_VERSION = N
    C'est tout. Le moteur s'occupe du reste.
"""

import sqlite3
import os
from datetime import datetime
from typing import Callable


# ==============================================================================
#  VERSION CIBLE DU SCHEMA
#  Incrementer a chaque nouvelle migration ajoutee.
# ==============================================================================
SCHEMA_VERSION = 8


# ==============================================================================
#  MIGRATIONS
#  Chaque fonction recoit un cursor sqlite3 DANS une transaction deja ouverte.
#  Elle ne doit PAS appeler commit() ni close().
#  Elle ne doit PAS etre modifiee une fois deploye en production.
# ==============================================================================

def migration_1(cursor: sqlite3.Cursor) -> None:
    """
    Version 1 — Schema initial.
    Tables de base : persons, families, family_children, events.
    """
    # Personnes
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS persons (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name  TEXT NOT NULL,
            gender     TEXT CHECK(gender IN ('M','F','U')) DEFAULT 'U',
            birth_date TEXT,
            birth_place TEXT,
            death_date TEXT,
            death_place TEXT,
            occupation TEXT,
            note       TEXT
        )
    """)

    # Familles
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS families (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            father_id INTEGER REFERENCES persons(id),
            mother_id INTEGER REFERENCES persons(id)
        )
    """)

    # Enfants
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS family_children (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            family_id INTEGER NOT NULL REFERENCES families(id),
            child_id  INTEGER NOT NULL REFERENCES persons(id)
        )
    """)

    # Types d'evenements GEDCOM (referentiel)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS gedcom_events (
            code        TEXT PRIMARY KEY,
            description TEXT
        )
    """)
    # A ajouter dans migration_1, avant la creation de events
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS event_types (
            code        TEXT PRIMARY KEY,
            label       TEXT,
            description TEXT
        )
    """)

    # Evenements (version initiale, sans place_id)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            person_id   INTEGER REFERENCES persons(id),
            family_id   INTEGER REFERENCES families(id),
            event_code  TEXT NOT NULL REFERENCES gedcom_events(code),
            is_couple   BOOLEAN DEFAULT 0,
            type        TEXT NOT NULL DEFAULT 'gedcom',
            date        TEXT,
            place       TEXT,
            description TEXT,
            event_order INTEGER DEFAULT 0
        )
    """)
    

    # Index utiles
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_events_person   ON events(person_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_events_family   ON events(family_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_children_family ON family_children(family_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_children_child  ON family_children(child_id)")


def migration_2(cursor: sqlite3.Cursor) -> None:
    """
    Version 2 — Lieux et infos diverses comme entites independantes.
    Ajout des colonnes avancees dans events.
    """
    # Table des lieux (entite independante)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS places (
            id  INTEGER PRIMARY KEY AUTOINCREMENT,
            nom TEXT NOT NULL UNIQUE
        )
    """)

    # Table des informations diverses (entite independante)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS misc_data (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            texte TEXT NOT NULL UNIQUE
        )
    """)

    # Nouvelles colonnes dans events
    _add_column(cursor, "events", "date_type",  "TEXT DEFAULT 'normal'")
    _add_column(cursor, "events", "date_libre", "TEXT")
    _add_column(cursor, "events", "place_id",   "INTEGER REFERENCES places(id)")
    _add_column(cursor, "events", "misc_id",    "INTEGER REFERENCES misc_data(id)")
    _add_column(cursor, "events", "certitude",  "TEXT DEFAULT '1'")
    _add_column(cursor, "events", "sensible",   "INTEGER DEFAULT 0")

    cursor.execute("CREATE INDEX IF NOT EXISTS idx_events_place ON events(place_id)")


def migration_3(cursor: sqlite3.Cursor) -> None:
    """
    Version 3 — Relations entre personnes et temoins d'evenements.
    """
    # Relations manuelles entre personnes
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS person_relations (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            person_id         INTEGER NOT NULL REFERENCES persons(id),
            related_person_id INTEGER NOT NULL REFERENCES persons(id),
            type_lien         TEXT NOT NULL,
            note              TEXT,
            UNIQUE(person_id, related_person_id, type_lien)
        )
    """)

    # Temoins d'evenements
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS witnesses (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            event_id          INTEGER NOT NULL REFERENCES events(id),
            witness_person_id INTEGER NOT NULL REFERENCES persons(id),
            role              TEXT,
            note              TEXT,
            UNIQUE(event_id, witness_person_id)
        )
    """)

    cursor.execute("CREATE INDEX IF NOT EXISTS idx_witnesses_event  ON witnesses(event_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_witnesses_person ON witnesses(witness_person_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_relations_person ON person_relations(person_id)")


def migration_4(cursor: sqlite3.Cursor) -> None:
    """
    Version 4 — Cache des relations calculees (onglet Relations).
    """
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS relations_cache (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            person_id         INTEGER NOT NULL REFERENCES persons(id),
            categorie         TEXT NOT NULL,
            related_person_id INTEGER NOT NULL REFERENCES persons(id),
            type_lien         TEXT,
            event_code        TEXT,
            date              TEXT,
            note              TEXT,
            source            TEXT DEFAULT 'auto',
            relation_id       INTEGER,
            parent_person_id  INTEGER REFERENCES persons(id)
        )
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_relations_cache_person
        ON relations_cache(person_id)
    """)


def migration_5(cursor: sqlite3.Cursor) -> None:
    """
    Version 5 — Table de journal des migrations (historique).
    Stocke la date et le commentaire de chaque migration appliquee.
    """
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version    INTEGER PRIMARY KEY,
            applied_at TEXT NOT NULL,
            description TEXT
        )
    """)

    # Retroactivement : enregistrer les migrations 1 a 4
    descriptions = {
        1: "Schema initial (persons, families, events)",
        2: "Lieux et infos diverses, colonnes avancees events",
        3: "Relations manuelles et temoins",
        4: "Cache des relations calculees",
        5: "Table de journal des migrations (historique)",
        6: "Creation de event_types manquante",
        7: "Suppression contrainte FK event_code",
        8: "Ajout gedcom_pointer dans persons",
    }
    for v, desc in descriptions.items():
        cursor.execute("""
            INSERT OR IGNORE INTO schema_migrations (version, applied_at, description)
            VALUES (?, ?, ?)
        """, (v, datetime.now().isoformat(), desc))


def migration_6(cursor: sqlite3.Cursor) -> None:
    """Version 6 — Creation de event_types manquante."""
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS event_types (
            code        TEXT PRIMARY KEY,
            label       TEXT,
            description TEXT
        )
    """)
def migration_7(cursor: sqlite3.Cursor) -> None:
    """Version 7 — Suppression contrainte FK event_code sur gedcom_events."""
    # SQLite ne supporte pas DROP CONSTRAINT, on recree la table
    cursor.execute("ALTER TABLE events RENAME TO events_old")
    cursor.execute("""
        CREATE TABLE events (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            person_id   INTEGER REFERENCES persons(id),
            family_id   INTEGER REFERENCES families(id),
            event_code  TEXT NOT NULL,
            is_couple   BOOLEAN DEFAULT 0,
            type        TEXT NOT NULL DEFAULT 'gedcom',
            date        TEXT,
            place       TEXT,
            place_id    INTEGER REFERENCES places(id),
            description TEXT,
            event_order INTEGER DEFAULT 0,
            date_type   TEXT DEFAULT 'normal',
            date_libre  TEXT,
            misc_id     INTEGER REFERENCES misc_data(id),
            certitude   TEXT DEFAULT '1',
            sensible    INTEGER DEFAULT 0
        )
    """)
    cursor.execute("""
        INSERT INTO events SELECT * FROM events_old
    """)
    cursor.execute("DROP TABLE events_old")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_events_person ON events(person_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_events_family ON events(family_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_events_place  ON events(place_id)")

MIGRATIONS: dict[int, Callable] = {
    1: migration_1,
    2: migration_2,
    3: migration_3,
    4: migration_4,
    5: migration_5,
    6: migration_6,
    7: migration_7,
}
def migration_8(cursor):
    """Version 8 — Ajout gedcom_pointer dans persons."""
    try:
        cursor.execute("ALTER TABLE persons ADD COLUMN gedcom_pointer TEXT")
    except Exception:
        pass
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_persons_gedcom_pointer
        ON persons(gedcom_pointer)
    """)
 
MIGRATIONS[8] = migration_8
SCHEMA_VERSION = 8






# ==============================================================================
#  MOTEUR DE MIGRATION
# ==============================================================================

def migrer(conn: sqlite3.Connection) -> dict:
    """
    Point d'entree principal.
    Applique toutes les migrations manquantes dans l'ordre.

    Retourne un dict :
        {
            "version_avant": int,
            "version_apres": int,
            "migrations_appliquees": [1, 2, 3, ...],
            "statut": "ok" | "deja_a_jour" | "erreur",
            "erreur": str | None,
        }
    """
    cursor = conn.cursor()
    version_base = _lire_version(cursor)
    version_cible = max(MIGRATIONS.keys())

    rapport = {
        "version_avant":         version_base,
        "version_apres":         version_base,
        "migrations_appliquees": [],
        "statut":                "deja_a_jour",
        "erreur":                None,
    }

    # Cas : base plus recente que le code
    if version_base > version_cible:
        msg = (f"La base est en version {version_base} "
               f"mais le code ne connait que la version {version_cible}. "
               f"Mettez a jour l'application.")
        print(f"[Migrations] AVERTISSEMENT : {msg}")
        rapport["statut"] = "erreur"
        rapport["erreur"] = msg
        return rapport

    # Cas : deja a jour
    if version_base == version_cible:
        print(f"[Migrations] Base a jour (version {version_base}).")
        return rapport

    # Cas : migrations a appliquer
    print(f"[Migrations] Base en version {version_base}, "
          f"cible = {version_cible}. Migrations a appliquer : "
          f"{list(range(version_base + 1, version_cible + 1))}")

    for v in range(version_base + 1, version_cible + 1):
        fn = MIGRATIONS.get(v)
        if fn is None:
            msg = f"Migration {v} introuvable dans le registre !"
            print(f"[Migrations] ERREUR : {msg}")
            rapport["statut"] = "erreur"
            rapport["erreur"] = msg
            return rapport

        print(f"[Migrations] Application migration {v} : {fn.__doc__.strip().splitlines()[0]}")
        try:
            # Chaque migration tourne dans sa propre transaction
            conn.execute("BEGIN")
            fn(cursor)

            # Mettre a jour user_version
            conn.execute(f"PRAGMA user_version = {v}")

            # Enregistrer dans le journal (si la table existe deja)
            _journaliser(cursor, v, fn)

            conn.commit()
            rapport["migrations_appliquees"].append(v)
            rapport["version_apres"] = v
            print(f"[Migrations]   -> version {v} OK")

        except Exception as e:
            conn.rollback()
            msg = f"Echec migration {v} : {e}"
            print(f"[Migrations] ERREUR : {msg}")
            rapport["statut"] = "erreur"
            rapport["erreur"] = msg
            return rapport

    rapport["statut"] = "ok"
    print(f"[Migrations] Termine. Base maintenant en version {rapport['version_apres']}.")
    return rapport


def lire_version(db_path: str) -> int:
    """
    Utilitaire : lit la version d'une base sans l'ouvrir via la classe DB.
    Pratique pour l'afficher dans un ecran 'A propos'.
    """
    try:
        conn = sqlite3.connect(db_path)
        v = _lire_version(conn.cursor())
        conn.close()
        return v
    except Exception:
        return 0


def infos_migrations(db_path: str) -> list[dict]:
    """
    Retourne l'historique des migrations depuis la table schema_migrations.
    Retourne une liste vide si la table n'existe pas encore (base < v5).
    """
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT version, applied_at, description
            FROM schema_migrations
            ORDER BY version
        """)
        rows = cursor.fetchall()
        conn.close()
        return [{"version": r[0], "date": r[1], "description": r[2]} for r in rows]
    except Exception:
        return []


# ==============================================================================
#  HELPERS PRIVES
# ==============================================================================

def _lire_version(cursor: sqlite3.Cursor) -> int:
    """Lit PRAGMA user_version. Retourne 0 si la base est vierge."""
    row = cursor.execute("PRAGMA user_version").fetchone()
    return row[0] if row else 0


def _add_column(cursor: sqlite3.Cursor, table: str,
                column: str, definition: str) -> None:
    """
    Ajoute une colonne a une table existante.
    Ignore silencieusement si la colonne existe deja.
    """
    try:
        cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
    except sqlite3.OperationalError:
        pass  # colonne deja presente


def _journaliser(cursor: sqlite3.Cursor, version: int,
                 fn: Callable) -> None:
    """
    Enregistre la migration dans schema_migrations si la table existe.
    (Elle n'existe qu'a partir de la migration 5.)
    """
    try:
        doc = (fn.__doc__ or "").strip().splitlines()[0]
        cursor.execute("""
            INSERT OR IGNORE INTO schema_migrations (version, applied_at, description)
            VALUES (?, ?, ?)
        """, (version, datetime.now().isoformat(), doc))
    except Exception:
        pass  # table pas encore creee, on ignore


# ==============================================================================
#  MODIFICATIONS A FAIRE DANS classDB3.py
# ==============================================================================
"""
1. Ajouter l'import en tete de classDB3.py :

    from .classDBMigrations import migrer, lire_version, SCHEMA_VERSION

2. Remplacer la methode init_db() par :

    def init_db(self) -> None:
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        rapport = migrer(conn)
        conn.close()
        if rapport["statut"] == "erreur":
            raise RuntimeError(f"Echec migration base : {rapport['erreur']}")

3. Ajouter une propriete pour exposer la version :

    @property
    def schema_version(self) -> int:
        return lire_version(self.db_path)

4. Optionnel — afficher la version dans l'ecran "A propos" :

    from .classDBMigrations import infos_migrations, SCHEMA_VERSION
    historique = infos_migrations(self.db.path)
"""


# ==============================================================================
#  TEST STANDALONE
# ==============================================================================
if __name__ == "__main__":
    import tempfile

    print("=== Test du moteur de migrations ===\n")

    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name

    # --- Test 1 : base vierge ---
    print("-- Test 1 : base vierge (doit appliquer toutes les migrations) --")
    conn = sqlite3.connect(db_path)
    rapport = migrer(conn)
    conn.close()
    assert rapport["statut"] == "ok"
    assert rapport["version_apres"] == SCHEMA_VERSION
    print(f"   migrations appliquees : {rapport['migrations_appliquees']}")

    # --- Test 2 : re-ouverture (deja a jour) ---
    print("\n-- Test 2 : re-ouverture (doit etre deja a jour) --")
    conn = sqlite3.connect(db_path)
    rapport2 = migrer(conn)
    conn.close()
    assert rapport2["statut"] == "deja_a_jour"
    assert rapport2["migrations_appliquees"] == []
    print("   OK, aucune migration appliquee")

    # --- Test 3 : version lisible ---
    print("\n-- Test 3 : lire_version() --")
    v = lire_version(db_path)
    print(f"   version lue = {v}  (attendu = {SCHEMA_VERSION})")
    assert v == SCHEMA_VERSION

    # --- Test 4 : historique ---
    print("\n-- Test 4 : infos_migrations() --")
    historique = infos_migrations(db_path)
    for h in historique:
        print(f"   v{h['version']} | {h['date'][:19]} | {h['description']}")

    # --- Nettoyage ---
    os.unlink(db_path)
    print("\n=== Tous les tests OK ===")
