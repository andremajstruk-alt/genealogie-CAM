"""
main.py — Point d'entrée de l'application CAM (Custom Family Tree).

Rôle de ce fichier :
  - Prépare l'environnement (répertoire de travail, sys.path, chemin de la base).
  - Définit FenetrePrincipale, la fenêtre applicative principale (menu, toolbar,
    notebook avec les onglets Groupe familial / Ancêtres / Descendants / Chronique).
  - Définit FenetreAccueil, l'écran de sélection/création de base au lancement.
  - Lance l'application (bloc __main__).

Convention du projet : UI entièrement en français, architecture modulaire sous
CAM/Dev/modules/ (imports relatifs).
"""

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

# === 5. DIAGNOSTIC (désactivé par défaut) ===
# Mettre DEBUG = True ponctuellement pour retrouver les affichages de mise au
# point (répertoires, chemin de base). Laisser à False en usage normal.
DEBUG = False
if DEBUG:
    print(f"📁 Script directory: {SCRIPT_DIR}")
    print(f"📁 Working directory: {os.getcwd()}")
    print(f"📚 sys.path[0]: {sys.path[0]}")
    print(f"💾 DB Path: {DB_PATH}")

# === 6. IMPORTS APPLICATIFS ===
# NOTE : `from modules import *` est un import global hérité du début du projet.
# Il fonctionne (modules/__init__.py réexporte probablement GroupeFamilial,
# OngletAscendants, CanvasAscendants, OngletDescendants, CanvasDescendants,
# OngletChronique, FenetreRecherche, DB, charger_config/sauvegarder_config,
# charger_profil/sauvegarder_profil) mais rend difficile de savoir d'un coup
# d'œil ce que main.py utilise réellement. À remplacer un jour par des imports
# explicites, une fois le contenu de modules/__init__.py stabilisé.
from modules import *
from typing import TYPE_CHECKING

# import explicite de la boîte de dialogue de choix de langue
from Dev.modules.choixlangue import changer_langue
from Dev.modules.classFenetreEditionTemplateEvent import FenetreEditionTemplateEvent
if TYPE_CHECKING:
    from Dev.modules.classDB3 import DB


CONFIG_FILE = "config.json"


