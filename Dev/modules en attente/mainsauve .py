from ast import Lambda
from logging import root
from pickle import NONE
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import json
import os
import sys
# === 1. DÉFINIR LE RÉPERTOIRE DU SCRIPT ===
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

# === 2. AJOUTER AU sys.path ===
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

# === 3. CHANGER LE WORKING DIRECTORY ===
os.chdir(SCRIPT_DIR)

# === 4. DÉFINIR LE CHEMIN DB ===
DB_PATH = os.path.join(SCRIPT_DIR, "..", "bases", "dev", "genealogie.db")
DB_PATH = os.path.abspath(DB_PATH)

# === 5. DIAGNOSTIC (optionnel, pour vérifier) ===
print(f"📁 Script directory: {SCRIPT_DIR}")
print(f"📁 Working directory: {os.getcwd()}")
print(f"📚 sys.path[0]: {sys.path[0]}")
print(f"💾 DB Path: {DB_PATH}")

# === 6. MAINTENANT TES IMPORTS ===
from modules import *
from typing import TYPE_CHECKING

# import explicite de la boîte de dialogue de choix de langue
from Dev.modules.choixlangue import changer_langue

if TYPE_CHECKING:
    from Dev.modules.classDB3 import DB


CONFIG_FILE = "config.json"
print("Ce qui est disponible :")
print(dir())  # Liste tout ce qui est importé

     


# ------------------------
class FenetrePrincipale(tk.Toplevel):
     def __init__(self, parent, db: DB):
        super().__init__(parent)  # initialise le Toplevel
        self.db = db

        self.title("Majstruk Family Tree - CFT Clone")
        self.geometry("900x600")

        # ------------------------
        # 1. Menu principal
        # ------------------------
        notebook = ttk.Notebook(self)
        self.frame_fam = GroupeFamilial(notebook, self.db)
        notebook.add(self.frame_fam, text="Groupe familial")


        menubar = tk.Menu(self)
        self.config(menu=menubar)

        fichier_menu = tk.Menu(menubar, tearoff=0)
        fichier_menu.add_command(label="Nouveau")
        fichier_menu.add_command(label="Ouvrir")
        fichier_menu.add_command(label="import GEDCOM", command=lambda: ouvrir_gedcom(db.path))
        fichier_menu.add_separator()
        def quitter_appli(self, parent):
            # print("fct quitter_appli")
            largeur = self.winfo_width()
            hauteur = self.winfo_height()

            # récupérer base active et id courant (par ex. via ton objet DB et frame_fam)
            base_active = self.db.path
            person_id = self.frame_fam.current_person_id

            sauvegarder_profil(base_active, str(person_id), largeur, hauteur)
            sauvegarder_config("last_id",person_id)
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
        # passer self en parent pour la boîte de dialogue — ne pas appeler la fonction ici
        options_menu.add_command(label="Choix Langue", command=changer_langue(self))

        aide_menu = tk.Menu(menubar, tearoff=0)
        aide_menu.add_command(label="À propos")
        menubar.add_cascade(label="Aide", menu=aide_menu)
        # --- Menu Événements ---
        menu_events = tk.Menu(menubar, tearoff=0)
        menu_events.add_command(label="Ajouter un nouvel événement…", command=self.open_add_event_window)
        menu_events.add_separator()
        menu_events.add_command(label="Importer codes GEDCOM (JSON → Base)",command=self.importer_gedcom_depuis_json)
        menubar.add_cascade(label="Événements", menu=menu_events)


    # ------------------------
    # 3. Toolbar deplacé
    # ------------------------
        def ouvrir_recherche():
            print("ouvrir_recherche")
            FenetreRecherche(self, self.frame_fam, db)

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
        s.map("TNotebook", background= [("selected", "yellow3")])

        # notebook = ttk.Notebook(self)
        s.configure('notebook', background='yellow3')
        # notebook.style(background="yellow3")
        notebook.pack(fill="both", expand=True)

        self.dernier_id = charger_config("last_id")
        if self.dernier_id == None:
            person_id = 55
        else:
            person_id = self.dernier_id

       #  frame_fam = GroupeFamilial(notebook,db)
        # notebook.add(frame_fam, text="Groupe familial")
        self.frame_fam.afficher_famille(person_id)

        ## frame_anc = ttk.Frame(notebook)
        ind_current = self.frame_fam.current_person_id 
        print(ind_current)
        frame_anc = OngletAscendants(notebook, db)
        notebook.add(frame_anc, text="Ancêtres")
        frame_anc.afficher_arbre(self.frame_fam.current_person_id)

        fram_ancgraphic = CanvasAscendants(notebook,db)
        notebook.add(fram_ancgraphic, text="Ancêtres Graphic")
        fram_ancgraphic.afficher_arbre(self.frame_fam.current_person_id)
        # frame_asc = OngletAscendants(notebook, db)
        # notebook.add(frame_asc, text="Ascendants")

        ####frame_desc = ttk.Frame(notebook)
        frame_desc = OngletDescendants(notebook,db)
        notebook.add(frame_desc, text="Descendants")

        frame_descgraphic = CanvasDescendants(notebook, db)
        notebook.add(frame_descgraphic, text="Descendant Graphic")

        frame_descgraphic.afficher_arbre(self.frame_fam.current_person_id)

        ## frame_enf = OngletDescendants(notebook,db)
        indiv = db.get_person(self.frame_fam.current_person_id)
        print(f"dans f. principale je vais chercher get_person et = {indiv} + {indiv.first_name} + {indiv.last_name} + {indiv.gender}")
        frame_chron = OngletChronique(notebook, db , self.frame_fam.current_person_id)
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
                frame_desc.afficher_arbre(self.frame_fam.current_person_id)
            elif tab_text == "Descendants Graphic":
                frame_descgraphic.afficher_arbre(self.frame_fam.current_person_id)
            elif tab_text == "Ancêtres":
                frame_anc.afficher_arbre(self.frame_fam.current_person_id)
            elif tab_text == "Ancêtres Graphic":
                fram_ancgraphic.afficher_arbre(self.frame_fam.current_person_id)
            elif tab_text == "Chronique":
                print(f"onglet chronique : {self.frame_fam.current_person_id}")
                frame_chron.afficher_chronique(self.frame_fam.current_person_id)       #   )
           # elif tab_text == "Groupe familial":
            #     self.frame_fam.afficher_famille(frame_fam.current_person_id)

        notebook.bind("<<NotebookTabChanged>>", on_tab_change)
        self.mainloop()
     def open_add_event_window(self):
        """Ouvre une petite fenêtre pour ajouter un type d'événement."""
        win = tk.Toplevel(self)
        win.title("Ajouter un nouvel événement")
        win.geometry("400x300")
        win.transient(self)
        win.grab_set()

        tk.Label(win, text="Code GEDCOM / Personnalisé :").pack(pady=5)
        entry_code = tk.Entry(win, width=20)
        entry_code.pack()

        tk.Label(win, text="Nom de l'événement (label) :").pack(pady=5)
        entry_label = tk.Entry(win, width=40)
        entry_label.pack()

        tk.Label(win, text="Description (optionnelle) :").pack(pady=5)
        txt_desc = tk.Text(win, width=40, height=5)
        txt_desc.pack(pady=5)

        def valider():
            code = entry_code.get().strip().upper()
            label = entry_label.get().strip()
            desc = txt_desc.get("1.0", "end").strip()

            if not code or not label:
                messagebox.showwarning("Champs manquants", "Veuillez saisir au minimum un code et un nom.")
                return

            ok = self.db.import_new_event_type_from_user(code, label, desc)
            if ok:
                messagebox.showinfo("Succès", f"Événement {code} ajouté avec succès.")
                win.destroy()
            else:
                messagebox.showwarning("Déjà présent", f"L'événement {code} existe déjà dans la base.")

        tk.Button(win, text="Valider", command=valider).pack(pady=10)
        tk.Button(win, text="Annuler", command=win.destroy).pack()

     def importer_gedcom_depuis_json(self):
        """Permet de sélectionner un fichier JSON et d'importer les codes GEDCOM dans la base."""
        from tkinter import filedialog, messagebox

        fichier = filedialog.askopenfilename(
            title="Sélectionner le fichier JSON des événements (français)",
            filetypes=[("Fichier JSON", "*.json")]
        )
        if not fichier:
            return

        try:
            # utilise ton instance DB existante
            result = self.db.import_gedcom_codes_from_json(fichier)
            messagebox.showinfo(
                "Import terminé",
                f"{result['added']} codes ajoutés\n{result['skipped']} déjà existants."
            )
        except Exception as e:
            messagebox.showerror("Erreur lors de l'import", str(e))

