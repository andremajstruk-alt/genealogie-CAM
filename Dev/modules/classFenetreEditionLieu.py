import tkinter as tk
from tkinter import ttk, messagebox


# ==============================================================================
#  FENÊTRE DE DÉTAIL / ÉDITION D'UN LIEU
# ==============================================================================
class FenetreEditionLieu(tk.Toplevel):
    """
    Fenêtre modale d'édition du détail structuré d'un lieu.

    Le champ "nom" reste l'affichage principal du lieu partout dans
    l'application (treeview événements, champ "Lieu" de l'édition
    d'événement). Cette fenêtre permet de consulter/compléter les
    informations structurées complémentaires : rue, code postal,
    ville, pays.

    Conçue pour être réutilisable depuis le futur menu de gestion des
    lieux (CRUD + rapports), pas seulement depuis l'édition d'événement.

    Paramètres
    ----------
    parent    : fenêtre parente (tk.Widget)
    db        : instance DB (doit exposer execute_query_list / execute_update)
    place_id  : int|None – None = création d'un nouveau lieu, sinon édition
    nom_initial : str – pré-remplit le champ "nom" en mode création
                         (utile quand on arrive depuis le champ "Lieu" de
                         l'édition d'événement, qui contient déjà du texte)

    Après fermeture, l'appelant peut lire :
        dlg.place_id  -> id du lieu créé/édité (None si annulé sans création)
        dlg._saved    -> True si l'utilisateur a validé
    """

    def __init__(self, parent, db, place_id=None, nom_initial: str = ""):
        super().__init__(parent)
        self.db = db
        self.place_id = place_id          # None = mode création
        self._saved = False

        self.title("Détail du lieu" if place_id else "Nouveau lieu")
        self.geometry("420x320")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self._place_data = {}
        if place_id:
            self._charger_donnees_place(place_id)

        self._build_form(nom_initial)
        self._build_buttons()
        self._prefill()

    # ==========================================================================
    #  CHARGEMENT
    # ==========================================================================
    def _charger_donnees_place(self, place_id):
        """Charge les colonnes du lieu depuis la base."""
        q = """
            SELECT nom, rue, code_postal, ville, pays
            FROM places
            WHERE id = ?
        """
        try:
            rows = self.db.execute_query_list(q, (place_id,))
            if rows:
                cols = ["nom", "rue", "code_postal", "ville", "pays"]
                self._place_data = dict(zip(cols, rows[0]))
        except Exception as e:
            print(f"[FenetreEditionLieu] Erreur chargement : {e}")
            self._place_data = {}

    # ==========================================================================
    #  CONSTRUCTION DE L'INTERFACE
    # ==========================================================================
    def _build_form(self, nom_initial: str):
        frm = ttk.Frame(self, padding=12)
        frm.pack(fill="both", expand=True)
        frm.columnconfigure(1, weight=1)

        ttk.Label(frm, text="Nom affiché *:").grid(
            row=0, column=0, sticky='e', padx=(0, 8), pady=6)
        self.var_nom = tk.StringVar(value=nom_initial)
        ttk.Entry(frm, textvariable=self.var_nom, width=32).grid(
            row=0, column=1, sticky='ew', pady=6)

        ttk.Separator(frm, orient='horizontal').grid(
            row=1, column=0, columnspan=2, sticky='ew', pady=(4, 10))

        ttk.Label(frm, text="Rue :").grid(
            row=2, column=0, sticky='e', padx=(0, 8), pady=6)
        self.var_rue = tk.StringVar()
        ttk.Entry(frm, textvariable=self.var_rue, width=32).grid(
            row=2, column=1, sticky='ew', pady=6)

        ttk.Label(frm, text="Code postal :").grid(
            row=3, column=0, sticky='e', padx=(0, 8), pady=6)
        self.var_code_postal = tk.StringVar()
        ttk.Entry(frm, textvariable=self.var_code_postal, width=16).grid(
            row=3, column=1, sticky='w', pady=6)

        ttk.Label(frm, text="Ville :").grid(
            row=4, column=0, sticky='e', padx=(0, 8), pady=6)
        self.var_ville = tk.StringVar()
        ttk.Entry(frm, textvariable=self.var_ville, width=32).grid(
            row=4, column=1, sticky='ew', pady=6)

        ttk.Label(frm, text="Pays :").grid(
            row=5, column=0, sticky='e', padx=(0, 8), pady=6)
        self.var_pays = tk.StringVar()
        ttk.Entry(frm, textvariable=self.var_pays, width=32).grid(
            row=5, column=1, sticky='ew', pady=6)

        ttk.Label(frm, text="* Champ obligatoire", font=('Arial', 8, 'italic'),
                  foreground='gray').grid(
            row=6, column=0, columnspan=2, sticky='w', pady=(10, 0))

    def _build_buttons(self):
        frm = ttk.Frame(self)
        frm.pack(fill='x', padx=12, pady=(0, 12))
        frm.columnconfigure(0, weight=1)

        ttk.Button(frm, text="❌ Annuler", command=self.destroy).grid(
            row=0, column=1, padx=5)
        ttk.Button(frm, text="✅ Enregistrer", command=self._enregistrer).grid(
            row=0, column=2, padx=5)

    # ==========================================================================
    #  PRÉ-REMPLISSAGE
    # ==========================================================================
    def _prefill(self):
        d = self._place_data
        if not d:
            return
        self.var_nom.set(d.get("nom") or "")
        self.var_rue.set(d.get("rue") or "")
        self.var_code_postal.set(d.get("code_postal") or "")
        self.var_ville.set(d.get("ville") or "")
        self.var_pays.set(d.get("pays") or "")

    # ==========================================================================
    #  ENREGISTREMENT
    # ==========================================================================
    def _enregistrer(self):
        nom = self.var_nom.get().strip()
        if not nom:
            messagebox.showwarning(
                "Champ manquant",
                "Le nom affiché du lieu est obligatoire.", parent=self)
            return

        rue         = self.var_rue.get().strip() or None
        code_postal = self.var_code_postal.get().strip() or None
        ville       = self.var_ville.get().strip() or None
        pays        = self.var_pays.get().strip() or None

        try:
            if self.place_id:
                self.db.execute_update(
                    """UPDATE places
                       SET nom = ?, rue = ?, code_postal = ?, ville = ?, pays = ?
                       WHERE id = ?""",
                    (nom, rue, code_postal, ville, pays, self.place_id)
                )
            else:
                # Mode création : vérifier l'unicité du nom (contrainte UNIQUE sur places.nom)
                existing = self.db.execute_query_list(
                    "SELECT id FROM places WHERE nom = ?", (nom,))
                if existing:
                    self.place_id = existing[0][0]
                    self.db.execute_update(
                        """UPDATE places
                           SET rue = ?, code_postal = ?, ville = ?, pays = ?
                           WHERE id = ?""",
                        (rue, code_postal, ville, pays, self.place_id)
                    )
                else:
                    new_id = self.db.execute_update(
                        """INSERT INTO places (nom, rue, code_postal, ville, pays)
                           VALUES (?, ?, ?, ?, ?)""",
                        (nom, rue, code_postal, ville, pays)
                    )
                    self.place_id = new_id

            self._saved = True
            self.destroy()

        except Exception as e:
            messagebox.showerror(
                "Erreur", f"Erreur lors de l'enregistrement :\n{e}", parent=self)


# ==============================================================================
#  TEST STANDALONE
# ==============================================================================
if __name__ == "__main__":

    class FakeDB:
        def execute_query_list(self, q, params=()):
            print(f"  SELECT {params}")
            if "places" in q and "nom = ?" in q and "SELECT id" in q:
                return []
            if "places" in q:
                return [("Paris", "12 rue de la Paix", "75002", "Paris", "France")]
            return []

        def execute_update(self, q, params=()):
            print(f"  UPDATE/INSERT {params}")
            return 1

    root = tk.Tk()
    root.withdraw()

    dlg = FenetreEditionLieu(root, FakeDB(), place_id=1)
    root.wait_window(dlg)
    print("Fenêtre fermée. _saved =", dlg._saved, "place_id =", dlg.place_id)
    root.destroy()
