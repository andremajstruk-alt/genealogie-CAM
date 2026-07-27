# iu_event permet de choisir un event depuis une liste deroulante
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from init_db import get_connection

class EventForm(tk.Toplevel):
    def __init__(self, master, person_id=None):
        super().__init__(master)
        self.title("Saisie d'un événement")
        self.geometry("400x300")
        self.person_id = person_id

        # Récupérer la liste des événements GEDCOM
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT id, gedcom_code, label FROM event_types ORDER BY label")
        self.event_types = cur.fetchall()
        conn.close()

        # Variables Tkinter
        self.type_var = tk.StringVar()
        self.date_var = tk.StringVar()
        self.place_var = tk.StringVar()
        self.lang_var = tk.StringVar(value="fr")
        self.text_var = tk.StringVar()

        # Widgets
        ttk.Label(self, text="Type d'événement :").pack(anchor="w", padx=10, pady=5)
        self.type_cb = ttk.Combobox(self, textvariable=self.type_var, state="readonly",
                                    values=[f"{code} - {label}" for _, code, label in self.event_types])
        self.type_cb.pack(fill="x", padx=10)

        ttk.Label(self, text="Date :").pack(anchor="w", padx=10, pady=5)
        ttk.Entry(self, textvariable=self.date_var).pack(fill="x", padx=10)

        ttk.Label(self, text="Lieu :").pack(anchor="w", padx=10, pady=5)
        ttk.Entry(self, textvariable=self.place_var).pack(fill="x", padx=10)

        ttk.Label(self, text="Langue du texte :").pack(anchor="w", padx=10, pady=5)
        ttk.Entry(self, textvariable=self.lang_var).pack(fill="x", padx=10)

        ttk.Label(self, text="Texte de chronique :").pack(anchor="w", padx=10, pady=5)
        ttk.Entry(self, textvariable=self.text_var).pack(fill="x", padx=10)

        ttk.Button(self, text="Enregistrer", command=self.save_event).pack(pady=15)

    def save_event(self):
        if not self.type_var.get():
            messagebox.showerror("Erreur", "Veuillez sélectionner un type d'événement.")
            return

        # Trouver l'ID du type sélectionné
        type_code = self.type_var.get().split(" - ")[0]
        type_id = next((id_ for id_, code, _ in self.event_types if code == type_code), None)

        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO events (person_id, type_id, date, place)
            VALUES (?, ?, ?, ?)
        """, (self.person_id, type_id, self.date_var.get(), self.place_var.get()))
        event_id = cur.lastrowid

        # Texte multilingue
        if self.text_var.get():
            cur.execute("""
                INSERT INTO texts (event_id, lang, content)
                VALUES (?, ?, ?)
            """, (event_id, self.lang_var.get(), self.text_var.get()))

        conn.commit()
        conn.close()

        messagebox.showinfo("Succès", "Événement enregistré avec succès ✅")
        self.destroy()


# Test direct
if __name__ == "__main__":
    root = tk.Tk()
    root.withdraw()  # on cache la fenêtre principale
    EventForm(root, person_id=1)  # par ex. pour la personne ID=1
    root.mainloop()
