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


     


# ------------------------

class FenetrePrincipale(tk.Toplevel):
    def __init__(self, parent, db: DB):
        super().__init__(parent)
        self.db = db

        self.title("Majstruk Family Tree - CFT Clone")
        self.geometry("900x600")

        # === CONFIGURATION GRID PRINCIPALE ===
        self.grid_rowconfigure(0, weight=0)  # Toolbar fixe
        self.grid_rowconfigure(1, weight=1)  # Notebook extensible
        self.grid_rowconfigure(2, weight=0)  # Status bar fixe
        self.grid_columnconfigure(0, weight=1)

        # ------------------------
        # 1. Menu principal
        # ------------------------
        self.creer_menu(parent)

        # ------------------------
        # 2. Toolbar
        # ------------------------
        self.creer_toolbar()

        # ------------------------
        # 3. Barre de statut (CRÉER AVANT LE NOTEBOOK)
        # ------------------------
        self.status = tk.Label(
            self, 
            text=f"Base : {db.path} | Nombre d'individus : {db.nombre_individus}", 
            bd=1, 
            relief=tk.SUNKEN, 
            anchor=tk.W
        )
        self.status.grid(row=2, column=0, sticky='ew')

        # ------------------------
        # 4. Onglets principaux
        # ------------------------
        self.creer_onglets()

        # ⚠️ ENLEVER self.mainloop() d'ici !
        # Le mainloop doit être dans le code principal, pas dans __init__

    def creer_menu(self, parent):
        """Crée la barre de menu"""
        menubar = tk.Menu(self)
        self.config(menu=menubar)

        # Menu Fichier
        fichier_menu = tk.Menu(menubar, tearoff=0)
        fichier_menu.add_command(label="Nouveau")
        fichier_menu.add_command(label="Ouvrir")
        fichier_menu.add_command(
            label="Import GEDCOM", 
            command=lambda: ouvrir_gedcom(self.db.path)
        )
        fichier_menu.add_separator()
        fichier_menu.add_command(
            label="Quitter", 
            command=lambda: self.quitter_appli(parent)
        )
        menubar.add_cascade(label="Fichier", menu=fichier_menu)

        # Menu Personnes
        personnes_menu = tk.Menu(menubar, tearoff=0)
        personnes_menu.add_command(
            label="Ajouter une personne", 
            command=lambda: FenetreRecherche(self)
        )
        menubar.add_cascade(label="Personnes", menu=personnes_menu)

        # Menu Outils
        outils_menu = tk.Menu(menubar, tearoff=0)
        outils_menu.add_command(label="Options")
        menubar.add_cascade(label="Outils", menu=outils_menu)

        # Menu Éditeurs
        editeurs_menu = tk.Menu(menubar, tearoff=0)
        editeurs_menu.add_command(label="Éditeur texte")
        menubar.add_cascade(label="Éditeurs", menu=editeurs_menu)

        # Menu Options
        options_menu = tk.Menu(menubar, tearoff=0)
        options_menu.add_command(label="Préférences")
        options_menu.add_command(
            label="Choix Langue", 
            command=lambda: changer_langue(self)
        )
        menubar.add_cascade(label="Options", menu=options_menu)

        # Menu Événements
        menu_events = tk.Menu(menubar, tearoff=0)
        menu_events.add_command(
            label="Ajouter un nouvel événement…", 
            command=self.open_add_event_window
        )
        menu_events.add_separator()
        menu_events.add_command(
            label="Importer codes GEDCOM (JSON → Base)",
            command=self.importer_gedcom_depuis_json
        )
        menubar.add_cascade(label="Événements", menu=menu_events)

        # Menu Aide
        aide_menu = tk.Menu(menubar, tearoff=0)
        aide_menu.add_command(label="À propos")
        menubar.add_cascade(label="Aide", menu=aide_menu)

    def creer_toolbar(self):
        """Crée la barre d'outils"""
        toolbar = tk.Frame(self, bd=1, relief=tk.RAISED)
        toolbar.grid(row=0, column=0, sticky='ew')

        # Configuration : tous les boutons alignés à gauche
        boutons = [
            "Nouveau", "Sauver", "Visualiser", "Recherche", 
            "Conjoint", "Père", "Mère", "Enfant", "Doc", "Aide"
        ]

        self.bouton_refs = {}
        for i, nom in enumerate(boutons):
            btn = tk.Button(toolbar, text=nom, relief=tk.FLAT, width=10)
            btn.grid(row=0, column=i, padx=2, pady=2)
            self.bouton_refs[nom] = btn

        # Associer la commande Recherche
        self.bouton_refs["Recherche"].config(
            command=lambda: FenetreRecherche(self, self.frame_fam, self.db)
        )

    def creer_onglets(self):
        """Crée le notebook et tous les onglets"""
        # Style
        s = ttk.Style()
        s.theme_use('default')
        s.configure('TNotebook.Tab', background="green3")
        s.map("TNotebook", background=[("selected", "yellow3")])

        # Notebook
        notebook = ttk.Notebook(self)
        notebook.grid(row=1, column=0, sticky='nsew')

        # Charger le dernier ID
        self.dernier_id = charger_config("last_id")
        person_id = self.dernier_id if self.dernier_id else 55

        # === ONGLET GROUPE FAMILIAL ===
        self.frame_fam = GroupeFamilial(notebook, self.db)
        notebook.add(self.frame_fam, text="Groupe familial")
        self.frame_fam.afficher_famille(person_id)

        # === ONGLET ANCÊTRES (LISTE) ===
        frame_anc = OngletAscendants(notebook, self.db)
        notebook.add(frame_anc, text="Ancêtres")
        frame_anc.afficher_arbre(self.frame_fam.current_person_id)

        # === ONGLET ANCÊTRES (GRAPHIQUE) ===
        fram_ancgraphic = CanvasAscendants(notebook, self.db)
        notebook.add(fram_ancgraphic, text="Ancêtres Graphic")
        fram_ancgraphic.afficher_arbre(self.frame_fam.current_person_id)

        # === ONGLET DESCENDANTS (LISTE) ===
        frame_desc = OngletDescendants(notebook, self.db)
        notebook.add(frame_desc, text="Descendants")

        # === ONGLET DESCENDANTS (GRAPHIQUE) ===
        frame_descgraphic = CanvasDescendants(notebook, self.db)
        notebook.add(frame_descgraphic, text="Descendants Graphic")
        frame_descgraphic.afficher_arbre(self.frame_fam.current_person_id)

        # === ONGLET CHRONIQUE ===
        frame_chron = OngletChronique(notebook, self.db, self.frame_fam.current_person_id)
        notebook.add(frame_chron, text="Chronique")

        # Gestion des changements d'onglet
        def on_tab_change(event):
            nb = event.widget
            tab_id = nb.select()
            tab_text = nb.tab(tab_id, "text")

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
                frame_chron.afficher_chronique(self.frame_fam.current_person_id)

        notebook.bind("<<NotebookTabChanged>>", on_tab_change)

    def quitter_appli(self, parent):
        """Sauvegarde et quitte l'application"""
        largeur = self.winfo_width()
        hauteur = self.winfo_height()

        # Sauvegarder le profil
        base_active = self.db.path
        person_id = self.frame_fam.current_person_id

        sauvegarder_profil(base_active, str(person_id), largeur, hauteur)
        sauvegarder_config("last_id", person_id)
        
        self.destroy()
        parent.destroy()

    def update_status(self, message):
        """Met à jour la barre de statut"""
        self.status.config(text=message)

    def open_add_event_window(self):
        """Ouvre une fenêtre pour ajouter un type d'événement"""
        win = tk.Toplevel(self)
        win.title("Ajouter un nouvel événement")
        win.geometry("400x350")
        win.transient(self)
        win.grab_set()

        # === CONFIGURATION GRID ===
        win.grid_rowconfigure(0, weight=0)
        win.grid_rowconfigure(1, weight=0)
        win.grid_rowconfigure(2, weight=0)
        win.grid_rowconfigure(3, weight=0)
        win.grid_rowconfigure(4, weight=0)
        win.grid_rowconfigure(5, weight=1)
        win.grid_rowconfigure(6, weight=0)
        win.grid_columnconfigure(0, weight=1)

        # Code GEDCOM
        tk.Label(win, text="Code GEDCOM / Personnalisé :").grid(
            row=0, column=0, pady=(10, 5), padx=10, sticky='w'
        )
        entry_code = tk.Entry(win, width=20)
        entry_code.grid(row=1, column=0, pady=5, padx=10, sticky='ew')

        # Nom de l'événement
        tk.Label(win, text="Nom de l'événement (label) :").grid(
            row=2, column=0, pady=(10, 5), padx=10, sticky='w'
        )
        entry_label = tk.Entry(win, width=40)
        entry_label.grid(row=3, column=0, pady=5, padx=10, sticky='ew')

        # Description
        tk.Label(win, text="Description (optionnelle) :").grid(
            row=4, column=0, pady=(10, 5), padx=10, sticky='w'
        )
        txt_desc = tk.Text(win, width=40, height=5)
        txt_desc.grid(row=5, column=0, pady=5, padx=10, sticky='nsew')

        # Boutons
        frame_btn = tk.Frame(win)
        frame_btn.grid(row=6, column=0, pady=10, sticky='ew')
        frame_btn.grid_columnconfigure(0, weight=1)

        def valider():
            code = entry_code.get().strip().upper()
            label = entry_label.get().strip()
            desc = txt_desc.get("1.0", "end").strip()

            if not code or not label:
                messagebox.showwarning(
                    "Champs manquants", 
                    "Veuillez saisir au minimum un code et un nom."
                )
                return

            ok = self.db.import_new_event_type_from_user(code, label, desc)
            if ok:
                messagebox.showinfo("Succès", f"Événement {code} ajouté avec succès.")
                win.destroy()
            else:
                messagebox.showwarning(
                    "Déjà présent", 
                    f"L'événement {code} existe déjà dans la base."
                )

        tk.Button(frame_btn, text="Annuler", command=win.destroy, width=10).grid(
            row=0, column=1, padx=5
        )
        tk.Button(frame_btn, text="Valider", command=valider, width=10).grid(
            row=0, column=2, padx=5
        )

    def importer_gedcom_depuis_json(self):
        """Permet de sélectionner un fichier JSON et d'importer les codes GEDCOM"""
        fichier = filedialog.askopenfilename(
            title="Sélectionner le fichier JSON des événements (français)",
            filetypes=[("Fichier JSON", "*.json")]
        )
        if not fichier:
            return

        try:
            result = self.db.import_gedcom_codes_from_json(fichier)
            messagebox.showinfo(
                "Import terminé",
                f"{result['added']} codes ajoutés\n{result['skipped']} déjà existants."
            )
        except Exception as e:
            messagebox.showerror("Erreur lors de l'import", str(e))


