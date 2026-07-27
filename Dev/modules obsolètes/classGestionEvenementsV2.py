import tkinter as tk
from tkinter import ttk, messagebox


class GestionEvenements(ttk.Frame):
    """
    Widget Frame pour gerer les evenements d une personne.
    Architecture v2 : events = entite independante, liee via event_ref.

    Requete de base pour la chronique d un individu :
        SELECT e.event_code, e.date, e.description, er.role
        FROM event_ref er
        JOIN events e ON e.id = er.event_id
        WHERE er.person_id = ?
        ORDER BY er.event_order
    """

    # Roles disponibles (doit correspondre a la table event_roles)
    ROLES = ["Principal", "Epoux", "Temoin", "Parrain", "Marraine",
             "Officiant", "Medecin", "Informateur", "Autre"]

    def __init__(self, parent, db, person_id):
        super().__init__(parent)
        self.db        = db
        self.person_id = person_id
        self.parent    = parent

        # Configuration grid
        try:
            parent.grid_rowconfigure(0, weight=1)
            parent.grid_columnconfigure(0, weight=1)
        except Exception:
            pass

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # Aide visuelle
        tk.Label(parent, text="Role : Principal=individu  Epoux=couple",
                 font=("Arial", 9), fg="gray").grid(row=15, column=0, sticky="w")

        self._build_treeview(parent)
        self.charger_evenements()

    # ==========================================================================
    #  TREEVIEW
    # ==========================================================================

    def _build_treeview(self, parent):
        tree_frame = ttk.Frame(parent)
        tree_frame.grid(row=2, column=0, sticky="nsew", padx=5, pady=5)
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)

        colonnes = ("Event", "Role", "Prive", "Sur", "Date", "Lieu", "Info")
        self.tree = ttk.Treeview(tree_frame, columns=colonnes, show="headings")
        self.tree.grid(row=0, column=0, sticky="nsew")

        self.tree.heading("Event", text="Event")
        self.tree.heading("Role",  text="Role")
        self.tree.heading("Prive", text="")
        self.tree.heading("Sur",   text="Sur")
        self.tree.heading("Date",  text="Date")
        self.tree.heading("Lieu",  text="Lieu")
        self.tree.heading("Info",  text="Informations")

        self.tree.column("Event", width=60,  anchor="w", stretch=False)
        self.tree.column("Role",  width=80,  anchor="w", stretch=False)
        self.tree.column("Prive", width=30,  anchor="w", stretch=False)
        self.tree.column("Sur",   width=30,  anchor="w", stretch=False)
        self.tree.column("Date",  width=100, anchor="w", stretch=False)
        self.tree.column("Lieu",  width=120, anchor="w", stretch=False)
        self.tree.column("Info",  width=200, anchor="w", stretch=True)

        vsb = ttk.Scrollbar(tree_frame, orient="vertical",   command=self.tree.yview)
        hsb = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.tree.xview)
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

    # ==========================================================================
    #  CHARGEMENT
    # ==========================================================================

    def charger_evenements(self):
        """Charge les événements de la personne depuis la base de données"""
        try:
            self.tree.delete(*self.tree.get_children())
        except Exception:
            pass

        # Requête adaptée au schéma avec event_ref comme table de liaison
        query = """
            SELECT e.id, e.is_couple, e.event_code, e.description,
                   e.date, e.event_order
            FROM events e
            JOIN event_ref er ON er.event_id = e.id
            WHERE er.person_id = ?
            ORDER BY e.event_order ASC
        """

        # Fallback si event_ref n'existe pas encore (schéma ancien)
        query_fallback = """
            SELECT e.id, e.is_couple, e.event_code, e.description,
                   e.date, e.event_order
            FROM events e
            WHERE e.person_id = ?
            ORDER BY e.event_order ASC
        """

        try:
            events = self.db.execute_query_list(query, (self.person_id,))
            print(f"[DEBUG charger_evenements] person_id={self.person_id}, nb_rows={len(events)}, rows={events[:2]}")
            if not events:  # tenter fallback si vide ou table absente
                events = self.db.execute_query_list(query_fallback, (self.person_id,))
        except Exception:
            try:
                events = self.db.execute_query_list(query_fallback, (self.person_id,))
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur lors du chargement des événements : {e}", parent=self)
                return

        for event in (events or []):
            event_id, is_couple, code, description, date, order = event
            type_emoji = "👫" if is_couple else "👤"
            self.tree.insert("", "end",
                             values=(code, type_emoji, " ", " ", " ", " ", date or "", description or ""),
                             tags=(str(event_id),))


    def modifier_evenement(self):
        """Modifie l'événement sélectionné"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Attention", "Veuillez sélectionner un événement à modifier", parent=self)
            return

        # Récupérer l'ID de l'événement (stocké comme string dans les tags)
        event_id = self.tree.item(selection[0])['tags'][0]

        # Récupérer les données actuelles — cast en int pour SQLite
        query = """
            SELECT event_code, is_couple, date, description
            FROM events
            WHERE id = ?
        """
        result = self.db.execute_query_list(query, (int(event_id),))

        if not result:
            messagebox.showerror("Erreur", f"Événement introuvable (id={event_id})", parent=self)
            return

        current_code, current_is_couple, current_date, current_description = result[0]

        # Fenêtre de dialogue
        dialog = tk.Toplevel(self)
        dialog.title("Modifier un événement")
        dialog.geometry("500x400")
        dialog.transient(self)
        dialog.grab_set()

        # Charger les événements disponibles depuis gedcom_events
        available_events = self.db.execute_query_list(
            "SELECT code, description FROM gedcom_events ORDER BY code"
        )

        main_frame = tk.Frame(dialog, padx=20, pady=20)
        main_frame.pack(fill='both', expand=True)

        # --- Sélection du type d'événement ---
        tk.Label(main_frame, text="Type d'événement :", font=('Arial', 10, 'bold')).pack(anchor='w')

        event_frame = tk.Frame(main_frame)
        event_frame.pack(fill='x', pady=(5, 15))

        event_var = tk.StringVar()
        event_combo = ttk.Combobox(event_frame, textvariable=event_var,
                                   state='readonly', width=40)
        event_options = [f"{code} - {desc}" for code, desc in available_events]
        event_combo['values'] = event_options
        event_combo.pack(fill='x')

        # Présélectionner l'événement actuel
        current_index = next(
            (i for i, (code, _) in enumerate(available_events) if code == current_code),
            0
        )
        if event_options:
            event_combo.current(current_index)

        # --- Type individuel / couple ---
        tk.Label(main_frame, text="Type :", font=('Arial', 10, 'bold')).pack(anchor='w', pady=(10, 5))
        type_var = tk.BooleanVar(value=bool(current_is_couple))
        type_frame = tk.Frame(main_frame)
        type_frame.pack(fill='x', pady=(0, 15))
        tk.Radiobutton(type_frame, text="👤 Événement individuel",
                       variable=type_var, value=False, font=('Arial', 10)).pack(anchor='w')
        tk.Radiobutton(type_frame, text="👫 Événement de couple",
                       variable=type_var, value=True, font=('Arial', 10)).pack(anchor='w')

        # --- Date ---
        tk.Label(main_frame, text="Date (optionnel) :", font=('Arial', 10, 'bold')).pack(anchor='w', pady=(10, 5))
        date_entry = tk.Entry(main_frame, font=('Arial', 10))
        date_entry.pack(fill='x', pady=(0, 5))
        if current_date:
            date_entry.insert(0, current_date)   # ← pré-remplissage corrigé
        tk.Label(main_frame, text="Format : JJ/MM/AAAA",
                 font=('Arial', 8), fg='gray').pack(anchor='w')

        # --- Description ---
        tk.Label(main_frame, text="Description (optionnel) :", font=('Arial', 10, 'bold')).pack(anchor='w', pady=(10, 5))
        desc_entry = tk.Entry(main_frame, font=('Arial', 10))
        desc_entry.pack(fill='x', pady=(0, 15))
        if current_description:
            desc_entry.insert(0, current_description)   # ← pré-remplissage description

        # --- Boutons ---
        btn_frame = tk.Frame(main_frame)
        btn_frame.pack(fill='x', pady=(10, 0))

        def valider():
            selected = event_var.get()
            if not selected:
                messagebox.showwarning("Attention", "Veuillez sélectionner un événement", parent=dialog)
                return

            new_code = selected.split(" - ")[0]
            is_couple = type_var.get()
            date = date_entry.get().strip() or None
            description = desc_entry.get().strip() or None

            update_query = """
                UPDATE events
                SET event_code = ?, is_couple = ?, date = ?, description = ?
                WHERE id = ?
            """
            try:
                self.db.execute_update(update_query,
                                       (new_code, is_couple, date, description, int(event_id)))
                self.charger_evenements()
                dialog.destroy()
                messagebox.showinfo("Succès", "Événement modifié avec succès", parent=self)
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur lors de la modification : {e}", parent=dialog)

        ttk.Button(btn_frame, text="✅ Valider", command=valider).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="❌ Annuler", command=dialog.destroy).pack(side='left', padx=5)

    # ==========================================================================
    #  AJOUTER
    # ==========================================================================

    def ajouter_evenement(self):
        """
        1. Mini-dialog : choisir le code GEDCOM + le role
        2. Inserer dans events (entite)
        3. Inserer dans event_ref (lien personne)
        4. Ouvrir FenetreEditionEvenement pour completer
        """
        # Charger les codes disponibles
        query = "SELECT code, description FROM gedcom_events ORDER BY code"
        available = self.db.execute_query_list(query)
        if not available:
            messagebox.showwarning("Attention",
                "Aucun evenement disponible.", parent=self)
            return

        code = self._choisir_code_event(available)
        if not code:
            return

        # Calculer le prochain event_order
        res = self.db.execute_query_list(
            "SELECT COALESCE(MAX(event_order), 0) FROM event_ref WHERE person_id = ?",
            (self.person_id,))
        new_order = (res[0][0] if res else 0) + 1

        try:
            # 1. Creer l'evenement autonome
            event_id = self.db.execute_update(
                "INSERT INTO events (event_code, type) VALUES (?, ?)",
                (code, "gedcom"))

            if not event_id:
                messagebox.showerror("Erreur",
                    "Impossible de creer l evenement.", parent=self)
                return

            # 2. Creer la reference personne
            self.db.execute_update(
                "INSERT INTO event_ref (event_id, person_id, role, event_order) VALUES (?, ?, ?, ?)",
                (event_id, self.person_id, "Principal", new_order))

            # 3. Ouvrir la fenetre d edition complete
            try:
                from .classFenetreEditionEvenement import FenetreEditionEvenement
                person_name = self._get_person_name()
                dlg = FenetreEditionEvenement(
                    self, self.db, self.person_id,
                    person_name=person_name,
                    event_id=event_id,
                    event_code=code)
                self.wait_window(dlg)
            except ImportError:
                pass   # Edition basique sans la fenetre avancee

            self.charger_evenements()

        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur ajout : {e}", parent=self)

    # ==========================================================================
    #  MODIFIER
    # ==========================================================================
    """
    def modifier_evenement(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Attention",
                "Selectionnez un evenement.", parent=self)
            return

        tags     = self.tree.item(selection[0])["tags"]
        event_id = int(tags[1])

        try:
            from .classFenetreEditionEvenement import FenetreEditionEvenement
            person_name = self._get_person_name()
            dlg = FenetreEditionEvenement(
                self, self.db, self.person_id,
                person_name=person_name,
                event_id=event_id)
            self.wait_window(dlg)
            self.charger_evenements()
        except ImportError as e:
            messagebox.showerror("Erreur", str(e), parent=self)
        """
    # ==========================================================================
    #  SUPPRIMER
    # ==========================================================================

    def supprimer_evenement(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Attention",
                "Selectionnez un evenement.", parent=self)
            return

        if not messagebox.askyesno("Confirmation",
                "Supprimer cet evenement ?", parent=self):
            return

        tags     = self.tree.item(selection[0])["tags"]
        ref_id   = int(tags[0])
        event_id = int(tags[1])

        try:
            # Verifier si d autres personnes referencent cet evenement
            rows = self.db.execute_query_list(
                "SELECT COUNT(*) FROM event_ref WHERE event_id = ?", (event_id,))
            nb_refs = rows[0][0] if rows else 0

            # Supprimer la reference
            self.db.execute_update(
                "DELETE FROM event_ref WHERE id = ?", (ref_id,))

            # Si plus aucune reference -> supprimer l evenement lui-meme
            if nb_refs <= 1:
                self.db.execute_update(
                    "DELETE FROM events WHERE id = ?", (event_id,))

            self._reorganiser_ordres()
            self.charger_evenements()
            messagebox.showinfo("Succes", "Evenement supprime.", parent=self)

        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur suppression : {e}", parent=self)

    # ==========================================================================
    #  DEPLACEMENT (haut / bas)
    # ==========================================================================

    def monter_evenement(self):
        selection = self.tree.selection()
        if not selection:
            return
        item  = selection[0]
        index = self.tree.index(item)
        if index == 0:
            return
        self.tree.move(item, self.tree.parent(item), index - 1)
        self._sauvegarder_ordre()

    def descendre_evenement(self):
        selection = self.tree.selection()
        if not selection:
            return
        item  = selection[0]
        index = self.tree.index(item)
        if index >= len(self.tree.get_children()) - 1:
            return
        self.tree.move(item, self.tree.parent(item), index + 1)
        self._sauvegarder_ordre()

    def _sauvegarder_ordre(self):
        """Sauvegarde l ordre visuel du treeview dans event_ref.event_order."""
        try:
            for order, item in enumerate(self.tree.get_children(), start=1):
                ref_id = int(self.tree.item(item)["tags"][0])
                self.db.execute_update(
                    "UPDATE event_ref SET event_order = ? WHERE id = ?",
                    (order, ref_id))
        except Exception as e:
            messagebox.showerror("Erreur",
                f"Erreur sauvegarde ordre : {e}", parent=self)

    def _reorganiser_ordres(self):
        """Remet les event_order en sequence continue apres une suppression."""
        try:
            rows = self.db.execute_query_list(
                "SELECT id FROM event_ref WHERE person_id = ? ORDER BY event_order",
                (self.person_id,))
            for order, (ref_id,) in enumerate(rows, start=1):
                self.db.execute_update(
                    "UPDATE event_ref SET event_order = ? WHERE id = ?",
                    (order, ref_id))
        except Exception as e:
            print(f"[GestionEvenements] _reorganiser_ordres : {e}")

    # ==========================================================================
    #  HELPERS
    # ==========================================================================

    def _get_person_name(self) -> str:
        try:
            rows = self.db.execute_query_list(
                "SELECT first_name, last_name FROM persons WHERE id = ?",
                (self.person_id,))
            if rows:
                return f"{rows[0][0]} {rows[0][1]}"
        except Exception:
            pass
        return ""

    def _choisir_code_event(self, available_events) -> str | None:
        """Mini-dialog modal de selection du code GEDCOM."""
        dlg    = tk.Toplevel(self)
        dlg.title("Choisir un evenement")
        dlg.geometry("400x150")
        dlg.transient(self)
        dlg.grab_set()
        result = [None]

        ttk.Label(dlg, text="Type d evenement :").pack(pady=(20, 5))
        opts  = [f"{code} - {desc}" for code, desc in available_events]
        var   = tk.StringVar()
        combo = ttk.Combobox(dlg, textvariable=var, values=opts,
                             state="readonly", width=40)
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


# ==============================================================================
#  TEST STANDALONE
# ==============================================================================
if __name__ == "__main__":

    class FakeDB:
        def execute_query_list(self, q, params=()):
            if "event_ref" in q and "JOIN events" in q:
                return [
                    (1, 10, "BIRT", "Principal", 0, "1", "01 JAN 1850", "Paris", "Naissance"),
                    (2, 11, "MARR", "Epoux",     0, "2", "15 JUN 1875", "Lyon",  "Mariage"),
                ]
            if "gedcom_events" in q:
                return [("BIRT","Naissance"),("DEAT","Deces"),("MARR","Mariage")]
            if "MAX(event_order)" in q:
                return [(2,)]
            if "COUNT(*)" in q:
                return [(1,)]
            if "person_id" in q and "ORDER BY event_order" in q:
                return [(1,),(2,)]
            return []

        def execute_update(self, q, params=()):
            print(f"  DB WRITE {str(params)[:60]}")
            return 99

    root = tk.Tk()
    root.title("Test GestionEvenements v2")
    root.geometry("800x400")
    root.grid_rowconfigure(0, weight=1)
    root.grid_columnconfigure(0, weight=1)

    w = GestionEvenements(root, FakeDB(), person_id=1)
    w.grid(row=0, column=0, sticky="nsew")

    root.mainloop()
