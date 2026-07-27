# branchement de la saisie d'un event depuis un bouton du frame

import tkinter as tk
from tkinter import ttk, messagebox
from iu_event import EventForm   # la fenêtre de saisie d’événement
from init_db import get_connection

class MainApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Prototype Généalogie")
        self.geometry("800x600")

        # --- Barre d’icônes ---
        toolbar = tk.Frame(self, bd=1, relief="raised")
        toolbar.pack(side="top", fill="x")

        btn_search = tk.Button(toolbar, text="🔍 Recherche individu", command=self.open_search)
        btn_search.pack(side="left", padx=2, pady=2)

        btn_event = tk.Button(toolbar, text="📅 Nouvel événement", command=self.open_event_form)
        btn_event.pack(side="left", padx=2, pady=2)

        btn_quit = tk.Button(toolbar, text="❌ Quitter", command=self.quit)
        btn_quit.pack(side="left", padx=2, pady=2)

        # --- Zone principale ---
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True)

        self.tab_home = tk.Frame(self.notebook)
        self.notebook.add(self.tab_home, text="Accueil")

        self.label = tk.Label(self.tab_home, text="Bienvenue dans le prototype de généalogie", font=("Arial", 14))
        self.label.pack(pady=50)

    def open_search(self):
        # pour l’instant on fait simple
        messagebox.showinfo("Recherche", "Ici on ouvrira la fenêtre de recherche existante ✅")

    def open_event_form(self):
        # pour tester, on prend person_id = 1
        EventForm(self, person_id=1)


if __name__ == "__main__":
    app = MainApp()
    app.mainloop()
