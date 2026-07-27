import sqlite3
import tkinter as tk
from tkinter import messagebox, filedialog
from openpyxl import Workbook

DB_NAME = "genealogie.db"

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

# Interface
root = tk.Tk()
root.title("Visualisation généalogique")

# Zone recherche
search_frame = tk.Frame(root)
search_frame.pack(pady=5)

tk.Label(search_frame, text="Rechercher par nom:").pack(side="left", padx=5)
search_entry = tk.Entry(search_frame, width=30)
search_entry.pack(side="left", padx=5)

def do_search():
    term = search_entry.get().strip()
    display_data(term)

tk.Button(search_frame, text="Rechercher", command=do_search).pack(side="left", padx=5)
tk.Button(search_frame, text="Réinitialiser", command=lambda: display_data(None)).pack(side="left", padx=5)

# Zone affichage
frame = tk.Frame(root)
frame.pack(fill="both", expand=True)

text_area = tk.Text(frame, wrap="word", width=100, height=30)
text_area.pack(side="left", fill="both", expand=True)

scrollbar = tk.Scrollbar(frame, command=text_area.yview)
scrollbar.pack(side="right", fill="y")
text_area.config(yscrollcommand=scrollbar.set)

# Boutons bas
btn_frame = tk.Frame(root)
btn_frame.pack(pady=5)

tk.Button(btn_frame, text="Recharger tout", command=lambda: display_data(None)).pack(side="left", padx=5)
tk.Button(btn_frame, text="Exporter Excel", command=lambda: export_excel(search_entry.get().strip() or None)).pack(side="left", padx=5)

# Chargement initial
display_data()

root.mainloop()
