#  Voici un squelette complet minimal (en un seul fichier) que tu peux exécuter tout de suite pour tester le fonctionnement des deux fenêtres :


import tkinter as tk
from tkinter import ttk

# ===============================
# Fenêtre d'accueil
# ===============================
class FenetreAccueil(ttk.Frame):
    def __init__(self, parent, on_select_db):
        super().__init__(parent)
        self.pack(fill="both", expand=True)

        ttk.Label(self, text="Choisir une base de données").pack(pady=10)

        self.db_path = tk.StringVar(value=r"C:\PERSO\genealogie\CAM\bases\dev\genealogie.db")
        ttk.Entry(self, textvariable=self.db_path, width=60).pack(pady=5)

        ttk.Button(self, text="Sélectionner", command=self.valider).pack(pady=5)
        ttk.Button(self, text="Quitter", command=parent.quit).pack(pady=5)

        self.on_select_db = on_select_db

    def valider(self):
        # Récupère le chemin saisi
        db_path = self.db_path.get()
        self.on_select_db(db_path)


# ===============================
# Fenêtre principale
# ===============================
class FenetrePrincipale(tk.Toplevel):
    def __init__(self, db_path):
        super().__init__()  # Toplevel
        self.title("Cumberland Family Tree - Clone")
        self.geometry("900x600")

        ttk.Label(self, text=f"Base : {db_path}").pack(pady=20)

        # Bouton Quitter
        ttk.Button(self, text="Quitter", command=self.destroy).pack(pady=10)


# ===============================
# Programme principal
# ===============================
def lancer_fenetre_principale(db_path):
    """Crée la fenêtre principale et ferme l'accueil"""
    FenetrePrincipale(db_path)
    # Cache ou détruit la fenêtre d’accueil :
    root.withdraw()  # cache la fenêtre d'accueil
    # root.destroy()  # à utiliser si tu veux fermer complètement l'accueil


root = tk.Tk()
root.title("Fenêtre d’accueil")

FenetreAccueil(root, lancer_fenetre_principale)

root.mainloop()

