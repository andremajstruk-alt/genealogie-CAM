from ast import Lambda
from logging import root
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import json
import os
from Dev.modules.classeDB import DB
from Dev.modules.module4newGFAfficherages import GroupeFamilial # ton module
from Dev.modules.module12recherche import FenetreRecherche  # ton module
from Dev.modules.import_gedcomV2 import import_gedcom, ouvrir_gedcom
from Dev.modules.moduleongletascendant import OngletAscendants
from Dev.modules.module2arbredecendant import OngletDescendants


CONFIG_FILE = "config.json"


     

# ------------------------
# Gestion du fichier JSON
# ------------------------
def charger_config(clef):
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f).get(clef, [])
    return []

def sauvegarder_config(clef,bases):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump({clef: bases}, f, indent=2)

# ------------------------
class FenetrePrincipale(tk.Toplevel):
     def __init__(self, parent, db: DB):
        super().__init__(parent)  # initialise le Toplevel
        self.db = db

        self.title("Cumberland Family Tree - Clone")
        self.geometry("900x600")

        # ------------------------
        # 1. Menu principal
        # ------------------------
        menubar = tk.Menu(self)
        self.config(menu=menubar)

        fichier_menu = tk.Menu(menubar, tearoff=0)
        fichier_menu.add_command(label="Nouveau")
        fichier_menu.add_command(label="Ouvrir")
        fichier_menu.add_command(label="import GEDCOM", command=lambda: ouvrir_gedcom(db.path))
        fichier_menu.add_separator()
        def quitter_appli(self, parent):
            print("fct quitter_appli")
            sauvegarder_config("last_id",frame_fam.get_current_person_id())
            self.destroy()
            parent.destroy()
        fichier_menu.add_command(label="Quitter", command=lambda: quitter_appli(self,parent))
        menubar.add_cascade(label="Fichier", menu=fichier_menu)

        personnes_menu = tk.Menu(menubar, tearoff=0)
        personnes_menu.add_command(label="Ajouter une personne", command=lambda: FenetreRecherche(root))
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

    # ------------------------
    # 3. Toolbar deplacé
    # ------------------------
        def ouvrir_recherche():
            print("ouvrir_recherche")
            FenetreRecherche(self, frame_fam, db)

        toolbar = tk.Frame(self, bd=1, relief=tk.RAISED)
        boutons = ["Nouveau", "Sauver", "Visualiser", "Recherche", "Conjoint", "Père", "Mère", "Enfant", "Doc", "Aide"]

        bouton_refs = {}
        for nom in boutons:
            btn = tk.Button(toolbar, text=nom, relief=tk.FLAT)
            btn.pack(side=tk.LEFT, padx=2, pady=2)
            bouton_refs[nom] = btn

        # ➜ Associer la commande après coup
        bouton_refs["Recherche"].config(command=ouvrir_recherche)

        toolbar.pack(side=tk.TOP, fill=tk.X)


        # ------------------------
        # 2. Onglets principaux
        # ------------------------

        s = ttk.Style()
        s.theme_use('default')
        s.configure('TNotebook.Tab', background="green3")
        s.map("TNotebook", background= [("selected", "green3")])

        notebook = ttk.Notebook(self)
        s.configure('notebook', background='yellow3')
        # notebook.style(background="yellow3")
        notebook.pack(fill="both", expand=True)

        self.dernier_id = charger_config("last_id")
        if self.dernier_id == None:
            person_id = 55
        else:
            person_id = self.dernier_id

        frame_fam = GroupeFamilial(notebook,db)
        notebook.add(frame_fam, text="Groupe familial")
        frame_fam.afficher_famille(person_id=55)

        ## frame_anc = ttk.Frame(notebook)
        ind_current = frame_fam.current_person_id 
        print(ind_current)
        frame_anc = OngletAscendants(notebook, db)
        notebook.add(frame_anc, text="Ancêtres")
        frame_anc.afficher_arbre(frame_fam.current_person_id)
        # frame_asc = OngletAscendants(notebook, db)
        # notebook.add(frame_asc, text="Ascendants")

        ####frame_desc = ttk.Frame(notebook)
        frame_desc = OngletDescendants(notebook,db)
        notebook.add(frame_desc, text="Descendants")
        ## frame_enf = OngletDescendants(notebook,db)

        frame_chron = ttk.Frame(notebook)
        notebook.add(frame_chron, text="Chronique")

        tk.Text(frame_chron, height=10).pack(fill="both", expand=True)
