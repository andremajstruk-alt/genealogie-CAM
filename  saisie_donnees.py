import tkinter as tk
from tkinter import messagebox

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

def ouvrir_saisie():
    if parent is None:
        parent = tk._default_root

    fen = tk.Toplevel(parent)
    fen.title("Saisie d'une personne")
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


#
#   def enregistrer():
#        nom = entry_nom.get()
#        prenom = entry_prenom.get()
#        if nom and prenom:
#            messagebox.showinfo("OK", f"Personne ajoutée : {prenom} {nom}")
#            saisie_win.destroy()  # ferme la fenêtre après saisie
#        else:
#            messagebox.showwarning("Erreur", "Nom et prénom obligatoires")

#    btn_save = tk.Button(saisie_win, text="Enregistrer", command=enregistrer)
#    btn_save.grid(row=2, column=0, columnspan=2, pady=5)

# --- Fenêtre principale (recherche) ---
root = tk.Tk()
root.title("Recherche")

# Ici tu aurais déjà ton affichage des résultats
tk.Label(root, text="Résultats de recherche...").pack(pady=20)

# Ajout du bouton "Saisie"
btn_saisie = tk.Button(root, text="Nouvelle saisie", command=ouvrir_saisie)
btn_saisie.pack(pady=10)

root.mainloop()
