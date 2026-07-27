import sqlite3

def create_database(db_name=r"C:\PERSO\genealogie\CAM\bases\dev\genealogie.db"):
    conn = sqlite3.connect(db_name)
    cur = conn.cursor()

    # Table personnes
    cur.execute("""
    CREATE TABLE IF NOT EXISTS persons (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        first_name TEXT NOT NULL,
        last_name TEXT NOT NULL,
        gender TEXT CHECK(gender IN ('M','F','U')) DEFAULT 'U',
        birth_date TEXT,
        death_date TEXT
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

    # Table enfants (relation N:N entre familles et personnes)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS family_children (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        family_id INTEGER NOT NULL,
        child_id INTEGER NOT NULL,
        FOREIGN KEY(family_id) REFERENCES families(id),
        FOREIGN KEY(child_id) REFERENCES persons(id)
    );
    """)

    # Table événements (GEDCOM-ready)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        person_id INTEGER,
        family_id INTEGER,
        type TEXT NOT NULL,  -- ex: BIRT, MARR, DEAT
        date TEXT,
        place TEXT,
        FOREIGN KEY(person_id) REFERENCES persons(id),
        FOREIGN KEY(family_id) REFERENCES families(id)
    );
    """)

    # Table textes multilingues liés aux événements
    cur.execute("""
    CREATE TABLE IF NOT EXISTS event_texts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_id INTEGER NOT NULL,
        language TEXT NOT NULL, -- ex: 'fr', 'en', 'pl'
        text TEXT NOT NULL,
        FOREIGN KEY(event_id) REFERENCES events(id)
    );
    """)

    # Table des types d’événements GEDCOM
    cur.execute("""
    CREATE TABLE IF NOT EXISTS gedcom_event_types (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT NOT NULL UNIQUE,   -- ex: BIRT, DEAT, MARR
        label TEXT NOT NULL          -- ex: "Naissance", "Décès", "Mariage"
    );
    """)

    # Remplissage initial si vide
    cur.execute("SELECT COUNT(*) FROM gedcom_event_types;")
    if cur.fetchone()[0] == 0:
        events = [
            ("BIRT", "Naissance"),
            ("CHR",  "Baptême/Christening"),
            ("MARR", "Mariage"),
            ("DIV",  "Divorce"),
            ("DEAT", "Décès"),
            ("BURI", "Inhumation"),
            ("ADOP", "Adoption")
        ]
        cur.executemany("INSERT INTO gedcom_event_types (code, label) VALUES (?, ?);", events)

    conn.commit()
    conn.close()
    print("✅ Base de données initialisée avec succès.init_db.py")
def get_connection():
    """Retourne une connexion active à la base"""
    return sqlite3.connect(db_name)

if __name__ == "__main__":
    create_database()