# ------------------------
# 4. Barre de statut
# ------------------------
        status = tk.Label(self, text=f"Base : {db.path} | Nombre d'individu : {db.nombre_individus}", bd=1, relief=tk.SUNKEN, anchor=tk.W)
        status.pack(side=tk.BOTTOM, fill=tk.X)
            # status = tk.Label(root, text="Base de données : demo | Nb personnes : 3",
            #                  bd=1, relief=tk.SUNKEN, anchor=tk.W)
            # status.pack(side=tk.BOTTOM, fill=tk.X)
        # -------------------------
        # Gestion automatique des affichages selon l'onglet
        # -------------------------
        def on_tab_change(event):
            notebook = event.widget
            tab_id = notebook.select()
            tab_text = notebook.tab(tab_id, "text")

            if tab_text == "Descendants":
                frame_desc.afficher_arbre(frame_fam.current_person_id)
            elif tab_text == "Ascendants":
                frame_anc.afficher_arbre(frame_fam.current_person_id)
            elif tab_text == "Chronique":
                frame_chron.afficher_chronique(frame_fam.current_person_id)

        notebook.bind("<<NotebookTabChanged>>", on_tab_change)
        self.mainloop()
# ------------------------
# Fenêtre d'accueil
# ------------------------
class FenetreAccueil(tk.Tk):
    def __init__(self, parent, on_select_db):
        super().__init__()
        self.title("Sélection de la base")
        self.geometry("500x300")

        self.bases = charger_config("bases")

       # self.listbox = tk.Listbox(self, selectmode=tk.SINGLE)
       # self.listbox.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
       # self.remplir_listbox()

        frame_btn = tk.Frame(self)
        frame_btn.config(bg="gray70")
        frame_btn.pack(fill=tk.X,  pady=5)


        tk.Button(frame_btn, text="Sortie", command=self.quit).pack(side=tk.LEFT, padx=5)
        tk.Button(frame_btn, text="Sélection", command=self.selectionner).pack(side=tk.RIGHT, padx=5)
        tk.Button(frame_btn, text="Retirer", command=self.retirer).pack(side=tk.RIGHT, padx=5)
        tk.Button(frame_btn, text="Nouvelle base", command=self.nouvelle_base).pack(side=tk.RIGHT, padx=5)
        tk.Button(frame_btn, text="Browse", command=self.browse).pack(side=tk.RIGHT, padx=5)
        
        self.on_select_db = on_select_db
        self.listbox = tk.Listbox(self, selectmode=tk.SINGLE)
        self.listbox.config(bg="palegreen")
        self.listbox.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.remplir_listbox()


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

        db = DB(base)
        db.connect()
        self.on_select_db(self, db) 

       #  FenetrePrincipale(self,db)

    def retirer(self):
        sel = self.listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        del self.bases[idx]
        self.remplir_listbox()
        sauvegarder_config("bases",self.bases)

    def nouvelle_base(self):
        fichier = filedialog.asksaveasfilename(
            title="Nouvelle base",
            defaultextension=".db",
            filetypes=[("SQLite Database", "*.db")]
        )
        if fichier:
            if not os.path.exists(fichier):
                open(fichier, "w").close()
            self.bases.append(fichier)
            self.remplir_listbox()
            sauvegarder_config("bases",self.bases)
        db=DB()
        db.init_db(fichier)

    def browse(self):
        fichier = filedialog.askopenfilename(
            title="Ouvrir une base existante",
            filetypes=[("SQLite Database", "*.db"), ("Tous les fichiers", "*.*")]
        )
        if fichier:
            if fichier not in self.bases:
                self.bases.append(fichier)
                self.remplir_listbox()
                sauvegarder_config("bases",self.bases)

# ------------------------
# Lancement
# ------------------------
def lancer_fenetre_principale(self, db_path):
    """crée la fenetre principale et ferme l'accueil"""
    self.withdraw()
    FenetrePrincipale(self, db_path)
    




if __name__ == "__main__":
   ## root = tk.Tk()
    ## root.title("Fenêtre d'accueil")
    app = FenetreAccueil(root,lancer_fenetre_principale)
    app.mainloop()