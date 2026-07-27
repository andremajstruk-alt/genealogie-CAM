import tkinter as tk
from tkinter import ttk

root = tk.Tk()
root.title("Exemple Treeview")
root.geometry("600x300")

# Création du Treeview
colonnes = ("Role", "Nom complet", "Naissance", "Décès")
tree = ttk.Treeview(root, columns=colonnes, show="headings")

# Configuration des en-têtes
tree.heading("Role", text="Rôle")
tree.heading("Nom complet", text="Nom complet")
tree.heading("Naissance", text="Naissance")
tree.heading("Décès", text="Décès")

# Configuration des colonnes
tree.column("Role", width=100, anchor="w", stretch=False)
tree.column("Nom complet", width=200, anchor="w", stretch=True)   # ← colonne extensible
tree.column("Naissance", width=80, anchor="center", stretch=False)
tree.column("Décès", width=80, anchor="center", stretch=False)

# Quelques données
tree.insert("", "end", values=("Individu", "Jean Dupont", "01/01/1980", ""))
tree.insert("", "end", values=("Époux/Épouse", "Marie Curie", "02/02/1985", ""))
tree.insert("", "end", values=("Enfant", "Pierre Dupont", "03/03/2010", ""))

tree.pack(fill="both", expand=True)

root.mainloop()

