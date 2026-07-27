import tkinter as tk
from tkinter import messagebox
import sqlite3

# ====================
# Connexion base SQLite
# ====================
conn = sqlite3.connect("genealogie.db")
cur = conn.cursor()

# Création tables si inexistantes
cur.execute("""
CREATE TABLE IF NOT EXISTS persons (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    firstname TEXT,
    lastname TEXT
)
""")
cur.execute("""
CREATE TABLE IF NOT EXISTS families (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    father_id INTEGER,
    mother_id INTEGER,
    children TEXT
)
""")
conn.commit()


# ====================
# Fenêtre de recherche
# ====================
def open_research_window():
    recherche = tk.Toplevel(root)
    recherche.title("Recherche de personne")

    tk.Label(recherche, text="Nom :").grid(row=0, column=0, padx=5, pady=5)
    entry_nom = tk.Entry(recherche)
    entry_nom.grid(row=0, column=1, padx=5, pady=5)

    def do_search():
        nom = entry_nom.get()
        cur.execute("SELECT id, firstname, lastname FROM persons WHERE lastname LIKE ?", ('%' + nom + '%',))
        results = cur.fetchall()
        listbox.delete(0, tk.END)
        for r in results:
            listbox.insert(tk.END, f"{r[0]} - {r[1]} {r[2]}")

    tk.Button(recherche, text="Rechercher", command=do_search).grid(row=0, column=2, padx=5, pady=5)

    listbox = tk.Listbox(recherche, width=50)
    listbox.grid(row=1, column=0, columnspan=3, padx=5, pady=5)


# ====================
# Fenêtre de saisie famille
# ====================
def open_family_window():
    fam = tk.Toplevel(root)
    fam.title("Saisie d'une famille")

    # Père
    tk.Label(fam, text="Père :").grid(row=0, column=0, padx=5, pady=5)
    entry_father = tk.Entry(fam)
    entry_father.grid(row=0, column=1, padx=5, pady=5)

    # Mère
    tk.Label(fam, text="Mère :").grid(row=1, column=0, padx=5, pady=5)
    entry_mother = tk.Entry(fam)
    entry_mother.grid(row=1, column=1, padx=5, pady=5)

    # Enfants (liste séparée par virgule)
    tk.Label(fam, text="Enfants (séparés par virgules) :").grid(row=2, column=0, padx=5, pady=5)
    entry_children = tk.Entry(fam, width=40)
    entry_children.grid(row=2, column=1, padx=5, pady=5)

    def save_family():
        father = entry_father.get()
        mother = entry_mother.get()
        children = entry_children.get()

        # Création père
        cur.execute("INSERT INTO persons (firstname, lastname) VALUES (?, ?)", (father, ""))
        father_id = cur.lastrowid

        # Création mère
        cur.execute("INSERT INTO persons (firstname, lastname) VALUES (?, ?)", (mother, ""))
        mother_id = cur.lastrowid

        # Sauvegarde famille
        cur.execute("INSERT INTO families (father_id, mother_id, children) VALUES (?, ?, ?)",
                    (father_id, mother_id, children))
        conn.commit()
        messagebox.showinfo("OK", "Famille enregistrée !")

    tk.Button(fam, text="Enregistrer", command=save_family).grid(row=3, column=0, columnspan=2, pady=10)


# ====================
# Fenêtre principale
# ====================
root = tk.Tk()
root.title("Généalogie - Prototype")

toolbar = tk.Frame(root, bd=1, relief=tk.RAISED)
toolbar.pack(side=tk.TOP, fill=tk.X)

# Bouton Recherche
btn_recherche = tk.Button(toolbar, text="Recherche", command=open_research_window)
btn_recherche.pack(side=tk.LEFT, padx=2, pady=2)

# Bouton Famille
btn_famille = tk.Button(toolbar, text="Famille", command=open_family_window)
btn_famille.pack(side=tk.LEFT, padx=2, pady=2)

# Zone de statut
status = tk.Label(root, text="Prêt", bd=1, relief=tk.SUNKEN, anchor=tk.W)
status.pack(side=tk.BOTTOM, fill=tk.X)

root.mainloop()