# ------------------------
# Fenêtre d'accueil
# ------------------------
class FenetreAccueil(tk.Tk):
    def __init__(self, parent, on_select_db):
        super().__init__()
        self.title("Sélection de la base")
        self.geometry("500x300")

        self.bases = charger_config("bases")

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
        """self.listbox.delete(0, tk.END)
        if self.bases:
            for base in self.bases:
                self.listbox.insert(tk.END, base)"""
        self.listbox.delete(0, tk.END)

        # Charger la dernière base utilisée depuis config["profil"]["base_active"]
        profil = charger_config("profil")
        last_base = None
        if isinstance(profil, dict):
            last_base = profil.get("base_active")

        # Si elle existe et figure dans la liste, la mettre en premier
        if last_base and self.bases:
            if last_base in self.bases:
                self.bases.remove(last_base)
            self.bases.insert(0, last_base)

        # Remplir la listebox
        for base in self.bases:
            self.listbox.insert(tk.END, base)

        # Sélection automatique de la première (la dernière base utilisée)
        if self.bases:
            self.listbox.selection_set(0)
            self.listbox.activate(0)
            self.listbox.see(0)


    def selectionner(self):
             
        sel = self.listbox.curselection()
        if not sel:
            messagebox.showwarning("Avertissement", "Sélectionnez une base.")
            return
        base = self.bases[sel[0]]

        # Charger le profil existant
        profil = charger_config("profil") or {}
        profil["base_active"] = base
        sauvegarder_config("profil", profil)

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
        db=DB(fichier)
        db.init_db(fichier)

    def browse(self):
        fichier = filedialog.askopenfilename(
            title="Ouvrir une base existante",
            filetypes=[("SQLite Database", "*.db"), ("Tous les fichiers", "*.*")]
        )
        if fichier:
            if self.bases == None:         #and fichier not in self.bases:
                self.bases = [fichier]
                self.remplir_listbox()
            else:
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
    profil = charger_profil()
    if profil:
        base_active = profil.get("base_active", "")
        dernier_id = profil.get("dernier_id", 0)
        largeur = profil.get("fenetre_largeur", 900)
        hauteur = profil.get("fenetre_hauteur", 600)

    app = FenetreAccueil(root,lancer_fenetre_principale)
    app.mainloop()