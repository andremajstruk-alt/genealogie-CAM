# programe le plus ressemblant à CFT

import tkinter as tk
from tkinter import ttk
from modules.saisie_donneesV2 import save_data, ouvrir_saisie
from modules.module11 import GroupeFamilial
from modules.module12recherche import FenetreRecherche



def main():
    root = tk.Tk()
    root.title("Cumberland Family Tree - Clone")
    root.geometry("900x600")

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
    personnes_menu.add_command(label="Ajouter une personne", command=lambda: ouvrir_saisie(root))
    menubar.add_cascade(label="Personnes", menu=personnes_menu)

    outils_menu = tk.Menu(menubar, tearoff=0)
    outils_menu.add_command(label="Options")
    menubar.add_cascade(label="Outils", menu=outils_menu)

    editeurs_menu = tk.Menu(menubar, tearoff=0)
    editeurs_menu.add_command(label="Éditeur texte")
    menubar.add_cascade(label="Éditeurs", menu=editeurs_menu)

    options_menu = tk.Menu(menubar, tearoff=0)
    options_menu.add_command(label="Préférences")
    menubar.add_cascade(label="Options", menu=options_menu)

    aide_menu = tk.Menu(menubar, tearoff=0)
    aide_menu.add_command(label="À propos")
    menubar.add_cascade(label="Aide", menu=aide_menu)
    gf = GroupeFamilial(root)
    # ------------------------
    # 2. Toolbar (icônes simplifiées)
    # ------------------------
    def ouvrir_recherche():
        print("ouvrir_recherche")
       # FenetreRecherche(root, groupe_familial_instance)
        FenetreRecherche(root, frame_fam)
    

    notebook = ttk.Notebook(root)
    notebook.pack(fill="both", expand=True)
    frame_fam = GroupeFamilial(notebook)
    notebook.add(frame_fam, text="Groupe familial")
    frame_fam.afficher_famille(person_id=1)

    toolbar = tk.Frame(root, bd=1, relief=tk.RAISED)
    boutons = ["Nouveau", "Sauver", "Visualiser", "Recherche", "Arbre", "Adr", "Div", "Sources", "Doc", "Aide"]
    for b in boutons:
        if b == "Recherche":
            print("boucle recherche")
            btn = tk.Button(toolbar, text=b, relief=tk.FLAT, command=ouvrir_recherche)
            btn.pack(side=tk.LEFT, padx=2, pady=2)
        else:
            btn = tk.Button(toolbar, text=b, relief=tk.FLAT)
            btn.pack(side=tk.LEFT, padx=2, pady=2)

    toolbar.pack(side=tk.TOP, fill=tk.X)

    # ------------------------
    # 3. Onglets principaux
    # ------------------------
    # notebook = ttk.Notebook(root)
    # notebook.pack(fill="both", expand=True)

    # Groupe familial
   # frame_fam = GroupeFamilial(notebook)
    # notebook.add(frame_fam, text="Groupe familial")
    # frame_fam.afficher_famille(person_id=1)
    
   # colonnes = ("Nom", "Naissance", "Décès", "Âge")
    
  #  tree = ttk.Treeview(frame_fam, columns=colonnes, show="headings")
    #for col in colonnes:
    #    tree.heading(col, text=col)
   #     tree.column(col, width=150)
   # tree.pack(fill="both", expand=True)

    # Exemple de données
  #  tree.insert("", "end", values=("Nicolas MAJSTRUK", "3 I 1988", "", "37"))
   # tree.insert("", "end", values=("Mbola Ny Aina ANDRIANAVO", "5 X 1991", "", "33"))
   # tree.insert("", "end", values=("Nathan MAJSTRUK", "27 X 2021", "", "3"))

    # Autres onglets
    frame_anc = ttk.Frame(notebook)
    notebook.add(frame_anc, text="Ancêtres")

    frame_desc = ttk.Frame(notebook)
    notebook.add(frame_desc, text="Descendants")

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
    print("on lance main de test_cft")
    main()
