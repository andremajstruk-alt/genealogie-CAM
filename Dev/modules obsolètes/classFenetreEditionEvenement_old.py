
Généalogie
réecrire une application en python qui soit un clone d'une vielle appli "Cumberlund Familly Tree" qui n'est plus maintenu

Claude Fable 5 est actuellement indisponible.
En savoir plus(opens in new tab)


Comment puis-je vous aider ?


Doublons d'enfants dans groupefamiliale
Dernier message hier
Transmettre les informations de l'événement dans la fonction éditer
Dernier message il y a 5 jours
Implémentation du menu personne dans main.py
Dernier message il y a 6 jours
Amélioration de la fenêtre d'édition d'événement
Dernier message 4 juin
Mémoire
Vous uniquement
Purpose & context André is building a Python desktop application for genealogical data management, written in French, using Tkinter and SQLite. The project is a substantial ongoing development effort with a modular architecture organized under a CAM/Dev/modules/ package structure. Key files include main.py, classDB3.py, classEditionIndividu2.py, classGestionEvenements.py, classFenetreEditionEvenement.py, and classDBMigrations.py. Current state The application is actively under development across multiple subsystems: Database schema: Uses a versioned migration system (classDBMigrations.py) currently at version 10, using SQLite's PRAGMA userversion. classDB3.initdb() only defines the v1 schema; all subsequent schema changes are applied through sequential migrations. This distinction is critical — do not assume the v1 schema reflects the current state. Events architecture: A major refactor moved events from person-owned rows to independent entities. The current schema separates events (autonomous: eventcode, type, date, placeid, description, certitude, sensible) from eventref (linking table: eventid, personid, familyid, role, eventorder). The old fields iscouple, personid, familyid, and eventorder no longer exist on the events table — they are now in eventref, with role replacing iscouple. Edit dialog fix: Recent work focused on fixing chargerdonneesevent in classEditionIndividu2.py, which was querying against the old schema. The corrected query joins events with eventref and left-joins places and miscdata for display fields. Personnes menu: Claude provided implementations for four menu actions in main.py (add, edit, delete, search/navigate) plus a rafraichirstatus() helper and cascade deletion logic across events, eventref, familychildren, and orphaned families records. On the horizon Continued integration and testing of the event editing window (classFenetreEditionEvenement.py) and its toolbar/tab structure Ongoing refinement of GEDCOM import (currently at V5), including correct parsing of generic EVEN tags where the TYPE sub-tag contains the real event code in "CODE: description" format The OngletRelations tab with its demand-based caching system (relationscache table) and manual relations management Key learnings & principles Schema awareness is critical: The current schema diverges significantly from v1. Always treat migration history as authoritative. Do not infer column existence from initdb() alone — eventref and related fields are migration-introduced. self.path vs self.dbpath: These are equivalent in André's codebase via a property — do not flag this as a bug. Complex relations queries: Cousin relationships are computed in Python (two-step calculation) rather than via complex SQL, for clarity and maintainability. GEDCOM EVEN parsing: Generic EVEN tags require parsing the TYPE sub-tag to extract the actual event code, not storing EVEN directly. Approach & patterns Iterative and diagnostic: André works by depositing actual files into the project directory for Claude to read directly, then provides runtime error messages as feedback. Claude should always read actual file contents rather than relying on assumptions or prior context. André will explicitly correct Claude when responses are based on outdated assumptions — corrections should be incorporated immediately and prior assumptions discarded. Preferred pattern: confirm the real error (e.g., via debug output), then fix against the current schema, not a remembered or assumed one. Tools & resources Languages/frameworks: Python, Tkinter, SQLite Key modules: classDB3.py (custom DB class), classDBMigrations.py (migration engine), classGestionEvenements.py, classFenetreEditionEvenement.py, classEditionIndividu2.py Data format: GEDCOM (imported and parsed) DB feature used: PRAGMA userversion for migration versioning; schemamigrations table for migration history logging

