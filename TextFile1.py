import sqlite3
import tkinter as tk
from tkinter import ttk
from functools import partial
from tkinter import messagebox, filedialog
from openpyxl import Workbook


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
    print(f" ok Base {DB_NAME} initialisée avec succès !")

def main():
    print("démarrage de main")

    root = tk.Tk()
    root.title("Cumberland Family Tree - Clone")
    root.geometry("950x600")

    # ------------------------
    # 1. Menu principal
    # ------------------------
    menubar = tk.Menu(root)
    root.config(menu=menubar)

    fichier_menu = tk.Menu(menubar, tearoff=0)
    fichier_menu.add_command(label="Nouveau")
    fichier_menu.add_command(label="Ouvrir")
    fichier_menu.add_separator()
    fichier_menu.add_command(label="Quitter", command=root.quit)
    menubar.add_cascade(label="Fichier", menu=fichier_menu)

    personnes_menu = tk.Menu(menubar, tearoff=0)
    personnes_menu.add_command(label="Ajouter une personne")
    menubar.add_cascade(label="Personnes", menu=personnes_menu)

    # ------------------------
    # 2. Toolbar avec icônes PNG
    # ------------------------
    toolbar = tk.Frame(root, bd=1, relief=tk.RAISED)

    icons = {
        "Nouveau": "icones/new.png",
        "Sauver": "icones/save.png",
        "Visualiser": "icones/view.png",
        "Recherche": "icones/search.png",
        "Arbre": "icones/tree.png",
        "Adr": "icones/address.png",
        "Div": "icones/divorce.png",
        "Sources": "icones/source.png",
        "Doc": "icones/doc.png",
        "Aide": "icones/help.png"
    }

    images = {}
    for name, path in icons.items():
        try:
            images[name] = tk.PhotoImage(file=path)
            btn = tk.Button(toolbar, image=images[name], relief=tk.FLAT, command=partial(print, f"{name} cliqué"))
            btn.pack(side=tk.LEFT, padx=2, pady=2)
        except Exception as e:
            print(f"⚠️ Icône manquante: {path} ({e})")

    toolbar.pack(side=tk.TOP, fill=tk.X)

    # ------------------------
    # 3. Onglets
    # ------------------------
    notebook = ttk.Notebook(root)
    notebook.pack(fill="both", expand=True)

    # Groupe familial
    frame_fam = ttk.Frame(notebook)
    notebook.add(frame_fam, text="Groupe familial")

    colonnes = ("Nom", "Naissance", "Décès", "Âge")
    tree = ttk.Treeview(frame_fam, columns=colonnes, show="headings")
    for col in colonnes:
        tree.heading(col, text=col)
        tree.column(col, width=180)
    tree.pack(fill="both", expand=True)

    # Exemple de données
    tree.insert("", "end", values=("Nicolas MAJSTRUK", "3 I 1988", "", "37"))
    tree.insert("", "end", values=("Mbola Ny Aina ANDRIANAVO", "5 X 1991", "", "33"))
    tree.insert("", "end", values=("Nathan MAJSTRUK", "27 X 2021", "", "3"))

    # Autres onglets
    notebook.add(ttk.Frame(notebook), text="Ancêtres")
    notebook.add(ttk.Frame(notebook), text="Descendants")
    frame_chron = ttk.Frame(notebook)
    notebook.add(frame_chron, text="Chronique")
    tk.Text(frame_chron, height=10).pack(fill="both", expand=True)

    # ------------------------
    # 4. Barre de statut
    # ------------------------
    status = tk.Label(root, text="Base de données : demo | Nb personnes : 3", bd=1, relief=tk.SUNKEN, anchor=tk.W)
    status.pack(side=tk.BOTTOM, fill=tk.X)

    root.mainloop()
    print("fin de main")

def load_data(search_term=None):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    query = """
    SELECT p.id, p.first_name, p.last_name, p.gender, p.birth_date,
           e.type, e.date, e.place,
           t.language, t.text
    FROM Person p
    LEFT JOIN Event e ON e.person_id = p.id
    LEFT JOIN EventText t ON t.event_id = e.id
    """
    params = []
    if search_term:
        query += " WHERE p.last_name LIKE ? OR p.first_name LIKE ? "
        params = [f"%{search_term}%", f"%{search_term}%"]

    query += " ORDER BY p.id, e.id;"
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    return rows

def display_data(search_term=None):
    rows = load_data(search_term)
    text_area.delete("1.0", tk.END)

    if not rows:
        text_area.insert(tk.END, "⚠️ Aucune donnée trouvée.\n")
        return

    current_person = None
    current_event = None

    for row in rows:
        person_id, fname, lname, gender, bdate, etype, edate, eplace, lang, etext = row

        if person_id != current_person:
            text_area.insert(tk.END, f"\nPersonne #{person_id}: {fname} {lname} ({gender}), né(e): {bdate}\n")
            current_person = person_id
            current_event = None

        if etype and (etype != current_event):
            text_area.insert(tk.END, f"  Événement: {etype} - {edate} à {eplace}\n")
            current_event = etype

        if lang and etext:
            text_area.insert(tk.END, f"    [{lang}] {etext}\n")

def export_excel(search_term=None):
    rows = load_data(search_term)
    if not rows:
        messagebox.showwarning("Export", "Aucune donnée à exporter.")
        return

    wb = Workbook()
    ws = wb.active
    ws.title = "Genealogie"

    headers = ["ID Personne", "Prénom", "Nom", "Genre", "Naissance",
               "Type événement", "Date événement", "Lieu",
               "Langue", "Texte"]
    ws.append(headers)

    for row in rows:
        ws.append(row)

    file_path = filedialog.asksaveasfilename(defaultextension=".xlsx",
                                             filetypes=[("Excel files", "*.xlsx")],
                                             title="Enregistrer sous...")
    if file_path:
        wb.save(file_path)
        messagebox.showinfo("Export", f"Données exportées dans {file_path}")

if __name__ == "__main__":
    init_db()
    main()