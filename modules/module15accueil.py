import tkinter as tk
from tkinter import filedialog, messagebox
import sqlite3

# -----------------------------------------------------
# Classe DB
# -----------------------------------------------------
class DB:
    def __init__(self, db_path):
        self.db_path = db_path
        self.conn = None
        self.cursor = None

    def connect(self):
        self.conn = sqlite3.connect(self.db_path)
        self.cursor = self.conn.cursor()

    def close(self):
        if self.conn:
            self.conn.close()
            self.conn = None
            self.cursor = None

    def commit(self):
        if self.conn:
            self.conn.commit()

    @property
    def nombre_individus(self):
        if not self.cursor:
            return 0
        try:
            self.cursor.execute("SELECT COUNT(*) FROM persons")
            return self.cursor.fetchone()[0]
        except sqlite3.OperationalError:
            return 0

    @property
    def nombre_familles(self):
        if not self.cursor:
            return 0
        try:
            self.cursor.execute("SELECT COUNT(*) FROM families")
            return self.cursor.fetchone()[0]
        except sqlite3.OperationalError:
            return 0

# -----------------------------------------------------
# Fenêtre principale après sélection DB
# -----------------------------------------------------
class MainApp(tk.Tk):
    def __init__(self, db_instance):
        super().__init__()
        self.db = db_instance
        self.title("Cumberland Family Tree - Clone")
        self.geometry("600x400")

        label = tk.Label(self, text=f"Base ouverte : {self.db.db_path}")
        label.pack(pady=10)

        stats = tk.Label(
            self, 
            text=f"Nb personnes : {self.db.nombre_individus} | Nb familles : {self.db.nombre_familles}"
        )
        stats.pack(pady=5)

        bouton_quit = tk.Button(self, text="Quitter", command=self.destroy)
        bouton_quit.pack(pady=20)

# -----------------------------------------------------
# Fenêtre d’accueil
# -----------------------------------------------------
class Accueil(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Choix de la base")
        self.geometry("400x200")

        tk.Label(self, text="Veuillez choisir une base de données :", font=("Arial", 12)).pack(pady=20)

        bouton_choisir = tk.Button(self, text="Ouvrir une base...", command=self.choisir_base)
        bouton_choisir.pack(pady=10)

    def choisir_base(self):
        filepath = filedialog.askopenfilename(
            title="Choisir une base SQLite",
            filetypes=[("SQLite DB", "*.db"), ("Tous fichiers", "*.*")]
        )
        if filepath:
            try:
                db = DB(filepath)
                db.connect()
                self.destroy()  # Ferme l’accueil
                app = MainApp(db)  # Lance l’appli principale
                app.mainloop()
            except Exception as e:
                messagebox.showerror("Erreur", f"Impossible d’ouvrir la base : {e}")

# -----------------------------------------------------
# Lancement
# -----------------------------------------------------
if __name__ == "__main__":
    accueil = Accueil()
    accueil.mainloop()


