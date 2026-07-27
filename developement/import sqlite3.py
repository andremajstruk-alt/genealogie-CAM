import sqlite3

# Nom du fichier SQLite (il sera créé dans le même dossier)
DB_NAME = "genealogie.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # Création des tables
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS Person (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        first_name TEXT NOT NULL,
        last_name TEXT NOT NULL,
        gender TEXT CHECK(gender IN ('M','F','U')) DEFAULT 'U',
        birth_date TEXT,
        death_date TEXT
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS Family (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        father_id INTEGER,
        mother_id INTEGER,
        FOREIGN KEY(father_id) REFERENCES Person(id),
        FOREIGN KEY(mother_id) REFERENCES Person(id)
    );
    """)

    cursor.execute("""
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

    cursor.execute("""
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
    print(f"ko Base {DB_NAME} initialisée avec succès !")

if __name__ == "__main__":
    init_db()
