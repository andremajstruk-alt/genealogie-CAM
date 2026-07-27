# init_db.py modifier pour GEDCOM
import sqlite3

DB_FILE = "genealogie.db"

def init_db():
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()

    # Table personnes
    cur.execute("""
    CREATE TABLE IF NOT EXISTS persons (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        first_name TEXT,
        last_name TEXT,
        birth_date TEXT
    )
    """)

    # Table familles
    cur.execute("""
    CREATE TABLE IF NOT EXISTS families (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        father_id INTEGER,
        mother_id INTEGER,
        children TEXT,
        FOREIGN KEY(father_id) REFERENCES persons(id),
        FOREIGN KEY(mother_id) REFERENCES persons(id)
    )
    """)

    # Table des types d'événements (GEDCOM)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS event_types (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        gedcom_code TEXT UNIQUE,
        label TEXT
    )
    """)

    # Table événements
    cur.execute("""
    CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        person_id INTEGER,
        type_id INTEGER,
        date TEXT,
        place TEXT,
        FOREIGN KEY(person_id) REFERENCES persons(id),
        FOREIGN KEY(type_id) REFERENCES event_types(id)
    )
    """)

    # Table textes multilingues
    cur.execute("""
    CREATE TABLE IF NOT EXISTS texts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_id INTEGER,
        lang TEXT,
        content TEXT,
        FOREIGN KEY(event_id) REFERENCES events(id)
    )
    """)

    # Charger les types GEDCOM de base si pas déjà présents
    gedcom_events = [
        ("BIRT", "Naissance"),
        ("CHR", "Baptême/Christening"),
        ("DEAT", "Décès"),
        ("BURI", "Inhumation"),
        ("MARR", "Mariage"),
        ("DIV", "Divorce"),
        ("EVEN", "Événement générique")
    ]

    for code, label in gedcom_events:
        cur.execute("INSERT OR IGNORE INTO event_types (gedcom_code, label) VALUES (?, ?)", (code, label))

    conn.commit()
    conn.close()


def get_connection():
    return sqlite3.connect(DB_FILE)


if __name__ == "__main__":
    init_db()
    print("Base de données initialisée ✅ avec types GEDCOM")
