import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3

# ====================
# Connexion base SQLite
# ====================
conn = sqlite3.connect(r"C:\PERSO\genealogie\CAM\genealogiev1.db")
cur = conn.cursor()

# Création tables si inexistantes
cur.execute("""
    CREATE TABLE IF NOT EXISTS Person (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        first_name TEXT NOT NULL,
        last_name TEXT NOT NULL,
        gender TEXT CHECK(gender IN ('M','F','U')) DEFAULT 'U',
        birth_date TEXT,
        death_date TEXT
    );
    """)
cur.execute("""
    CREATE TABLE IF NOT EXISTS Family (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        father_id INTEGER,
        mother_id INTEGER,
        FOREIGN KEY(father_id) REFERENCES Person(id),
        FOREIGN KEY(mother_id) REFERENCES Person(id)
    );
    """)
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

# ====================
# Fonctions utilitaires
# ====================
def get_person(pid):
    cur.execute("SELECT id, firstname, lastname, birthdate FROM person WHERE id=?", (pid,))
    return cur.fetchone()

def get_family(fid):
    cur.execute("SELECT father_id, mother_id, children FROM families WHERE id=?", (fid,))
    return cur.fetchone()

# ====================
# Onglet Famille
# ====================
def refresh_family_view():
    # Effacer contenu
    for w in frame_family.winfo_children():
        w.destroy()

    # Pour ce prototype on affiche la première famille
    cur.execute("SELECT id FROM family LIMIT 1")

    fam = cur.fetchone()
    if not fam:
        tk.Label(frame_family, text="Aucune famille enregistrée").pack(pady=20)
        return

    fid = fam[0]
    father_id, mother_id, children = get_family(fid)

    father = get_person(father_id)
    mother = get_person(mother_id)

    tk.Label(frame_family, text="Famille n°" + str(fid), font=("Arial", 12, "bold")).pack(pady=5)

    # Père
    if father:
        tk.Label(frame_family, text=f"Père : {father[1]} {father[2]} ({father[3] or 'date inconnue'})").pack(anchor="w")
    # Mère
    if mother:
        tk.Label(frame_family, text=f"Mère : {mother[1]} {mother[2]} ({mother[3] or 'date inconnue'})").pack(anchor="w")

    # Enfants
    if children:
        tk.Label(frame_family, text="Enfants :", font=("Arial", 10, "bold")).pack(anchor="w", pady=5)
        child_ids = [c.strip() for c in children.split(",") if c.strip()]
        for cid in child_ids:
            person = get_person(cid)
            if person:
                tk.Label(frame_family, text=f" - {person[1]} {person[2]} ({person[3] or 'date inconnue'})").pack(anchor="w")

# ====================
# Fenêtre de saisie famille
# ====================
def open_family_window():
    fam = tk.Toplevel(root)
    fam.title("Saisie d'une famille")

    tk.Label(fam, text="Père (Prénom Nom) :").grid(row=0, column=0, padx=5, pady=5)
    entry_father = tk.Entry(fam)
    entry_father.grid(row=0, column=1, padx=5, pady=5)

    tk.Label(fam, text="Date naissance père (AAAA-MM-JJ) :").grid(row=1, column=0, padx=5, pady=5)
    entry_father_birth = tk.Entry(fam)
    entry_father_birth.grid(row=1, column=1, padx=5, pady=5)

    tk.Label(fam, text="Mère (Prénom Nom) :").grid(row=2, column=0, padx=5, pady=5)
    entry_mother = tk.Entry(fam)
    entry_mother.grid(row=2, column=1, padx=5, pady=5)

    tk.Label(fam, text="Date naissance mère (AAAA-MM-JJ) :").grid(row=3, column=0, padx=5, pady=5)
    entry_mother_birth = tk.Entry(fam)
    entry_mother_birth.grid(row=3, column=1, padx=5, pady=5)

    tk.Label(fam, text="Enfants (Prénom Nom;date, séparés par ;) :").grid(row=4, column=0, padx=5, pady=5)
    entry_children = tk.Entry(fam, width=50)
    entry_children.grid(row=4, column=1, padx=5, pady=5)

    def save_family():
        # Père
        pf = entry_father.get().split(" ")
        cur.execute("INSERT INTO person (first_name, last_name, birth_date) VALUES (?, ?, ?)",
                    (pf[0], " ".join(pf[1:]), entry_father_birth.get()))
        father_id = cur.lastrowid

        # Mère
        mf = entry_mother.get().split(" ")
        cur.execute("INSERT INTO person (first_name, last_name, birth_date) VALUES (?, ?, ?)",
                    (mf[0], " ".join(mf[1:]), entry_mother_birth.get()))
        mother_id = cur.lastrowid

        # Enfants
        child_ids = []
        if entry_children.get():
            enfants = entry_children.get().split(";")
            for e in enfants:
                parts = e.split(",")
                name = parts[0].strip().split(" ")
                birth = parts[1].strip() if len(parts) > 1 else None
                cur.execute("INSERT INTO person (first_name, last_name, birth_date) VALUES (?, ?, ?)",
                            (name[0], " ".join(name[1:]), birth))
                child_ids.append(str(cur.lastrowid))

        # Famille
        cur.execute("INSERT INTO family (father_id, mother_id, children) VALUES (?, ?, ?)",
                    (father_id, mother_id, ",".join(child_ids)))
        conn.commit()
        messagebox.showinfo("OK", "Famille enregistrée !")
        fam.destroy()
        refresh_family_view()

    tk.Button(fam, text="Enregistrer", command=save_family).grid(row=5, column=0, columnspan=2, pady=10)

# ====================
# Fenêtre principale
# ====================
root = tk.Tk()
root.title("Généalogie - Prototype")

notebook = ttk.Notebook(root)
notebook.pack(fill="both", expand=True)

# Onglet Famille
frame_family = tk.Frame(notebook)
notebook.add(frame_family, text="Famille")
refresh_family_view()

# Onglet Saisie
frame_saisie = tk.Frame(notebook)
notebook.add(frame_saisie, text="Saisie")
tk.Button(frame_saisie, text="Nouvelle famille", command=open_family_window).pack(pady=20)

root.mainloop()
