import sqlite3
import tkinter as tk
from tkinter import messagebox

DB_NAME = "genealogie.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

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
    CREATE TABLE IF NOT EXISTS Event (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        person_id INTEGER,
        type TEXT NOT NULL,
        date TEXT,
        place TEXT,
        FOREIGN KEY(person_id) REFERENCES Person(id)
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS EventText (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_id INTEGER NOT NULL,
        language TEXT NOT NULL,
        text TEXT NOT NULL,
        FOREIGN KEY(event_id) REFERENCES Event(id)
    );
    """)

    conn.commit()
    conn.close()

def save_data():
    first_name = entry_first_name.get()
    last_name = entry_last_name.get()
    gender = entry_gender.get().upper() or "U"
    birth_date = entry_birth.get()

    event_type = entry_event_type.get()
    event_date = entry_event_date.get()
    event_place = entry_event_place.get()

    lang1 = entry_lang1.get()
    text1 = entry_text1.get("1.0", tk.END).strip()

    lang2 = entry_lang2.get()
    text2 = entry_text2.get("1.0", tk.END).strip()

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # Insérer la personne
    cursor.execute("INSERT INTO Person (first_name, last_name, gender, birth_date) VALUES (?, ?, ?, ?)",
                   (first_name, last_name, gender, birth_date))
    person_id = cursor.lastrowid

    # Insérer l’événement
    cursor.execute("INSERT INTO Event (person_id, type, date, place) VALUES (?, ?, ?, ?)",
                   (person_id, event_type, event_date, event_place))
    event_id = cursor.lastrowid

    # Insérer les textes
    if lang1 and text1:
        cursor.execute("INSERT INTO EventText (event_id, language, text) VALUES (?, ?, ?)",
                       (event_id, lang1, text1))
    if lang2 and text2:
        cursor.execute("INSERT INTO EventText (event_id, language, text) VALUES (?, ?, ?)",
                       (event_id, lang2, text2))

    conn.commit()
    conn.close()

    messagebox.showinfo("Succès", "Données enregistrées dans la base.")
    root.destroy()
def saisie_personne()
    # Interface
    root = tk.Tk()
    root.title("Saisie généalogique simple")

    # Personne
    tk.Label(root, text="Prénom").grid(row=0, column=0)
    entry_first_name = tk.Entry(root)
    entry_first_name.grid(row=0, column=1)

    tk.Label(root, text="Nom").grid(row=1, column=0)
    entry_last_name = tk.Entry(root)
    entry_last_name.grid(row=1, column=1)

    tk.Label(root, text="Genre (M/F/U)").grid(row=2, column=0)
    entry_gender = tk.Entry(root)
    entry_gender.grid(row=2, column=1)

    tk.Label(root, text="Date de naissance").grid(row=3, column=0)
    entry_birth = tk.Entry(root)
    entry_birth.grid(row=3, column=1)
    save_data()
# Initialiser la base
init_db()

# Interface
root = tk.Tk()
root.title("Saisie généalogique simple")

# Personne
tk.Label(root, text="Prénom").grid(row=0, column=0)
entry_first_name = tk.Entry(root)
entry_first_name.grid(row=0, column=1)

tk.Label(root, text="Nom").grid(row=1, column=0)
entry_last_name = tk.Entry(root)
entry_last_name.grid(row=1, column=1)

tk.Label(root, text="Genre (M/F/U)").grid(row=2, column=0)
entry_gender = tk.Entry(root)
entry_gender.grid(row=2, column=1)

tk.Label(root, text="Date de naissance").grid(row=3, column=0)
entry_birth = tk.Entry(root)
entry_birth.grid(row=3, column=1)

# Événement
tk.Label(root, text="Type d’événement").grid(row=4, column=0)
entry_event_type = tk.Entry(root)
entry_event_type.grid(row=4, column=1)

tk.Label(root, text="Date événement").grid(row=5, column=0)
entry_event_date = tk.Entry(root)
entry_event_date.grid(row=5, column=1)

tk.Label(root, text="Lieu événement").grid(row=6, column=0)
entry_event_place = tk.Entry(root)
entry_event_place.grid(row=6, column=1)

# Texte multilingue
tk.Label(root, text="Langue 1").grid(row=7, column=0)
entry_lang1 = tk.Entry(root)
entry_lang1.grid(row=7, column=1)

tk.Label(root, text="Texte 1").grid(row=8, column=0)
entry_text1 = tk.Text(root, height=3, width=30)
entry_text1.grid(row=8, column=1)

tk.Label(root, text="Langue 2").grid(row=9, column=0)
entry_lang2 = tk.Entry(root)
entry_lang2.grid(row=9, column=1)

tk.Label(root, text="Texte 2").grid(row=10, column=0)
entry_text2 = tk.Text(root, height=3, width=30)
entry_text2.grid(row=10, column=1)

# Bouton sauvegarde
tk.Button(root, text="Enregistrer", command=save_data).grid(row=11, column=0, columnspan=2)

root.mainloop()
