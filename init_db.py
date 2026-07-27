# init_db.py
import sqlite3

# DB_FILE = "genealogie.db"

def init_db(DB_FILE):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()

    # Table personnes
    cur.execute("""
    CREATE TABLE IF NOT EXISTS Persons (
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
        children TEXT,
        FOREIGN KEY(father_id) REFERENCES persons(id),
        FOREIGN KEY(mother_id) REFERENCES persons(id)
    )
    """)

    # Table événements
    cur.execute("""
    CREATE TABLE IF NOT EXISTS Event (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        person_id INTEGER,
        family_id INTEGER,
        type TEXT NOT NULL, -- naissance, mariage, décès, etc.
        date TEXT,
        place TEXT,
        FOREIGN KEY(person_id) REFERENCES Person(id),
        FOREIGN KEY(family_id) REFERENCES Family(id)
    );
    """)

    # Table textes multilingues
    cur.execute("""
    CREATE TABLE IF NOT EXISTS EventText (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_id INTEGER NOT NULL,
        language TEXT NOT NULL, -- ex: 'fr', 'en', 'pl'
        text TEXT NOT NULL,
        FOREIGN KEY(event_id) REFERENCES Event(id)
    );
    """)

    conn.commit()
    conn.close()

def get_connection():
    """Retourne une connexion active à la base"""
    return sqlite3.connect(DB_FILE)

# Exécution directe : crée la base
if __name__ == "__main__":
    init_db()
    print("Base de données initialisée ✅")
