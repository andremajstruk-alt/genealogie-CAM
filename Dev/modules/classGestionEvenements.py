"""
classGestionEvenements.py — Widget de gestion des événements d'une personne.

GestionEvenements est un ttk.Frame inséré dans l'onglet "Général" de
FenetreEditionIndividu (voir classFenetreEditionIndividu2.py) : un Treeview
listant les événements de la personne, plus les actions ajouter/modifier/
supprimer/monter/descendre pilotées depuis la toolbar de la fenêtre parente.

Architecture (v2) : un événement est une entité autonome dans `events`,
reliée à une ou plusieurs personnes/familles via la table `event_ref`
(colonne `role` : Principal, Epoux, Temoin, Parrain, Marraine, Officiant,
Medecin, Informateur, Autre). Voir classDBMigrations.migration_9 pour le
détail de cette refonte de schéma.

⚠️ DÉPENDANCE MANQUANTE (repérée lors de la revue) : ajouter_evenement() et
modifier_evenement() importent `.classFenetreEditionEvenement.
FenetreEditionEvenement`, un module qui n'apparaît pas dans les fichiers du
projet fournis pour cette revue. Le code le gère avec grâce (ImportError
capturée : ajout silencieusement dégradé, modification affichant un message
d'erreur) mais tant que ce fichier n'existe pas réellement sur disque, ces
deux actions ne pourront jamais ouvrir la fenêtre d'édition détaillée d'un
événement. Ajoute-le aux fichiers du projet si tu veux que je le revoie aussi.
"""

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
        """
        parent    : conteneur Tk (typiquement le LabelFrame "Evenements" de
                    l'onglet Général — voir creer_onglet_general() dans
                    classFenetreEditionIndividu2.py).
        db        : instance DB (classDB3.DB).
        person_id : id de la personne dont on affiche les événements.
        """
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

        # Aide visuelle. NOTE : row=15 est volontairement un grand numéro de
        # ligne arbitraire pour être sûr de s'afficher sous le Treeview
        # (qui occupe row=2) sans avoir à connaître son nombre exact de
        # lignes internes ; ça fonctionne mais peut surprendre à la lecture.
        tk.Label(parent, text="Role : Principal=individu  Epoux=couple",
                 font=("Arial", 9), fg="gray").grid(row=15, column=0, sticky="w")

        self._build_treeview(parent)
        self.charger_evenements()

    # ==========================================================================
    #  TREEVIEW
    # ==========================================================================

    def _build_treeview(self, parent):
        """Construit le Treeview (colonnes Event/Role/Prive/Sur/Date/Lieu/Info) et ses scrollbars."""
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
        """
        Charge les evenements de la personne via event_ref.
        Jointure : event_ref -> events -> places / misc_data (optionnels).
        Chaque ligne du Treeview porte en tags (ref_id, event_id) pour que
        les actions modifier/supprimer/déplacer puissent identifier la ligne
        sélectionnée sans requête supplémentaire.
        """
        try:
            self.tree.delete(*self.tree.get_children())
        except Exception:
            pass

        query = """
            SELECT er.id,
                   e.id        AS event_id,
                   e.event_code,
                   er.role,
                   e.sensible,
                   e.certitude,
                   e.date,
                   p.nom       AS lieu,
                   e.description,
                   m.texte     AS divers
            FROM event_ref er
            JOIN events e ON e.id = er.event_id
            LEFT JOIN places p ON p.id = e.place_id
            LEFT JOIN misc_data m ON m.id = e.misc_id
            WHERE er.person_id = ?
            ORDER BY er.event_order ASC
        """
        try:
            rows = self.db.execute_query_list(query, (self.person_id,))
            for row in rows:
                ref_id, event_id, code, role, sensible, certitude, date, lieu, desc, divers = row
                # Colonne "Info" : priorite au texte "divers" (misc_data) s'il existe,
                # sinon repli sur la description structurelle de l'evenement.
                info = divers or desc or ""
                self.tree.insert("", "end",
                    values=(code, role or "", "S" if sensible else "",
                            certitude or "", date or "", lieu or "", info),
                    tags=(str(ref_id), str(event_id)))
        except Exception as e:
            messagebox.showerror("Erreur",
                f"Erreur chargement evenements : {e}", parent=self)

    # ==========================================================================
    #  AJOUTER
    # ==========================================================================

    def ajouter_evenement(self):
        """
        1. Mini-dialog : choisir le code GEDCOM + le role
        2. Inserer dans events (entite)
        3. Inserer dans event_ref (lien personne)
        4. Ouvrir FenetreEditionEvenement pour completer

        Voir AVERTISSEMENT en tête de fichier : si classFenetreEditionEvenement
        n'existe pas sur disque, l'étape 4 est silencieusement sautée (l'événement
        est bien créé en base avec role=Principal, mais reste incomplet — pas de
        date/lieu/description saisis via cette action).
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

    def modifier_evenement(self):
        """Ouvre FenetreEditionEvenement sur l'événement sélectionné dans le Treeview."""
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

    # ==========================================================================
    #  SUPPRIMER
    # ==========================================================================

    def supprimer_evenement(self):
        """
        Supprime la référence (event_ref) de l'événement sélectionné après
        confirmation. Si c'était la dernière référence, supprime aussi
        l'événement lui-même (pas d'orphelin dans `events`).
        """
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
        """Déplace la ligne sélectionnée d'un cran vers le haut dans le Treeview, puis persiste l'ordre."""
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
        """Déplace la ligne sélectionnée d'un cran vers le bas dans le Treeview, puis persiste l'ordre."""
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
        """Nom complet de self.person_id, ou chaîne vide en cas d'erreur/introuvable."""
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
        """Mini-dialog modal de selection du code GEDCOM. Retourne le code choisi, ou None si annulé."""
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
        """DB factice pour tester le widget seul, sans base réelle."""

        def execute_query_list(self, q, params=()):
            if "event_ref" in q and "JOIN events" in q:
                # NOTE (corrigé lors du nettoyage) : la requête réelle
                # renvoie 10 colonnes depuis l'ajout du LEFT JOIN misc_data
                # (colonne "divers") ; ces lignes factices avaient été
                # laissées à 9 colonnes, ce qui levait une ValueError
                # ("not enough values to unpack") capturée silencieusement
                # par le try/except de charger_evenements().
                return [
                    (1, 10, "BIRT", "Principal", 0, "1", "01 JAN 1850", "Paris", "Naissance", ""),
                    (2, 11, "MARR", "Epoux",     0, "2", "15 JUN 1875", "Lyon",  "Mariage",   ""),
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
