import tkinter as tk
from tkinter import filedialog, messagebox
import json
import os
import sqlite3

CONFIG_FILE = "config.json"

# ------------------------
# Classe DB (simplifiée)
# ------------------------
class DB:
    def __init__(self, path):
        self.path = path
        self.conn = None

    def connect(self):
        self.conn = sqlite3.connect(self.path)
        print(f"Connexion ouverte sur {self.path}")

    def commit(self):
        if self.conn:
            self.conn.commit()

    def close(self):
        if self.conn:
            self.conn.close()
            print("Connexion fermée")

# ------------------------
# Gestion du fichier JSON
# ------------------------
def charger_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f).get("bases", [])
    return []

def sauvegarder_config(bases):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump({"bases": bases}, f, indent=2)

# ------------------------
# Fenêtre principale (à remplacer par ton projet)
# ------------------------
class FenetrePrincipale(tk.Toplevel):
    def __init__(self, db: DB):
        super().__init__()
        self.db = db
        self.title("CFT Clone - Fenêtre principale")
        self.geometry("800x600")
        tk.Label(self, text=f"Base en cours : {db.path}").pack(pady=20)
        tk.Button(self, text="Fermer", command=self.destroy).pack(pady=10)

# ------------------------
# Fenêtre d'accueil
# ------------------------
class FenetreAccueil(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Sélection de la base")
        self.geometry("500x300")

        # Liste des bases connues
        self.bases = charger_config()

        self.listbox = tk.Listbox(self, selectmode=tk.SINGLE)
        self.listbox.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.remplir_listbox()

        # Boutons
        frame_btn = tk.Frame(self)
        frame_btn.pack(fill=tk.X, pady=5)

        tk.Button(frame_btn, text="Sélection", command=self.selectionner).pack(side=tk.LEFT, padx=5)
        tk.Button(frame_btn, text="Retirer", command=self.retirer).pack(side=tk.LEFT, padx=5)
        tk.Button(frame_btn, text="Nouvelle base", command=self.nouvelle_base).pack(side=tk.LEFT, padx=5)
        tk.Button(frame_btn, text="Browse", command=self.browse).pack(side=tk.LEFT, padx=5)
        tk.Button(frame_btn, text="Sortie", command=self.quit).pack(side=tk.RIGHT, padx=5)

    def remplir_listbox(self):
        self.listbox.delete(0, tk.END)
        for base in self.bases:
            self.listbox.insert(tk.END, base)

    def selectionner(self):
        sel = self.listbox.curselection()
        if not sel:
            messagebox.showwarning("Avertissement", "Sélectionnez une base.")
            return
        base = self.bases[sel[0]]

        # Crée une instance DB
        db = DB(base)
        db.connect()

        # Lance la fenêtre principale
        FenetrePrincipale(db)

    def retirer(self):
        sel = self.listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        del self.bases[idx]
        self.remplir_listbox()
        sauvegarder_config(self.bases)

    def nouvelle_base(self):
        fichier = filedialog.asksaveasfilename(
            title="Nouvelle base",
            defaultextension=".db",
            filetypes=[("SQLite Database", "*.db")]
        )
        if fichier:
            if not os.path.exists(fichier):
                open(fichier, "w").close()  # crée un fichier vide
            self.bases.append(fichier)
            self.remplir_listbox()
            sauvegarder_config(self.bases)

    def browse(self):
        fichier = filedialog.askopenfilename(
            title="Ouvrir une base existante",
            filetypes=[("SQLite Database", "*.db"), ("Tous les fichiers", "*.*")]
        )
        if fichier:
            if fichier not in self.bases:
                self.bases.append(fichier)
                self.remplir_listbox()
                sauvegarder_config(self.bases)

# ------------------------
# Lancement
# ------------------------
if __name__ == "__main__":
    app = FenetreAccueil()
    app.mainloop()

