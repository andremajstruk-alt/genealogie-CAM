import sqlite3

def migrate_db(db_path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # --- Vérifier et ajouter les colonnes manquantes dans persons ---
    try:
        cur.execute("ALTER TABLE persons ADD COLUMN birth_place TEXT;")
    except sqlite3.OperationalError:
        pass  # colonne existe déjà

    try:
        cur.execute("ALTER TABLE persons ADD COLUMN death_place TEXT;")
    except sqlite3.OperationalError:
        pass

    try:
        cur.execute("ALTER TABLE persons ADD COLUMN occupation TEXT;")
    except sqlite3.OperationalError:
        pass

    try:
        cur.execute("ALTER TABLE persons ADD COLUMN note TEXT;")
    except sqlite3.OperationalError:
        pass

    # --- Vérifier si table events existe déjà, sinon la créer ---
    cur.execute("""
    CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        person_id INTEGER,
        family_id INTEGER,
        type TEXT NOT NULL,
        date TEXT,
        place TEXT,
        description TEXT,
        source TEXT,
        FOREIGN KEY(person_id) REFERENCES persons(id),
        FOREIGN KEY(family_id) REFERENCES families(id)
    );
    """)

    # --- Vérifier si table event_texts existe déjà, sinon la créer ---
    cur.execute("""
    CREATE TABLE IF NOT EXISTS event_texts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_id INTEGER NOT NULL,
        language TEXT NOT NULL,
        sentence_key TEXT NOT NULL,
        text TEXT NOT NULL,
        FOREIGN KEY(event_id) REFERENCES events(id)
    );
    """)

    conn.commit()
    conn.close()
    print(f"Migration terminée pour {db_path}")
if __name__ == "__main__":
    migrate_db(r"C:\PERSO\genealogie\CAM\bases\dev\genealogie.db")
