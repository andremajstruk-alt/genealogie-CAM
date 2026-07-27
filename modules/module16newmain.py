import tkinter as tk
from tkinter import filedialog, messagebox, ttk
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
# Fenêtre principale de l'application
# -----------------------------------------------------
class MainApp(tk.Tk):
    def __init__(self, db_instance):
        super().__init__()
        self.db = db_instance

        self.title("Cumberland Family Tree - Python")
        self.geometry("800x600")

        # --- Menu ---
        menubar = tk.Menu(self)
        self.config(menu=menubar)
        menu_fichier = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Fichier", menu=menu_fichier)
        menu_fichier.add_command(label="Quitter", command=self.destroy)

        # --- Toolbar ---
        toolbar = tk.Frame(self, bd=1, relief=tk.RAISED)
        boutons = ["Nouveau", "Sauver", "Visualiser", "Recherche", "Arbre", "Adr", "Div", "Sources", "Doc", "Aide"]
        self.buttons = {}

        for b in boutons:
            btn = tk.Button(toolbar, text=b, relief=tk.FLAT)
            btn.pack(side=tk.LEFT, padx=2, pady=2)
            self.buttons[b] = btn

        toolbar.pack(side=tk.TOP, fill=tk.X)

        # --- Notebook (onglets) ---
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True)

        # Onglet par défaut : stats DB
        frame_stats = tk.Frame(self.notebook)
        self.notebook.add(frame_stats, text="Statistiques")

        label = tk.Label(frame_stats, text=f"Base ouverte : {self.db.db_path}")
        label.pack(pady=10)

        stats = tk.Label(
            frame_stats, 
            text=f"Nb personnes : {self.db.nombre_individus} | Nb familles : {self.db.nombre_familles}"
        )
        stats.pack(pady=5)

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
                self.destroy()  # ferme l'accueil
                app = MainApp(db)  # lance la fenêtre principale
                app.mainloop()
            except Exception as e:
                messagebox.showerror("Erreur", f"Impossible d’ouvrir la base : {e}")

# -----------------------------------------------------
# Lancement du programme
# -----------------------------------------------------
if __name__ == "__main__":
    accueil = Accueil()
    accueil.mainloop()