Dernière mise à jour il y a 3 jours

Instructions
Ajouter des instructions pour personnaliser les réponses de Claude.

Fichiers

classDBMigrations.py
709 lignes

py



import_gedcomV5.py
906 lignes

py



classGroupeFamilial.py
661 lignes

py



classFenetreEditionEvenement.py
649 lignes

py



classGestionEvenements.py
384 lignes

py



classFenetreEditionIndividu2.py
717 lignes

py



main.py
495 lignes

py



classDB3.py
627 lignes

py


classFenetreEditionEvenement.py
import tkinter as tk
from tkinter import ttk, messagebox
 
 
# ==============================================================================
#  FENÊTRE D'ÉDITION D'UN ÉVÉNEMENT
# ==============================================================================
class FenetreEditionEvenement(tk.Toplevel):
    """
    Fenêtre modale d'édition/ajout d'un événement.
 
    Paramètres
    ----------
    parent      : fenêtre parente (tk.Widget)
    db          : instance DB (doit exposer execute_query_list / execute_update)
    person_id   : int  – ID de la personne concernée
    person_name : str  – nom affiché à côté du nom de l'événement
    event_id    : int|None – None = création, sinon édition de l'événement existant
    event_code  : str|None – code GEDCOM pré-sélectionné (utile en mode création)
    """
 
    # Types de date proposés dans le combo
    DATE_TYPES = ["normal", "about", "about (est)", "before", "after", "from", "between"]
 
    def __init__(self, parent, db, person_id: int, person_name: str = "",
                 event_id=None, event_code: str = None):
        super().__init__(parent)
        self.db          = db
        self.person_id   = person_id
        self.person_name = person_name
        self.event_id    = event_id          # None = mode création
        self._saved      = False             # flag : données sauvegardées
 
        # --- Titre de la fenêtre ---
        self.title("Edition Evenement")
        self.geometry("620x560")
        self.resizable(True, True)
        self.transient(parent)
        self.grab_set()
 
        # --- Données de l'événement en cours (chargées depuis DB si édition) ---
        self._event_data = {}
        if event_id:
            self._charger_donnees_event(event_id)
 
        # Code GEDCOM initial
        self._initial_code = (
            self._event_data.get("event_code") or event_code or ""
        )
 
        # --- Construire l'interface ---
        self._build_toolbar()
        self._build_label_event()
        self._build_notebook()
        self._build_buttons()
 
        # --- Pré-remplir les champs ---
        self._prefill()
 
    # ==========================================================================
    #  CHARGEMENT DONNÉES DEPUIS DB
    # ==========================================================================
    def _charger_donnees_event(self, event_id):
        """Charge toutes les colonnes de l'événement depuis la base."""
        q = """
            SELECT e.event_code, e.is_couple, e.date, e.date_type, e.date_libre,
                   e.place_id, e.misc_id, e.certitude, e.sensible, e.description,
                   p.nom AS place_nom,
                   m.texte AS misc_texte
            FROM events e
            LEFT JOIN places p ON e.place_id = p.id
            LEFT JOIN misc_data m ON e.misc_id = m.id
            WHERE e.id = ?
        """
        try:
            rows = self.db.execute_query_list(q, (event_id,))
            if rows:
                cols = ["event_code", "is_couple", "date", "date_type", "date_libre",
                        "place_id", "misc_id", "certitude", "sensible", "description",
                        "place_nom", "misc_texte"]
                self._event_data = dict(zip(cols, rows[0]))
        except Exception as e:
            print(f"[FenetreEditionEvenement] Erreur chargement : {e}")
            self._event_data = {}
 
    # ==========================================================================
    #  CONSTRUCTION DE L'INTERFACE
    # ==========================================================================
 
    # --- TOOLBAR ---
    def _build_toolbar(self):
        toolbar = tk.Frame(self, bd=1, relief=tk.RAISED, bg='#E3EAE9')
        toolbar.grid(row=0, column=0, sticky='ew')
        self.columnconfigure(0, weight=1)
 
        boutons = ["🔙 Sortie", "UCC", "Carac", "Lieu", "Divers"]
        self._toolbar_refs = {}
        for i, nom in enumerate(boutons):
            btn = tk.Button(toolbar, text=nom, relief=tk.FLAT, width=8, bg='#E3EAE9',
                            command=lambda n=nom: self._toolbar_action(n))
            btn.grid(row=0, column=i, padx=1, pady=1)
            self._toolbar_refs[nom] = btn
 
        # "Sortie" = enregistrer + fermer
        self._toolbar_refs["🔙 Sortie"].config(command=self._action_sortie)
 
    def _toolbar_action(self, nom: str):
        """Dispatch des actions toolbar (à brancher selon besoins futurs)."""
        actions = {
            "UCC":    self._action_ucc,
            "Carac":  self._action_carac,
            "Lieu":   self._action_lieu,
            "Divers": self._action_divers,
        }
        fn = actions.get(nom)
        if fn:
            fn()
 
    # --- LABEL NOM ÉVÉNEMENT + NOM INDIVIDU ---
    def _build_label_event(self):
        """Bande affichant : [code événement]  –  [nom individu]"""
        frm = ttk.Frame(self)
        frm.grid(row=1, column=0, sticky='ew', padx=8, pady=(4, 0))
        frm.columnconfigure(1, weight=1)
 
        self._lbl_event_code = ttk.Label(frm, text=self._initial_code,
                                         font=('Arial', 10, 'bold'))
        self._lbl_event_code.grid(row=0, column=0, sticky='w')
 
        sep = ttk.Label(frm, text="  –  ", font=('Arial', 10))
        sep.grid(row=0, column=1, sticky='w')
 
        self._lbl_person = ttk.Label(frm, text=self.person_name,
                                     font=('Arial', 10, 'italic'))
        self._lbl_person.grid(row=0, column=2, sticky='w')
 
    # --- NOTEBOOK ---
    def _build_notebook(self):
        self.notebook = ttk.Notebook(self)
        self.notebook.grid(row=2, column=0, sticky='nsew', padx=8, pady=4)
        self.rowconfigure(2, weight=1)
 
        self._onglet_general  = self._creer_onglet_general()
        self._onglet_notes    = self._creer_onglet_notes()
        self._onglet_sources  = self._creer_onglet_sources()
        self._onglet_temoins  = self._creer_onglet_temoins()
 
        self.notebook.add(self._onglet_general, text="Général")
        self.notebook.add(self._onglet_notes,   text="Notes")
        self.notebook.add(self._onglet_sources, text="Sources")
        self.notebook.add(self._onglet_temoins, text="Témoins")
 
    # ------------------------------------------------------------------
    #  ONGLET GÉNÉRAL
    # ------------------------------------------------------------------
    def _creer_onglet_general(self) -> ttk.Frame:
        tab = ttk.Frame(self.notebook, padding=8)
        tab.columnconfigure(0, weight=1)
 
        # ── Ligne 1 : Sûr + Sensible ──────────────────────────────────
        frm1 = ttk.Frame(tab)
        frm1.grid(row=0, column=0, sticky='ew', pady=(0, 6))
 
        ttk.Label(frm1, text="Sûr :").grid(row=0, column=0, sticky='w', padx=(0, 4))
        self.var_sur = tk.StringVar(value="1")
        combo_sur = ttk.Combobox(frm1, textvariable=self.var_sur,
                                 values=["1", "2", "3"], state='readonly', width=4)
        combo_sur.grid(row=0, column=1, sticky='w', padx=(0, 20))
 
        self.var_sensible = tk.BooleanVar(value=False)
        chk_sensible = ttk.Checkbutton(frm1, text="Événement sensible",
                                       variable=self.var_sensible)
        chk_sensible.grid(row=0, column=2, sticky='w')
 
        # ── Ligne 2 : LabelFrame DATE (3 lignes internes) ─────────────
        lf_date = ttk.LabelFrame(tab, text="Date")
        lf_date.grid(row=1, column=0, sticky='ew', pady=(0, 6))
        lf_date.columnconfigure(1, weight=1)
 
        # Ligne 1 – combo type de date
        ttk.Label(lf_date, text="Type :").grid(row=0, column=0, sticky='e',
                                               padx=(4, 6), pady=3)
        self.var_date_type = tk.StringVar(value="normal")
        combo_date_type = ttk.Combobox(lf_date, textvariable=self.var_date_type,
                                       values=self.DATE_TYPES, state='readonly', width=14)
        combo_date_type.grid(row=0, column=1, sticky='w', pady=3)
        combo_date_type.bind("<<ComboboxSelected>>", self._on_date_type_change)
 
        # Tooltip / aide rapide
        self._lbl_date_aide = ttk.Label(lf_date, text="", foreground='gray',
                                        font=('Arial', 8, 'italic'), wraplength=360)
        self._lbl_date_aide.grid(row=0, column=2, sticky='w', padx=8)
 
        # Ligne 2 – champ texte date (saisie libre)
        ttk.Label(lf_date, text="Date :").grid(row=1, column=0, sticky='e',
                                               padx=(4, 6), pady=3)
        self.var_date = tk.StringVar()
        self._entry_date = ttk.Entry(lf_date, textvariable=self.var_date, width=30)
        self._entry_date.grid(row=1, column=1, columnspan=2, sticky='ew', pady=3, padx=(0, 4))
 
        # Ligne 3 – champ "libre"
        ttk.Label(lf_date, text="Libre :").grid(row=2, column=0, sticky='e',
                                                padx=(4, 6), pady=3)
        self.var_date_libre = tk.StringVar()
        ttk.Entry(lf_date, textvariable=self.var_date_libre, width=30).grid(
            row=2, column=1, columnspan=2, sticky='ew', pady=3, padx=(0, 4))
 
        # ── Ligne 3 : LabelFrame LIEU (1 ligne) ───────────────────────
        lf_lieu = ttk.LabelFrame(tab, text="Lieu")
        lf_lieu.grid(row=2, column=0, sticky='ew', pady=(0, 6))
        lf_lieu.columnconfigure(1, weight=1)
 
        ttk.Label(lf_lieu, text="Lieu :").grid(row=0, column=0, sticky='e',
                                               padx=(4, 6), pady=4)
        self.var_lieu = tk.StringVar()
        self._entry_lieu = ttk.Entry(lf_lieu, textvariable=self.var_lieu, width=60)
        self._entry_lieu.grid(row=0, column=1, sticky='ew', pady=4, padx=(0, 4))
        # Limite 255 caractères
        self.var_lieu.trace_add("write", lambda *_: self._limiter(self.var_lieu, 255))
 
        # ── Ligne 4 : LabelFrame DIVERS (1 ligne) ─────────────────────
        lf_divers = ttk.LabelFrame(tab, text="Informations diverses")
        lf_divers.grid(row=3, column=0, sticky='ew', pady=(0, 6))
        lf_divers.columnconfigure(1, weight=1)
 
        ttk.Label(lf_divers, text="Divers :").grid(row=0, column=0, sticky='e',
                                                   padx=(4, 6), pady=4)
        self.var_divers = tk.StringVar()
        self._entry_divers = ttk.Entry(lf_divers, textvariable=self.var_divers, width=60)
        self._entry_divers.grid(row=0, column=1, sticky='ew', pady=4, padx=(0, 4))
        self.var_divers.trace_add("write", lambda *_: self._limiter(self.var_divers, 255))
 
        # ── Ligne 5 : LabelFrame CHRONIQUE (3 lignes texte, readonly) ─
        lf_chron = ttk.LabelFrame(tab, text="Chronique")
        lf_chron.grid(row=4, column=0, sticky='ew', pady=(0, 4))
        lf_chron.columnconfigure(1, weight=1)
 
        ttk.Label(lf_chron, text="Chronique :").grid(row=0, column=0, sticky='ne',
                                                     padx=(4, 6), pady=4)
        self._txt_chronique = tk.Text(lf_chron, height=3, width=60,
                                      state='disabled', wrap='word',
                                      font=('Arial', 9), bg='#f5f5f5')
        self._txt_chronique.grid(row=0, column=1, sticky='ew', pady=4, padx=(0, 4))
 
        return tab
 
    # ------------------------------------------------------------------
    #  ONGLET NOTES
    # ------------------------------------------------------------------
    def _creer_onglet_notes(self) -> ttk.Frame:
        tab = ttk.Frame(self.notebook, padding=8)
        tab.rowconfigure(0, weight=1)
        tab.columnconfigure(0, weight=1)
 
        frm = tk.Frame(tab)
        frm.grid(row=0, column=0, sticky='nsew')
        frm.rowconfigure(0, weight=1)
        frm.columnconfigure(0, weight=1)
 
        sb = tk.Scrollbar(frm)
        sb.grid(row=0, column=1, sticky='ns')
 
        self._txt_notes = tk.Text(frm, wrap='word', yscrollcommand=sb.set,
                                  font=('Arial', 10))
        self._txt_notes.grid(row=0, column=0, sticky='nsew')
        sb.config(command=self._txt_notes.yview)
 
        ttk.Label(tab, text="(à développer)", foreground='gray',
                  font=('Arial', 8, 'italic')).grid(row=1, column=0, sticky='w')
        return tab
 
    # ------------------------------------------------------------------
    #  ONGLET SOURCES
    # ------------------------------------------------------------------
    def _creer_onglet_sources(self) -> ttk.Frame:
        tab = ttk.Frame(self.notebook, padding=8)
        ttk.Label(tab, text="Sources – à développer",
                  font=('Arial', 10)).pack(pady=20)
        return tab
 
    # ------------------------------------------------------------------
    #  ONGLET TÉMOINS
    # ------------------------------------------------------------------
    def _creer_onglet_temoins(self) -> ttk.Frame:
        tab = ttk.Frame(self.notebook, padding=8)
        ttk.Label(tab, text="Témoins – à développer",
                  font=('Arial', 10)).pack(pady=20)
        return tab
 
    # --- BOUTONS BAS DE FENÊTRE ---
    def _build_buttons(self):
        frm = tk.Frame(self)
        frm.grid(row=3, column=0, sticky='ew', padx=8, pady=(4, 8))
        frm.columnconfigure(0, weight=1)
 
        ttk.Button(frm, text="❌ Annuler", command=self.destroy).grid(
            row=0, column=1, padx=5)
        ttk.Button(frm, text="✅ Enregistrer", command=self._enregistrer).grid(
            row=0, column=2, padx=5)
 
    # ==========================================================================
    #  PRÉ-REMPLISSAGE
    # ==========================================================================
    def _prefill(self):
        d = self._event_data
        if not d:
            return
 
        self.var_sur.set(str(d.get("certitude") or "1"))
        self.var_sensible.set(bool(d.get("sensible", False)))
        self.var_date_type.set(d.get("date_type") or "normal")
        self.var_date.set(d.get("date") or "")
        self.var_date_libre.set(d.get("date_libre") or "")
        self.var_lieu.set(d.get("place_nom") or "")
        self.var_divers.set(d.get("misc_texte") or "")
 
        # Label code événement (peut avoir changé si chargement DB)
        self._lbl_event_code.config(text=d.get("event_code") or self._initial_code)
 
        # Chronique (lecture seule, calculée)
        self._rafraichir_chronique()
 
    # ==========================================================================
    #  CALLBACKS
    # ==========================================================================
 
    def _on_date_type_change(self, event=None):
        """Affiche une courte aide selon le type de date choisi."""
        aides = {
            "normal":     "Date connue (jour, mois, année – ou partielle).",
            "about":      "Date approximative issue d'une source.",
            "about (est)": "Date approximative estimée par vous.",
            "before":     "Date la plus tardive possible pour cet événement.",
            "after":      "Date la plus ancienne possible pour cet événement.",
            "from":       "Plage : saisir 'date début / date fin'.",
            "between":    "L'événement a eu lieu entre deux dates : 'date1 / date2'.",
        }
        self._lbl_date_aide.config(text=aides.get(self.var_date_type.get(), ""))
 
    def _limiter(self, var: tk.StringVar, max_len: int):
        """Limite la longueur d'une StringVar à max_len caractères."""
        val = var.get()
        if len(val) > max_len:
            var.set(val[:max_len])
 
    def _rafraichir_chronique(self):
        """Construit et affiche la ligne de chronique de l'événement."""
        code      = self._lbl_event_code.cget("text")
        date_val  = self.var_date.get().strip()
        lieu_val  = self.var_lieu.get().strip()
        divers    = self.var_divers.get().strip()
 
        parties = [p for p in [code, date_val, lieu_val, divers] if p]
        ligne   = "  |  ".join(parties) if parties else "(aucune donnée)"
 
        self._txt_chronique.config(state='normal')
        self._txt_chronique.delete("1.0", tk.END)
        self._txt_chronique.insert("1.0", ligne)
        self._txt_chronique.config(state='disabled')
 
    # ==========================================================================
    #  ACTIONS TOOLBAR
    # ==========================================================================
    def _action_sortie(self):
        self._enregistrer()
 
    def _action_ucc(self):
        messagebox.showinfo("UCC", "Fonction UCC – à implémenter.", parent=self)
 
    def _action_carac(self):
        messagebox.showinfo("Carac", "Fonction Carac – à implémenter.", parent=self)
 
    def _action_lieu(self):
        """Ouvre un sélecteur de lieu (à développer)."""
        messagebox.showinfo("Lieu", "Sélecteur de lieu – à implémenter.", parent=self)
 
    def _action_divers(self):
        """Ouvre un sélecteur d'info diverses (à développer)."""
        messagebox.showinfo("Divers", "Sélecteur d'infos diverses – à implémenter.", parent=self)
 
    # ==========================================================================
    #  ENREGISTREMENT
    # ==========================================================================
    def _enregistrer(self):
        """Valide et sauvegarde l'événement dans la base de données."""
        certitude  = self.var_sur.get()
        sensible   = int(self.var_sensible.get())
        date_type  = self.var_date_type.get()
        date_val   = self.var_date.get().strip() or None
        date_libre = self.var_date_libre.get().strip() or None
        lieu_txt   = self.var_lieu.get().strip() or None
        divers_txt = self.var_divers.get().strip() or None
 
        try:
            # ── Gérer le lieu (entité indépendante) ──────────────────
            place_id = self._upsert_place(lieu_txt)
 
            # ── Gérer les infos diverses (entité indépendante) ────────
            misc_id = self._upsert_misc(divers_txt)
 
            if self.event_id:
                # Mode ÉDITION
                q = """
                    UPDATE events
                    SET date = ?, date_type = ?, date_libre = ?,
                        place_id = ?, misc_id = ?,
                        certitude = ?, sensible = ?
                    WHERE id = ?
                """
                self.db.execute_update(
                    q, (date_val, date_type, date_libre,
                        place_id, misc_id, certitude, sensible,
                        self.event_id)
                )
            else:
                # Mode CRÉATION – l'event_code est fourni par l'appelant
                # (GestionEvenements.ajouter_evenement passe event_code)
                # On met à jour seulement les colonnes supplémentaires
                # après que GestionEvenements ait inséré la ligne de base,
                # OU on insère directement ici si event_code est connu.
                # → Ici on sauvegarde dans self pour que l'appelant récupère.
                self._result = {
                    "date": date_val, "date_type": date_type,
                    "date_libre": date_libre, "place_id": place_id,
                    "misc_id": misc_id, "certitude": certitude,
                    "sensible": sensible,
                }
 
            # ── Cas particulier BIRT : propager dans persons ──────────
            event_code = self._event_data.get("event_code") or self._initial_code
            if event_code == "BIRT" and date_val:
                self.db.execute_update(
                    "UPDATE persons SET birth_date = ? WHERE id = ?",
                    (date_val, self.person_id)
                )
 
            self._saved = True
            self._rafraichir_chronique()
            self.destroy()
 
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de l'enregistrement :\n{e}", parent=self)
 
    # ==========================================================================
    #  HELPERS BASE DE DONNÉES
    # ==========================================================================
    def _upsert_place(self, texte: str | None) -> int | None:
        """
        Retourne l'id du lieu (table places).
        Crée la ligne si le texte est nouveau, retourne None si texte vide.
        """
        if not texte:
            return None
        try:
            rows = self.db.execute_query_list(
                "SELECT id FROM places WHERE nom = ?", (texte,))
            if rows:
                return rows[0][0]
            return self.db.execute_update(
                "INSERT INTO places (nom) VALUES (?)", (texte,))
        except Exception as e:
            print(f"[upsert_place] {e}")
            return None
 
    def _upsert_misc(self, texte: str | None) -> int | None:
        """
        Retourne l'id de l'info diverse (table misc_data).
        Crée la ligne si le texte est nouveau, retourne None si texte vide.
        """
        if not texte:
            return None
        try:
            rows = self.db.execute_query_list(
                "SELECT id FROM misc_data WHERE texte = ?", (texte,))
            if rows:
                return rows[0][0]
            return self.db.execute_update(
                "INSERT INTO misc_data (texte) VALUES (?)", (texte,))
        except Exception as e:
            print(f"[upsert_misc] {e}")
            return None
 
 
