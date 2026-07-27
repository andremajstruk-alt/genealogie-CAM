# modif de la base pour avoir enfants individu

import sqlite3
import os

DB_NAME = "genealogy.db"

def init_db():
    # Supprimer l'ancienne base pour repartir de zéro (optionnel)
    if os.path.exists(DB_NAME):
        os.remove(DB_NAME)

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # Table des personnes
    cursor.execute("""
    CREATE TABLE persons (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        first_name TEXT NOT NULL,
        last_name TEXT NOT NULL,
        gender TEXT CHECK(gender IN ('M','F')) NOT NULL,
        birth_date TEXT,
        death_date TEXT
    )
    """)

    # Table des familles (mari, femme)
    cursor.execute("""
    CREATE TABLE families (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        husband_id INTEGER,
        wife_id INTEGER,
        FOREIGN KEY(husband_id) REFERENCES persons(id),
        FOREIGN KEY(wife_id) REFERENCES persons(id)
    )
    """)

    # Table de relation Famille ↔ Enfants
    cursor.execute("""
    CREATE TABLE family_children (
        family_id INTEGER,
        child_id INTEGER,
        PRIMARY KEY (family_id, child_id),
        FOREIGN KEY(family_id) REFERENCES families(id),
        FOREIGN KEY(child_id) REFERENCES persons(id)
    )
    """)

    # Table des événements GEDCOM
    cursor.execute("""
    CREATE TABLE events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        person_id INTEGER,
        family_id INTEGER,
        type TEXT NOT NULL,       -- Ex: BIRT, MARR, DEAT
        date TEXT,
        place TEXT,
        description TEXT,
        FOREIGN KEY(person_id) REFERENCES persons(id),
        FOREIGN KEY(family_id) REFERENCES families(id)
    )
    """)

    conn.commit()
    conn.close()
    print("✅ Base de données initialisée avec succès :", DB_NAME)

def get_connection():
    """Retourne une connexion active à la base"""
    return sqlite3.connect(DB_FILE)

    

if __name__ == "__main__":
    init_db()