class FenetrePrincipale(tk.Toplevel):
    """
    Fenêtre applicative principale.

    Structure : menu + toolbar (row 0), notebook multi-onglets (row 1),
    barre de statut (row 2). Le notebook regroupe les vues Groupe familial,
    Ancêtres (liste + graphique), Descendants (liste + graphique) et Chronique,
    toutes synchronisées sur `self.frame_fam.current_person_id`.
    """

    def __init__(self, parent, db: "DB"):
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

        # Le mainloop() n'est volontairement pas appelé ici : il est lancé
        # une seule fois, sur l'instance racine, dans le bloc __main__.

    # ─────────────────────────────────────────────
    #  MENU / TOOLBAR / ONGLETS
    # ─────────────────────────────────────────────

    def creer_menu(self, parent):
        """Construit la barre de menu (Fichier, Personnes, Outils, Éditeurs, Options, Événements, Aide)."""
        menubar = tk.Menu(self)
        self.config(menu=menubar, bg='#E3EAE9')

        # Menu Fichier
        fichier_menu = tk.Menu(menubar, tearoff=0)
        fichier_menu.add_command(label="Nouveau")
        fichier_menu.add_command(label="Ouvrir")
        fichier_menu.add_command(
            label="Import GEDCOM",
            command=lambda: ouvrir_gedcom(self.db.path, tk_parent=self)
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
            label="Ajouter une personne (sans liens)…",
            command=self.ajouter_personne
        )
        personnes_menu.add_command(
            label="Modifier la personne affichée…",
            command=self.modifier_personne_courante
        )
        personnes_menu.add_separator()
        personnes_menu.add_command(
            label="Supprimer la personne affichée…",
            command=self.supprimer_personne_courante
        )
        personnes_menu.add_separator()
        personnes_menu.add_command(
            label="Rechercher…",
            command=lambda: FenetreRecherche(self, self.frame_fam, self.db)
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
        menu_events.add_command(
            label="Éditer les phrases d'un événement…",
            command=self.editer_phrases_evenement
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
        """Crée la barre d'outils horizontale (row 0)."""
        toolbar = tk.Frame(self, bd=1, relief=tk.RAISED)
        toolbar.grid(row=0, column=0, sticky='ew')

        # Configuration : tous les boutons alignés à gauche
        boutons = [
            "Nouveau", "Sauver", "Visualiser", "Recherche", "Conjoint", "Père", "Mère", "Enfant", "Doc", "Aide"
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
        """
        Crée le notebook principal et ses onglets (Groupe familial, Ancêtres,
        Ancêtres Graphic, Descendants, Descendants Graphic, Chronique), et
        branche le rafraîchissement des vues sur le changement d'onglet.
        """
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

        # Gestion des changements d'onglet : chaque vue n'est rafraîchie que
        # lorsqu'elle devient visible (évite de recalculer les onglets inactifs).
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
                frame_chron.afficher_chronique(self.frame_fam.current_person_id)

        notebook.bind("<<NotebookTabChanged>>", on_tab_change)

    # ─────────────────────────────────────────────
    #  MENU PERSONNES
    # ─────────────────────────────────────────────

    def ajouter_personne(self):
        """Ouvre FenetreEditionIndividu en mode création (aucun lien familial)."""
        from Dev.modules.classFenetreEditionIndividu2 import FenetreEditionIndividu
        dlg = FenetreEditionIndividu(self, self.db, person_id=None)
        self.wait_window(dlg)
        new_id = getattr(dlg, 'person_id', None)
        if new_id:
            # Naviguer vers la nouvelle personne et rafraîchir la status bar
            self.frame_fam.afficher_famille(new_id)
            self._rafraichir_status()

    def modifier_personne_courante(self):
        """Ouvre FenetreEditionIndividu pour la personne actuellement affichée."""
        from Dev.modules.classFenetreEditionIndividu2 import FenetreEditionIndividu
        pid = self.frame_fam.current_person_id
        if not pid:
            messagebox.showwarning("Aucune personne", "Aucune personne n'est actuellement affichée.", parent=self)
            return
        dlg = FenetreEditionIndividu(self, self.db, person_id=pid)
        self.wait_window(dlg)
        # Rafraîchir l'affichage après édition
        self.frame_fam.afficher_famille(pid)
        self._rafraichir_status()

    def supprimer_personne_courante(self):
        """
        Supprime la personne affichée après confirmation.
        Nettoie : events, event_ref, family_children,
        et les familles devenues orphelines (sans père ni mère ni enfant).
        """
        pid = self.frame_fam.current_person_id
        if not pid:
            messagebox.showwarning("Aucune personne", "Aucune personne n'est actuellement affichée.", parent=self)
            return

        # Récupérer le nom pour le message de confirmation
        person = self.db.get_person(pid)
        nom = person.full_name if person else f"#{pid}"

        if not messagebox.askyesno(
            "Confirmer la suppression",
            f"Supprimer définitivement « {nom} » (ID #{pid}) ?\n\n"
            "Ses événements et ses liens familiaux seront également supprimés.\n"
            "Cette action est irréversible.",
            icon="warning",
            parent=self
        ):
            return

        try:
            db = self.db
            # 1. Événements liés (table event_ref si elle existe, puis events)
            db.execute_update("DELETE FROM event_ref  WHERE person_id = ?", (pid,))
            db.execute_update("DELETE FROM events     WHERE person_id = ?", (pid,))

            # 2. Retirer des family_children
            db.execute_update("DELETE FROM family_children WHERE child_id = ?", (pid,))

            # 3. Mettre à NULL dans families (père/mère)
            db.execute_update("UPDATE families SET father_id = NULL WHERE father_id = ?", (pid,))
            db.execute_update("UPDATE families SET mother_id = NULL WHERE mother_id = ?", (pid,))

            # 4. Supprimer les familles devenues totalement vides
            #    (ni père, ni mère, et aucun enfant)
            rows = db.execute_query_list(
                "SELECT id FROM families WHERE father_id IS NULL AND mother_id IS NULL"
            )
            for (fam_id,) in (rows or []):
                nb = db.execute_query_list(
                    "SELECT COUNT(*) FROM family_children WHERE family_id = ?", (fam_id,)
                )
                if nb and nb[0][0] == 0:
                    db.execute_update("DELETE FROM families WHERE id = ?", (fam_id,))

            # 5. Supprimer la personne elle-même
            db.execute_update("DELETE FROM persons WHERE id = ?", (pid,))

            messagebox.showinfo("Suppression effectuée", f"« {nom} » a été supprimé(e).", parent=self)

            # Naviguer vers la personne 1 (ou la première disponible)
            fallback = db.execute_query_list("SELECT id FROM persons ORDER BY id LIMIT 1")
            next_id = fallback[0][0] if fallback else None
            if next_id:
                self.frame_fam.afficher_famille(next_id)
            else:
                self.frame_fam.tree.delete(*self.frame_fam.tree.get_children())

            self._rafraichir_status()

        except Exception as e:
            messagebox.showerror("Erreur lors de la suppression", str(e), parent=self)

    def _rafraichir_status(self):
        """Met à jour la barre de statut (compteur d'individus)."""
        try:
            self.status.config(
                text=f"Base : {self.db.path} | Nombre d'individus : {self.db.nombre_individus}"
            )
        except Exception:
            pass

    def quitter_appli(self, parent):
        """Sauvegarde le profil courant (base active, personne, taille fenêtre) puis quitte."""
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
        """Met à jour la barre de statut avec un message libre."""
        self.status.config(text=message)

    # ─────────────────────────────────────────────
    #  MENU ÉVÉNEMENTS
    # ─────────────────────────────────────────────
    def editer_phrases_evenement(self):
        """Ouvre la fenêtre d'édition des templates de phrases (langue courante)."""
        try:
            lang = langue_courante() or "fr"
        except Exception:
            lang = "fr"
        FenetreEditionTemplateEvent(self, db=self.db, lang_defaut=lang)

    def open_add_event_window(self):
        """Ouvre une fenêtre modale pour créer un nouveau type d'événement (code + label + description)."""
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
        """Sélectionne un fichier JSON de codes GEDCOM (français) et l'importe dans la table gedcom_events."""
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
    """
    Écran d'accueil : sélection d'une base existante, création d'une nouvelle
    base, ou ajout d'une base déjà présente sur disque (browse).

    `on_select_db` est appelé avec (self, db) une fois la base choisie et
    initialisée ; c'est lui qui enchaîne sur l'ouverture de FenetrePrincipale.
    """

    def __init__(self, parent, on_select_db):
        super().__init__()
        self.title("Sélection de la base")
        self.geometry("500x300")

        self.bases = charger_config("bases")

        frame_btn = tk.Frame(self)
        frame_btn.config(bg="gray70")
        frame_btn.pack(fill=tk.X, pady=5)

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
        """Recharge la liste des bases connues, en plaçant la dernière base utilisée en tête."""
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
        """Ouvre la base choisie dans la liste, l'initialise (migrations) et déclenche on_select_db."""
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
        db.init_db()
        self.on_select_db(self, db)

    def retirer(self):
        """Retire la base sélectionnée de la liste des bases connues (ne supprime pas le fichier)."""
        sel = self.listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        del self.bases[idx]
        self.remplir_listbox()
        sauvegarder_config("bases", self.bases)

    def nouvelle_base(self):
        """Crée un nouveau fichier .db vide, l'ajoute à la liste et initialise son schéma."""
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
            sauvegarder_config("bases", self.bases)
        db = DB(fichier)
        db.init_db()

    def browse(self):
        """Ajoute une base .db existante (sélectionnée via un dialogue fichier) à la liste."""
        fichier = filedialog.askopenfilename(
            title="Ouvrir une base existante",
            filetypes=[("SQLite Database", "*.db"), ("Tous les fichiers", "*.*")]
        )
        if fichier:
            if self.bases is None:
                self.bases = [fichier]
                self.remplir_listbox()
            else:
                if fichier not in self.bases:
                    self.bases.append(fichier)
                    self.remplir_listbox()
            sauvegarder_config("bases", self.bases)


# ------------------------
# Lancement
# ------------------------
def lancer_fenetre_principale(self, db_path):
    """Callback passée à FenetreAccueil : masque l'accueil et ouvre la fenêtre principale."""
    self.withdraw()
    FenetrePrincipale(self, db_path)


if __name__ == "__main__":
    profil = charger_profil()
    if profil:
        base_active = profil.get("base_active", "")
        dernier_id = profil.get("dernier_id", 0)
        largeur = profil.get("fenetre_largeur", 900)
        hauteur = profil.get("fenetre_hauteur", 600)
        # NOTE : base_active / dernier_id / largeur / hauteur sont lus ici mais
        # ne sont actuellement pas transmis à FenetreAccueil ni utilisés pour
        # présélectionner une base ou restaurer la taille de fenêtre. Anomalie
        # préexistante, signalée mais non corrigée dans cette passe de nettoyage.

    # `root` n'a pas besoin d'être un widget Tk réel : FenetreAccueil hérite de
    # tk.Tk() et ignore le paramètre `parent` reçu (elle crée sa propre racine
    # via super().__init__()). On passe donc None explicitement.
    root = None
    app = FenetreAccueil(root, lancer_fenetre_principale)
    app.mainloop()
