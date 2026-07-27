import tkinter as tk
from tkinter import messagebox
import sqlite3

DB_NAME = r"C:\PERSO\genealogie\CAM\modules\genealogie.db"

def save_data(entry_first_name, entry_last_name, entry_gender, entry_birth,
              entry_event_type, entry_event_date, entry_event_place,
              entry_lang1, entry_text1, entry_lang2, entry_text2, win):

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
    cursor.execute("INSERT INTO Persons (first_name, last_name, gender, birth_date) VALUES (?, ?, ?, ?)",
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
    win.destroy()  # ferme juste la fenêtre de saisie


def ouvrir_saisie(parent):
    # Crée une nouvelle fenêtre enfant
    win = tk.Toplevel(parent)
    win.title("Saisie généalogique simple")

    # Personne
    tk.Label(win, text="Prénom").grid(row=0, column=0)
    entry_first_name = tk.Entry(win)
    entry_first_name.grid(row=0, column=1)

    tk.Label(win, text="Nom").grid(row=1, column=0)
    entry_last_name = tk.Entry(win)
    entry_last_name.grid(row=1, column=1)

    tk.Label(win, text="Genre (M/F/U)").grid(row=2, column=0)
    entry_gender = tk.Entry(win)
    entry_gender.grid(row=2, column=1)

    tk.Label(win, text="Date de naissance").grid(row=3, column=0)
    entry_birth = tk.Entry(win)
    entry_birth.grid(row=3, column=1)

    # Événement
    tk.Label(win, text="Type d’événement").grid(row=4, column=0)
    entry_event_type = tk.Entry(win)
    entry_event_type.grid(row=4, column=1)

    tk.Label(win, text="Date événement").grid(row=5, column=0)
    entry_event_date = tk.Entry(win)
    entry_event_date.grid(row=5, column=1)

    tk.Label(win, text="Lieu événement").grid(row=6, column=0)
    entry_event_place = tk.Entry(win)
    entry_event_place.grid(row=6, column=1)

    # Texte multilingue
    tk.Label(win, text="Langue 1").grid(row=7, column=0)
    entry_lang1 = tk.Entry(win)
    entry_lang1.grid(row=7, column=1)

    tk.Label(win, text="Texte 1").grid(row=8, column=0)
    entry_text1 = tk.Text(win, height=3, width=30)
    entry_text1.grid(row=8, column=1)

    tk.Label(win, text="Langue 2").grid(row=9, column=0)
    entry_lang2 = tk.Entry(win)
    entry_lang2.grid(row=9, column=1)

    tk.Label(win, text="Texte 2").grid(row=10, column=0)
    entry_text2 = tk.Text(win, height=3, width=30)
    entry_text2.grid(row=10, column=1)

    # Bouton sauvegarde (on passe les champs en paramètres à save_data)
    tk.Button(
        win, text="Enregistrer",
        command=lambda: save_data(entry_first_name, entry_last_name, entry_gender, entry_birth,
                                  entry_event_type, entry_event_date, entry_event_place,
                                  entry_lang1, entry_text1, entry_lang2, entry_text2, win)
    ).grid(row=11, column=0, columnspan=2)