# ==============================================================================
#  EXTENSIONS À AJOUTER DANS classDB3.py  →  méthode init_db()
# ==============================================================================
"""
Ajouter dans DB.init_db() après la création de la table events :
 
    # Table des lieux (entité indépendante)
    cur.execute(\"\"\"
    CREATE TABLE IF NOT EXISTS places (
        id  INTEGER PRIMARY KEY AUTOINCREMENT,
        nom TEXT NOT NULL UNIQUE
    );
    \"\"\")
 
    # Table des informations diverses (entité indépendante)
    cur.execute(\"\"\"
    CREATE TABLE IF NOT EXISTS misc_data (
        id    INTEGER PRIMARY KEY AUTOINCREMENT,
        texte TEXT NOT NULL UNIQUE
    );
    \"\"\")
 
Ajouter dans la table events (nouvelles colonnes) :
    ALTER TABLE events ADD COLUMN date_type  TEXT DEFAULT 'normal';
    ALTER TABLE events ADD COLUMN date_libre TEXT;
    ALTER TABLE events ADD COLUMN place_id   INTEGER REFERENCES places(id);
    ALTER TABLE events ADD COLUMN misc_id    INTEGER REFERENCES misc_data(id);
    ALTER TABLE events ADD COLUMN certitude  TEXT DEFAULT '1';
    ALTER TABLE events ADD COLUMN sensible   INTEGER DEFAULT 0;
"""
 
 
# ==============================================================================
#  MODIFICATIONS À FAIRE DANS classGestionEvenements.py
# ==============================================================================
"""
Remplacer les méthodes ajouter_evenement() et modifier_evenement() par :
 
    def ajouter_evenement(self):
        # 1. Choisir le code GEDCOM (dialog simplifié ou combo)
        query = "SELECT code, description FROM gedcom_events ORDER BY code"
        available_events = self.db.execute_query_list(query)
        if not available_events:
            messagebox.showwarning("Attention", "Aucun événement disponible.", parent=self)
            return
 
        # Mini-dialog de sélection du code
        code = self._choisir_code_event(available_events)
        if not code:
            return
 
        # 2. Calculer le prochain ordre
        res = self.db.execute_query_list(
            "SELECT COALESCE(MAX(event_order),0) FROM events WHERE person_id=?",
            (self.person_id,))
        new_order = (res[0][0] if res else 0) + 1
 
        # 3. Insérer la ligne de base
        insert_q = \"\"\"
            INSERT INTO events (person_id, event_code, is_couple, event_order, type)
            VALUES (?, ?, 0, ?, 'gedcom')
        \"\"\"
        new_event_id = self.db.execute_update(insert_q, (self.person_id, code, new_order))
        if not new_event_id:
            messagebox.showerror("Erreur", "Impossible de créer l'événement.", parent=self)
            return
 
        # 4. Ouvrir la fenêtre d'édition complète
        person_name = self._get_person_name()
        dlg = FenetreEditionEvenement(
            self, self.db, self.person_id,
            person_name=person_name,
            event_id=new_event_id,
            event_code=code
        )
        self.wait_window(dlg)
        self.charger_evenements()
 
    def modifier_evenement(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Attention", "Sélectionnez un événement.", parent=self)
            return
        event_id = self.tree.item(selection[0])['tags'][0]
        person_name = self._get_person_name()
        dlg = FenetreEditionEvenement(
            self, self.db, self.person_id,
            person_name=person_name,
            event_id=int(event_id)
        )
        self.wait_window(dlg)
        self.charger_evenements()
 
    def _get_person_name(self) -> str:
        try:
            rows = self.db.execute_query_list(
                "SELECT first_name, last_name FROM persons WHERE id=?", (self.person_id,))
            if rows:
                return f"{rows[0][0]} {rows[0][1]}"
        except Exception:
            pass
        return ""
 
    def _choisir_code_event(self, available_events) -> str | None:
        # Mini-dialog modal pour choisir le code GEDCOM
        dlg = tk.Toplevel(self)
        dlg.title("Choisir un événement")
        dlg.geometry("400x150")
        dlg.transient(self)
        dlg.grab_set()
        result = [None]
 
        ttk.Label(dlg, text="Type d'événement :").pack(pady=(20, 5))
        opts = [f"{code} - {desc}" for code, desc in available_events]
        var = tk.StringVar()
        combo = ttk.Combobox(dlg, textvariable=var, values=opts, state='readonly', width=40)
        combo.pack(padx=20)
        if opts:
            combo.current(0)
 
        def ok():
            sel = var.get()
            if sel:
                result[0] = sel.split(" - ")[0]
            dlg.destroy()
 
        ttk.Button(dlg, text="OK", command=ok).pack(pady=10)
        dlg.wait_window()
        return result[0]
"""
 
 
# ==============================================================================
#  TEST STANDALONE
# ==============================================================================
if __name__ == "__main__":
 
    class FakeDB:
        def execute_query_list(self, q, params=()):
            print(f"  SELECT {params}")
            if "events" in q and "place" in q.lower():
                return []          # pas de données existantes
            if "places" in q:
                return []
            if "misc_data" in q:
                return []
            return []
 
        def execute_update(self, q, params=()):
            print(f"  UPDATE/INSERT {params}")
            return 1              # fake lastrowid
 
    root = tk.Tk()
    root.withdraw()
 
    dlg = FenetreEditionEvenement(
        root, FakeDB(),
        person_id=1,
        person_name="Dupont Jean",
        event_id=None,
        event_code="BIRT"
    )
    root.wait_window(dlg)
    print("Fenêtre fermée. _saved =", dlg._saved)
    root.destroy()
 
