import sqlite3
import tkinter as tk
from tkinter import messagebox, filedialog
from openpyxl import Workbook

DB_NAME = "genealogie.db"

def load_data():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
    SELECT p.id, p.first_name, p.last_name, p.gender, p.birth_date,
           e.type, e.date, e.place,
           t.language, t.text
    FROM Person p
    LEFT JOIN Event e ON e.person_id = p.id
    LEFT JOIN EventText t ON t.event_id = e.id
    ORDER BY p.id, e.id;
    """)
    rows = cursor.fetchall()
    conn.close()
    return rows

def display_data():
    rows = load_data()
    text_area.delete("1.0", tk.END)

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

def export_excel():
    rows = load_data()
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

frame = tk.Frame(root)
frame.pack(fill="both", expand=True)

text_area = tk.Text(frame, wrap="word", width=100, height=30)
text_area.pack(side="left", fill="both", expand=True)

scrollbar = tk.Scrollbar(frame, command=text_area.yview)
scrollbar.pack(side="right", fill="y")
text_area.config(yscrollcommand=scrollbar.set)

btn_frame = tk.Frame(root)
btn_frame.pack(pady=5)

tk.Button(btn_frame, text="Recharger", command=display_data).pack(side="left", padx=5)
tk.Button(btn_frame, text="Exporter Excel", command=export_excel).pack(side="left", padx=5)

display_data()

root.mainloop()
