import tkinter as tk
from tkinter import ttk

def interface():
    root = tk.Tk()
    root.title("Arbre généalogique")

    # Onglets
    notebook = ttk.Notebook(root)
    notebook.pack(fill="both", expand=True)

    # Onglet Groupe familial
    frame_fam = ttk.Frame(notebook)
    notebook.add(frame_fam, text="Groupe familial")

    # Tableau type Treeview
    colonnes = ("Nom", "Naissance", "Décès", "Âge")
    tree = ttk.Treeview(frame_fam, columns=colonnes, show="headings")

    for col in colonnes:
        tree.heading(col, text=col)
        tree.column(col, width=100)

    tree.pack(fill="both", expand=True)

    # Exemple de données
    tree.insert("", "end", values=("Nicolas MAJSTRUK", "3 I 1988", "", "37"))
    tree.insert("", "end", values=("Mbola Ny Aina ANDRIANAVO", "5 X 1991", "", "33"))
    tree.insert("", "end", values=("Nathan MAJSTRUK", "27 X 2021", "", "3"))

    # Onglet Chronique
    frame_chron = ttk.Frame(notebook)
    notebook.add(frame_chron, text="Chronique")

    txt = tk.Text(frame_chron)
    txt.pack(fill="both", expand=True)
    txt.insert("end", "Ici tu pourrais écrire la chronique multilingue...")

    root.mainloop()

interface()