class FenetreAccueil(tk.Tk):
    def __init__(self, parent, on_select_db):
        super().__init__()
        self.title("Sélection de la base")
        self.geometry("500x300")

        self.bases = charger_config("bases")
        self.on_select_db = on_select_db
        
        # === CONFIGURATION GRID PRINCIPALE ===
        self.grid_rowconfigure(0, weight=1)    # Listbox extensible
        self.grid_rowconfigure(1, weight=0)    # Boutons fixes
        self.grid_columnconfigure(0, weight=1)
        
        # === LISTBOX ===
        self.listbox = tk.Listbox(self, selectmode=tk.SINGLE, bg="palegreen")
        self.listbox.grid(row=0, column=0, sticky='nsew', padx=10, pady=10)
        self.remplir_listbox()
        
        # === BARRE DE BOUTONS ===
        frame_btn = tk.Frame(self, bg="gray70")
        frame_btn.grid(row=1, column=0, sticky='ew', pady=5)
        
        # Configuration : espace extensible au milieu
        frame_btn.grid_columnconfigure(1, weight=1)  # Espace entre Sortie et les autres
        
        # Bouton Sortie à gauche
        tk.Button(
            frame_btn, 
            text="Sortie", 
            command=self.quit,
            width=10
        ).grid(row=0, column=0, padx=5)
        
        # Boutons à droite (de droite à gauche)
        tk.Button(
            frame_btn, 
            text="Sélection", 
            command=self.selectionner,
            width=12
        ).grid(row=0, column=5, padx=5)
        
        tk.Button(
            frame_btn, 
            text="Retirer", 
            command=self.retirer,
            width=10
        ).grid(row=0, column=4, padx=5)
        
        tk.Button(
            frame_btn, 
            text="Nouvelle base", 
            command=self.nouvelle_base,
            width=14
        ).grid(row=0, column=3, padx=5)
        
        tk.Button(
            frame_btn, 
            text="Browse", 
            command=self.browse,
            width=10
        ).grid(row=0, column=2, padx=5)

    def remplir_listbox(self):
        """Remplit la listbox avec les bases, dernière utilisée en premier"""
        self.listbox.delete(0, tk.END)

        # Charger la dernière base utilisée
        profil = charger_config("profil")
        last_base = None
        if isinstance(profil, dict):
            last_base = profil.get("base_active")

        # Mettre la dernière base en premier
        if last_base and self.bases:
            if last_base in self.bases:
                self.bases.remove(last_base)
            self.bases.insert(0, last_base)

        # Remplir la listbox
        if self.bases:
            for base in self.bases:
                self.listbox.insert(tk.END, base)
            
            # Sélection automatique de la première
            self.listbox.selection_set(0)
            self.listbox.activate(0)
            self.listbox.see(0)

    def selectionner(self):
        """Sélectionne une base et lance la fenêtre principale"""
        sel = self.listbox.curselection()
        if not sel:
            messagebox.showwarning("Avertissement", "Sélectionnez une base.")
            return
        
        base = self.bases[sel[0]]

        # Sauvegarder dans le profil
        profil = charger_config("profil") or {}
        profil["base_active"] = base
        sauvegarder_config("profil", profil)

        # Créer la connexion DB et lancer
        db = DB(base)
        db.connect()
        self.on_select_db(self, db)

    def retirer(self):
        """Retire une base de la liste"""
        sel = self.listbox.curselection()
        if not sel:
            messagebox.showwarning("Avertissement", "Sélectionnez une base à retirer.")
            return
        
        idx = sel[0]
        base_retiree = self.bases[idx]
        
        # Confirmation
        reponse = messagebox.askyesno(
            "Confirmation",
            f"Retirer cette base de la liste ?\n\n{base_retiree}\n\n(Le fichier ne sera pas supprimé)"
        )
        if not reponse:
            return
        
        del self.bases[idx]
        self.remplir_listbox()
        sauvegarder_config("bases", self.bases)

    def nouvelle_base(self):
        """Crée une nouvelle base de données"""
        fichier = filedialog.asksaveasfilename(
            title="Nouvelle base",
            defaultextension=".db",
            filetypes=[("SQLite Database", "*.db")]
        )
        if not fichier:
            return
        
        # Créer le fichier s'il n'existe pas
        if not os.path.exists(fichier):
            open(fichier, "w").close()
        
        # Ajouter à la liste si pas déjà présent
        if fichier not in self.bases:
            self.bases.append(fichier)
            self.remplir_listbox()
            sauvegarder_config("bases", self.bases)
        
        # Initialiser la structure de la base
        db = DB(fichier)
        db.init_db()
        
        messagebox.showinfo("Succès", f"Base créée :\n{fichier}")

    def browse(self):
        """Ouvre une base existante"""
        fichier = filedialog.askopenfilename(
            title="Ouvrir une base existante",
            filetypes=[("SQLite Database", "*.db"), ("Tous les fichiers", "*.*")]
        )
        if not fichier:
            return
        
        # Vérifier que le fichier existe
        if not os.path.exists(fichier):
            messagebox.showerror("Erreur", "Le fichier sélectionné n'existe pas.")
            return
        
        # Initialiser self.bases si None
        if self.bases is None:
            self.bases = []
        
        # Ajouter à la liste si pas déjà présent
        if fichier not in self.bases:
            self.bases.append(fichier)
            self.remplir_listbox()
            sauvegarder_config("bases", self.bases)
        else:
            messagebox.showinfo("Info", "Cette base est déjà dans la liste.")


# ------------------------
# Fonction de lancement
# ------------------------
def lancer_fenetre_principale(fenetre_accueil, db):
    """Crée la fenêtre principale et ferme l'accueil"""
    fenetre_accueil.withdraw()  # Cacher la fenêtre d'accueil
    FenetrePrincipale(fenetre_accueil, db)


# ------------------------
# Lancement
# ------------------------
if __name__ == "__main__":
    # Charger le profil (si nécessaire)
    profil = charger_profil()
    if profil:
        base_active = profil.get("base_active", "")
        dernier_id = profil.get("dernier_id", 0)
        largeur = profil.get("fenetre_largeur", 900)
        hauteur = profil.get("fenetre_hauteur", 600)

    app = FenetreAccueil(None, lancer_fenetre_principale)
    app.mainloop()