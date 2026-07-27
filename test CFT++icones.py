import tkinter as tk
from tkinter import ttk
from functools import partial

def main():
    root = tk.Tk()
    root.title("Cumberland Family Tree - Clone")
    root.geometry("950x600")

    # ------------------------
    # 1. Menu principal
    # ------------------------
    menubar = tk.Menu(root)
    root.config(menu=menubar)

    fichier_menu = tk.Menu(menubar, tearoff=0)
    fichier_menu.add_command(label="Nouveau")
    fichier_menu.add_command(label="Ouvrir")
    fichier_menu.add_separator()
    fichier_menu.add_command(label="Quitter", command=root.quit)
    menubar.add_cascade(label="Fichier", menu=fichier_menu)

    personnes_menu = tk.Menu(menubar, tearoff=0)
    personnes_menu.add_command(label="Ajouter une personne")
    menubar.add_cascade(label="Personnes", menu=personnes_menu)

    # ------------------------
    # 2. Toolbar avec icônes PNG
    # ------------------------
    toolbar = tk.Frame(root, bd=1, relief=tk.RAISED)

    icons = {
        "Nouveau": "icones/new.png",
        "Sauver": "icones/save.png",
        "Visualiser": "icones/view.png",
        "Recherche": "icones/search.png",
        "Arbre": "icones/tree.png",
        "Adr": "icones/address.png",
        "Div": "icones/divorce.png",
        "Sources": "icones/source.png",
        "Doc": "icones/doc.png",
        "Aide": "icones/help.png"
    }

    images = {}
    for name, path in icons.items():
        try:
            images[name] = tk.PhotoImage(file=path)
            btn = tk.Button(toolbar, image=images[name], relief=tk.FLAT, command=partial(print, f"{name} cliqué"))
            btn.pack(side=tk.LEFT, padx=2, pady=2)
        except Exception as e:
            print(f"⚠️ Icône manquante: {path} ({e})")

    toolbar.pack(side=tk.TOP, fill=tk.X)

    # ------------------------
    # 3. Onglets
    # ------------------------
    notebook = ttk.Notebook(root)
    notebook.pack(fill="both", expand=True)

    # Groupe familial
    frame_fam = ttk.Frame(notebook)
    notebook.add(frame_fam, text="Groupe familial")

    colonnes = ("Nom", "Naissance", "Décès", "Âge")
    tree = ttk.Treeview(frame_fam, columns=colonnes, show="headings")
    for col in colonnes:
        tree.heading(col, text=col)
        tree.column(col, width=180)
    tree.pack(fill="both", expand=True)

    # Exemple de données
    tree.insert("", "end", values=("Nicolas MAJSTRUK", "3 I 1988", "", "37"))
    tree.insert("", "end", values=("Mbola Ny Aina ANDRIANAVO", "5 X 1991", "", "33"))
    tree.insert("", "end", values=("Nathan MAJSTRUK", "27 X 2021", "", "3"))

    # Autres onglets
    notebook.add(ttk.Frame(notebook), text="Ancêtres")
    notebook.add(ttk.Frame(notebook), text="Descendants")
    frame_chron = ttk.Frame(notebook)
    notebook.add(frame_chron, text="Chronique")
    tk.Text(frame_chron, height=10).pack(fill="both", expand=True)

    # ------------------------
    # 4. Barre de statut
    # ------------------------
    status = tk.Label(root, text="Base de données : demo | Nb personnes : 3", bd=1, relief=tk.SUNKEN, anchor=tk.W)
    status.pack(side=tk.BOTTOM, fill=tk.X)

    root.mainloop()

if __name__ == "__main__":
    main()
