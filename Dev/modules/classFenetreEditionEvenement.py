"""
classFenetreEditionEvenement.py — Fenêtre modale d'édition/ajout détaillé
d'un événement (date, lieu, informations diverses, aperçu de chronique).

Ouverte depuis classGestionEvenements.GestionEvenements (ajouter_evenement /
modifier_evenement). Dans les deux cas, la ligne `events` existe déjà en
base avant l'ouverture de cette fenêtre (GestionEvenements.ajouter_evenement
insère d'abord une ligne minimale event_code/type, puis ouvre cette fenêtre
avec cet event_id) : `self.event_id` est donc quasiment toujours renseigné
en usage réel, même en "mode création" au sens utilisateur.

⚠️ BUG CONFIRMÉ (repéré + reproduit lors de la revue, non corrigé) :
`_charger_donnees_event()` sélectionne `e.is_couple`, colonne qui n'existe
plus dans `events` depuis la refonte event_ref (migration_9 dans
classDBMigrations.py — vérifié par test direct sur un schéma migré :
`sqlite3.OperationalError: no such column: e.is_couple`). Conséquence :
ouvrir "Modifier" sur un événement existant lève une exception SQL,
silencieusement absorbée par le try/except (juste un print en console) —
la fenêtre s'ouvre donc VIDE, sans aucune donnée pré-remplie, sans message
d'erreur visible pour l'utilisateur. `is_couple` n'est de toute façon jamais
relu dans `_prefill()` : la colonne peut simplement être retirée du SELECT.

⚠️ BRANCHE MORTE (repérée lors de la revue, non corrigée) : dans
`_enregistrer()`, la branche "Mode CRÉATION" (`else`, quand `self.event_id`
est absent) ne fait aucune écriture en base — elle stocke un dict dans
`self._result` que personne ne relit ensuite. Sans conséquence dans le flux
réel (voir paragraphe ci-dessus, event_id est toujours fourni), mais le
test standalone en bas de fichier (qui appelle avec `event_id=None`) ne
persiste donc rien malgré `_saved = True`.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from modules.chronique_render import construire_phrase_event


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

        # --- Identité détaillée de la personne (pour le rendu de chronique) ---
        # person_name est une chaîne combinée "Prénom Nom" fournie par l'appelant ;
        # on a besoin des champs séparés + du genre pour les templates.
        self._person_first_name, self._person_last_name, self._person_gender = (
            self._charger_identite_personne(person_id)
        )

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
    def _charger_identite_personne(self, person_id):
        """
        Charge (first_name, last_name, gender) de la personne concernée,
        nécessaires pour le rendu de la phrase de chronique (accords, genre
        des templates). Retourne des valeurs vides/sûres si non trouvé.
        """
        if not person_id:
            return "", "", "U"
        try:
            rows = self.db.execute_query_list(
                "SELECT first_name, last_name, gender FROM persons WHERE id = ?",
                (person_id,))
            if rows:
                fn, ln, gender = rows[0]
                return fn or "", ln or "", gender or "U"
        except Exception as e:
            print(f"[FenetreEditionEvenement] Erreur chargement identité : {e}")
        return "", "", "U"

    def _charger_donnees_event(self, event_id):
        """
        Charge toutes les colonnes de l'événement depuis la base.

        ⚠️ Contient `e.is_couple`, colonne inexistante depuis migration_9
        (voir avertissement en tête de fichier) : cette requête échoue pour
        toute base migrée au schéma actuel, et l'échec est silencieux
        (except -> print + self._event_data = {}). Non corrigé ici.
        """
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
        """Barre d'outils : Sortie (enregistrer+fermer), UCC/Carac/Lieu/Divers (non implémentés)."""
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
        """Construit le notebook à 4 onglets : Général, Notes, Sources, Témoins."""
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
        """
        Onglet principal : Sûr/Sensible, bloc Date (type + date + libre),
        bloc Lieu, bloc Informations diverses, et aperçu Chronique en
        lecture seule rafraîchi en temps réel (traces sur les StringVar).
        """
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
        # Aperçu chronique en temps réel
        self.var_date.trace_add("write", lambda *_: self._rafraichir_chronique())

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
        self.var_lieu.trace_add("write", lambda *_: self._rafraichir_chronique())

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
        self.var_divers.trace_add("write", lambda *_: self._rafraichir_chronique())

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
        """Onglet Notes : zone de texte libre avec scrollbar (contenu non encore relié à la DB)."""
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
        """Onglet Sources — placeholder, pas encore implémenté."""
        tab = ttk.Frame(self.notebook, padding=8)
        ttk.Label(tab, text="Sources – à développer",
                  font=('Arial', 10)).pack(pady=20)
        return tab

    # ------------------------------------------------------------------
    #  ONGLET TÉMOINS
    # ------------------------------------------------------------------
    def _creer_onglet_temoins(self) -> ttk.Frame:
        """Onglet Témoins — placeholder, pas encore implémenté."""
        tab = ttk.Frame(self.notebook, padding=8)
        ttk.Label(tab, text="Témoins – à développer",
                  font=('Arial', 10)).pack(pady=20)
        return tab

    # --- BOUTONS BAS DE FENÊTRE ---
    def _build_buttons(self):
        """Boutons Annuler (destroy sans sauvegarde) / Enregistrer."""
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
        """Remplit les champs à partir de self._event_data (vide en mode création, ou si le chargement a échoué)."""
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
        """
        Construit et affiche la phrase de chronique de l'événement, en
        utilisant le MÊME moteur de rendu (templates + render_cft_chronicle)
        que l'onglet "Chronique" générale (voir modules/chronique_render.py).

        Ainsi l'aperçu vu ici correspond exactement à ce qui apparaîtra
        dans la chronique complète de la personne.
        """
        code      = self._lbl_event_code.cget("text") or self._initial_code
        date_val  = self.var_date.get().strip()
        lieu_val  = self.var_lieu.get().strip()
        divers    = self.var_divers.get().strip()

        ligne = construire_phrase_event(
            event_code=code,
            date=date_val or None,
            place_nom=lieu_val or None,
            divers_texte=divers or None,
            first_name=self._person_first_name,
            last_name=self._person_last_name,
            gender=self._person_gender,
        )

        self._txt_chronique.config(state='normal')
        self._txt_chronique.delete("1.0", tk.END)
        self._txt_chronique.insert("1.0", ligne)
        self._txt_chronique.config(state='disabled')

    # ==========================================================================
    #  ACTIONS TOOLBAR
    # ==========================================================================
    def _action_sortie(self):
        """Bouton "Sortie" de la toolbar : équivaut à Enregistrer."""
        self._enregistrer()

    def _action_ucc(self):
        """Placeholder — non implémenté."""
        messagebox.showinfo("UCC", "Fonction UCC – à implémenter.", parent=self)

    def _action_carac(self):
        """Placeholder — non implémenté."""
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
        """
        Valide et sauvegarde l'événement dans la base de données.

        ⚠️ Voir avertissement en tête de fichier : la branche "else" (mode
        création, event_id absent) ne fait aucune écriture en base — elle
        prépare seulement self._result, jamais relu. Sans impact dans le
        flux réel actuel (GestionEvenements fournit toujours un event_id),
        mais à corriger si cette fenêtre est un jour ouverte directement
        sans passer par GestionEvenements.ajouter_evenement().
        """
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
#  NOTE (revue de code) — sections historiques ci-dessous
# ==============================================================================
# Les deux blocs de commentaires qui suivaient ici dans le fichier original
# ("EXTENSIONS À AJOUTER DANS classDB3.py" et "MODIFICATIONS À FAIRE DANS
# classGestionEvenements.py") décrivaient des changements de schéma et de
# code qui sont déjà appliqués dans les versions actuelles de classDB3.py /
# classDBMigrations.py / classGestionEvenements.py revues précédemment.
# Ils ne documentent plus une action à faire, seulement l'historique de ce
# qui a été fait. Retirés lors de ce nettoyage pour éviter la confusion ;
# disponibles dans la version d'origine si besoin de les relire.


# ==============================================================================
#  TEST STANDALONE
# ==============================================================================
if __name__ == "__main__":

    class FakeDB:
        """DB factice pour tester la fenêtre seule, sans base réelle.
        NOTE : avec event_id=None (cf. appel plus bas), _enregistrer() ne
        fait aucune écriture (voir avertissement en tête de fichier) — ce
        test sert donc à vérifier l'affichage, pas la persistance."""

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
