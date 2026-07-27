import tkinter as tk
from tkinter import ttk, messagebox
from typing import Optional, List


# ==============================================================================
#  ONGLET RELATIONS
#  Affiche les personnes de l'entourage d'un individu, groupées par catégorie.
#
#  Sources des données :
#    - Automatique  : fratrie, cousins, neveux/nièces  → calculé depuis families
#    - Automatique  : témoins d'événements             → depuis events + witnesses
#    - Manuel       : table person_relations            → liens saisis à la main
# ==============================================================================

# Catégories affichées dans le TreeView (ordre d'apparition)
CATEGORIES = [
    "Fratrie",
    "Cousins",
    "Neveux / Nièces",
    "Témoins",
    "Parrain / Marraine",
    "Autres relations",
]

# Types de lien proposés pour les relations manuelles
TYPES_LIEN = [
    "Parrain",
    "Marraine",
    "Ami(e)",
    "Voisin(e)",
    "Collègue",
    "Tuteur / Tutrice",
    "Autre",
]


class OngletRelations(ttk.Frame):
    """
    Widget Frame à insérer dans un ttk.Notebook.

    Utilisation :
        onglet = OngletRelations(notebook, db, person_id=42)
        notebook.add(onglet, text="Relations")
        onglet.charger(42)   # ou appeler charger() à chaque changement de personne
    """

    def __init__(self, parent, db, person_id: Optional[int] = None):
        super().__init__(parent)
        self.db        = db
        self.person_id = person_id

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        self._build_toolbar()
        self._build_treeview()

        if person_id:
            self.charger(person_id)

    # ==========================================================================
    #  CONSTRUCTION UI
    # ==========================================================================

    def _build_toolbar(self):
        """Petite barre d'actions au-dessus du TreeView."""
        tb = tk.Frame(self, bg='#E3EAE9', bd=1, relief=tk.RAISED)
        tb.grid(row=0, column=0, sticky='ew')

        boutons = [
            ("➕ Ajouter",   self._ajouter_relation),
            ("✏️ Modifier",  self._modifier_relation),
            ("🗑️ Supprimer", self._supprimer_relation),
            ("🔄 Rafraîchir", lambda: self.charger(self.person_id)),
        ]
        for i, (label, cmd) in enumerate(boutons):
            tk.Button(tb, text=label, command=cmd,
                      relief=tk.FLAT, bg='#E3EAE9', width=12).grid(
                row=0, column=i, padx=2, pady=2)

    def _build_treeview(self):
        """TreeView groupé avec scrollbars."""
        frm = ttk.Frame(self)
        frm.grid(row=1, column=0, sticky='nsew', padx=4, pady=4)
        frm.rowconfigure(0, weight=1)
        frm.columnconfigure(0, weight=1)

        colonnes = ("Nom", "Id", "Lien", "Événement", "Date", "Note")
        self.tree = ttk.Treeview(frm, columns=colonnes,
                                 show="tree headings", selectmode="browse")
        self.tree.grid(row=0, column=0, sticky='nsew')

        # Colonne arbre (icône groupe)
        self.tree.column("#0",       width=180, stretch=False, anchor='w')
        self.tree.heading("#0",      text="Catégorie / Nom")

        self.tree.column("Nom",      width=160, anchor='w',      stretch=False)
        self.tree.column("Id",       width=50,  anchor='center', stretch=False)
        self.tree.column("Lien",     width=120, anchor='w',      stretch=False)
        self.tree.column("Événement",width=80,  anchor='w',      stretch=False)
        self.tree.column("Date",     width=90,  anchor='center', stretch=False)
        self.tree.column("Note",     width=200, anchor='w',      stretch=True)

        self.tree.heading("Nom",       text="Nom complet")
        self.tree.heading("Id",        text="N°")
        self.tree.heading("Lien",      text="Type de lien")
        self.tree.heading("Événement", text="Événement")
        self.tree.heading("Date",      text="Date")
        self.tree.heading("Note",      text="Note")

        # Scrollbars
        vsb = ttk.Scrollbar(frm, orient='vertical',   command=self.tree.yview)
        hsb = ttk.Scrollbar(frm, orient='horizontal', command=self.tree.xview)
        vsb.grid(row=0, column=1, sticky='ns')
        hsb.grid(row=1, column=0, sticky='ew')
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        # Style des nœuds parents (catégories)
        self.tree.tag_configure('categorie', font=('Arial', 9, 'bold'),
                                foreground='#2c5f8a')
        self.tree.tag_configure('manuel',    foreground='#555555')
        self.tree.tag_configure('auto',      foreground='#333333')

        # Double-clic : ouvrir la fiche de la personne
        self.tree.bind("<Double-1>", self._on_double_click)

    # ==========================================================================
    #  CHARGEMENT DES DONNÉES
    # ==========================================================================

    def charger(self, person_id: int):
        """Point d'entrée principal — (re)charge toutes les relations."""
        self.person_id = person_id
        self.tree.delete(*self.tree.get_children())

        donnees = self._collecter_toutes_relations(person_id)

        for categorie in CATEGORIES:
            lignes = donnees.get(categorie, [])
            # Créer le nœud parent même si vide (pour la lisibilité)
            noeud = self.tree.insert(
                "", "end",
                text=f"  {categorie}  ({len(lignes)})",
                values=("", "", "", "", "", ""),
                tags=('categorie',),
                open=len(lignes) > 0   # ouvert si des données
            )
            for ligne in lignes:
                self.tree.insert(
                    noeud, "end",
                    text="",
                    values=(
                        ligne.get("nom", ""),
                        ligne.get("person_id", ""),
                        ligne.get("lien", ""),
                        ligne.get("event_code", ""),
                        ligne.get("date", ""),
                        ligne.get("note", ""),
                    ),
                    tags=(ligne.get("source", "auto"),
                          f"pid_{ligne.get('person_id', '')}",
                          f"relid_{ligne.get('relation_id', '')}"),
                )

    def _collecter_toutes_relations(self, person_id: int) -> dict:
        """Regroupe toutes les sources de relations dans un dict {catégorie: [lignes]}."""
        result = {cat: [] for cat in CATEGORIES}

        result["Fratrie"]          = self._get_fratrie(person_id)
        result["Cousins"]          = self._get_cousins(person_id)
        result["Neveux / Nièces"]  = self._get_neveux(person_id)
        result["Témoins"]          = self._get_temoins(person_id)

        # Relations manuelles : on les répartit selon leur type
        manuelles = self._get_relations_manuelles(person_id)
        for rel in manuelles:
            lien = rel.get("lien", "Autre")
            if lien in ("Parrain", "Marraine"):
                result["Parrain / Marraine"].append(rel)
            else:
                result["Autres relations"].append(rel)

        return result

    # ------------------------------------------------------------------
    #  Sources automatiques
    # ------------------------------------------------------------------

    def _get_fratrie(self, person_id: int) -> List[dict]:
        """Frères et sœurs : même family_id dans family_children."""
        q = """
            SELECT DISTINCT p.id, p.first_name, p.last_name, p.birth_date
            FROM family_children fc1
            JOIN family_children fc2 ON fc1.family_id = fc2.family_id
            JOIN persons p ON p.id = fc2.child_id
            WHERE fc1.child_id = ?
              AND fc2.child_id != ?
            ORDER BY p.birth_date
        """
        return self._rows_to_dicts(person_id, q, (person_id, person_id),
                                   lien="Frère / Sœur")

    def _get_cousins(self, person_id: int) -> List[dict]:
        """
        Cousins germains :
        enfants des frères/sœurs du père ou de la mère de person_id.
        """
        q = """
            SELECT DISTINCT p.id, p.first_name, p.last_name, p.birth_date
            FROM family_children fc_me         -- famille où je suis enfant
            JOIN families f_parents            -- ma famille parentale
              ON f_parents.id = fc_me.family_id
            -- frères/sœurs du père
            JOIN family_children fc_uncle
              ON fc_uncle.child_id IN (
                    SELECT fc2.child_id FROM family_children fc2
                    JOIN family_children fc_p ON fc_p.family_id = fc2.family_id
                    WHERE fc_p.child_id = f_parents.father_id
                      AND fc2.child_id != f_parents.father_id
              )
            JOIN family_children fc_cousin
              ON fc_cousin.family_id IN (
                    SELECT id FROM families
                    WHERE father_id = fc_uncle.child_id
                       OR mother_id = fc_uncle.child_id
              )
            JOIN persons p ON p.id = fc_cousin.child_id
            WHERE fc_me.child_id = ?
              AND p.id != ?
        """
        return self._rows_to_dicts(person_id, q, (person_id, person_id),
                                   lien="Cousin(e)")

    def _get_neveux(self, person_id: int) -> List[dict]:
        """
        Neveux/nièces : enfants des frères et sœurs.
        """
        q = """
            SELECT DISTINCT p.id, p.first_name, p.last_name, p.birth_date
            FROM family_children fc_me
            JOIN family_children fc_sib
              ON fc_sib.family_id = fc_me.family_id
             AND fc_sib.child_id != ?
            JOIN families f_sib
              ON f_sib.father_id = fc_sib.child_id
              OR f_sib.mother_id = fc_sib.child_id
            JOIN family_children fc_nev ON fc_nev.family_id = f_sib.id
            JOIN persons p ON p.id = fc_nev.child_id
            WHERE fc_me.child_id = ?
        """
        return self._rows_to_dicts(person_id, q, (person_id, person_id),
                                   lien="Neveu / Nièce")

    def _get_temoins(self, person_id: int) -> List[dict]:
        """
        Témoins : depuis la table witnesses liée aux events de la personne.
        La table witnesses est créée dans init_db (voir ci-dessous).
        """
        q = """
            SELECT DISTINCT p.id, p.first_name, p.last_name,
                            e.event_code, e.date
            FROM witnesses w
            JOIN events e  ON e.id  = w.event_id
            JOIN persons p ON p.id  = w.witness_person_id
            WHERE e.person_id = ?
            ORDER BY e.date
        """
        rows = []
        try:
            data = self.db.execute_query_list(q, (person_id,))
            for row in data:
                pid, fn, ln, ev_code, date = row
                rows.append({
                    "person_id":   pid,
                    "nom":         f"{fn} {ln}",
                    "lien":        "Témoin",
                    "event_code":  ev_code or "",
                    "date":        date or "",
                    "note":        "",
                    "source":      "auto",
                    "relation_id": None,
                })
        except Exception as e:
            print(f"[OngletRelations] _get_temoins : {e}")
        return rows

    def _get_relations_manuelles(self, person_id: int) -> List[dict]:
        """Lit la table person_relations pour les liens saisis manuellement."""
        q = """
            SELECT r.id, r.related_person_id, p.first_name, p.last_name,
                   r.type_lien, r.note
            FROM person_relations r
            JOIN persons p ON p.id = r.related_person_id
            WHERE r.person_id = ?
            ORDER BY r.type_lien, p.last_name
        """
        rows = []
        try:
            data = self.db.execute_query_list(q, (person_id,))
            for row in data:
                rel_id, pid, fn, ln, lien, note = row
                rows.append({
                    "person_id":   pid,
                    "nom":         f"{fn} {ln}",
                    "lien":        lien or "Autre",
                    "event_code":  "",
                    "date":        "",
                    "note":        note or "",
                    "source":      "manuel",
                    "relation_id": rel_id,
                })
        except Exception as e:
            print(f"[OngletRelations] _get_relations_manuelles : {e}")
        return rows

    # ------------------------------------------------------------------
    #  Helper
    # ------------------------------------------------------------------

    def _rows_to_dicts(self, person_id: int, query: str,
                       params: tuple, lien: str) -> List[dict]:
        """Exécute une requête et convertit les lignes en dicts standard."""
        rows = []
        try:
            data = self.db.execute_query_list(query, params)
            for row in data:
                pid, fn, ln = row[0], row[1], row[2]
                date = row[3] if len(row) > 3 else ""
                rows.append({
                    "person_id":   pid,
                    "nom":         f"{fn} {ln}",
                    "lien":        lien,
                    "event_code":  "",
                    "date":        date or "",
                    "note":        "",
                    "source":      "auto",
                    "relation_id": None,
                })
        except Exception as e:
            print(f"[OngletRelations] requête '{lien}' : {e}")
        return rows

    # ==========================================================================
    #  ACTIONS TOOLBAR
    # ==========================================================================

    def _ajouter_relation(self):
        """Ouvre le dialog d'ajout d'une relation manuelle."""
        if not self.person_id:
            return
        dlg = _DialogRelation(self, self.db, self.person_id)
        self.wait_window(dlg)
        if dlg.saved:
            self.charger(self.person_id)

    def _modifier_relation(self):
        """Modifie une relation manuelle sélectionnée."""
        rel_id, pid = self._get_selection_ids()
        if rel_id is None:
            messagebox.showwarning("Attention",
                "Sélectionnez une relation manuelle à modifier.", parent=self)
            return
        dlg = _DialogRelation(self, self.db, self.person_id, relation_id=rel_id)
        self.wait_window(dlg)
        if dlg.saved:
            self.charger(self.person_id)

    def _supprimer_relation(self):
        """Supprime une relation manuelle sélectionnée."""
        rel_id, _ = self._get_selection_ids()
        if rel_id is None:
            messagebox.showwarning("Attention",
                "Sélectionnez une relation manuelle à supprimer.", parent=self)
            return
        if not messagebox.askyesno("Confirmation",
                "Supprimer cette relation ?", parent=self):
            return
        try:
            self.db.execute_update(
                "DELETE FROM person_relations WHERE id = ?", (rel_id,))
            self.charger(self.person_id)
        except Exception as e:
            messagebox.showerror("Erreur", str(e), parent=self)

    def _on_double_click(self, event):
        """Double-clic sur une personne : affiche son ID (à brancher sur FenetreEditionIndividu)."""
        sel = self.tree.selection()
        if not sel:
            return
        tags = self.tree.item(sel[0], "tags")
        pid = None
        for t in tags:
            if t.startswith("pid_"):
                try:
                    pid = int(t[4:])
                except ValueError:
                    pass
        if pid:
            # Brancher ici sur FenetreEditionIndividu si souhaité
            messagebox.showinfo("Personne",
                f"Ouvrir fiche personne ID={pid}\n(à brancher sur FenetreEditionIndividu)",
                parent=self)

    def _get_selection_ids(self):
        """
        Retourne (relation_id, person_id) depuis les tags de la ligne sélectionnée.
        relation_id est None si la ligne est auto ou un nœud catégorie.
        """
        sel = self.tree.selection()
        if not sel:
            return None, None
        tags  = self.tree.item(sel[0], "tags")
        rel_id = None
        pid    = None
        for t in tags:
            if t.startswith("relid_"):
                try:
                    v = int(t[6:])
                    rel_id = v if v else None
                except ValueError:
                    pass
            if t.startswith("pid_"):
                try:
                    pid = int(t[4:])
                except ValueError:
                    pass
        return rel_id, pid


# ==============================================================================
#  DIALOG AJOUT / MODIFICATION D'UNE RELATION MANUELLE
# ==============================================================================

class _DialogRelation(tk.Toplevel):
    """Dialog modal pour saisir ou modifier une relation manuelle."""

    def __init__(self, parent, db, person_id: int,
                 relation_id: Optional[int] = None):
        super().__init__(parent)
        self.db          = db
        self.person_id   = person_id
        self.relation_id = relation_id
        self.saved       = False

        self.title("Relation manuelle")
        self.geometry("480x280")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self._data = {}
        if relation_id:
            self._charger(relation_id)

        self._build()
        self._prefill()

    def _charger(self, rel_id: int):
        q = """
            SELECT related_person_id, type_lien, note
            FROM person_relations WHERE id = ?
        """
        try:
            rows = self.db.execute_query_list(q, (rel_id,))
            if rows:
                self._data = {
                    "related_person_id": rows[0][0],
                    "type_lien":         rows[0][1],
                    "note":              rows[0][2] or "",
                }
        except Exception as e:
            print(f"[_DialogRelation] {e}")

    def _build(self):
        frm = ttk.Frame(self, padding=16)
        frm.pack(fill='both', expand=True)
        frm.columnconfigure(1, weight=1)

        # Recherche personne
        ttk.Label(frm, text="Personne liée :").grid(
            row=0, column=0, sticky='e', padx=(0, 8), pady=6)

        self.var_search = tk.StringVar()
        self._entry_search = ttk.Entry(frm, textvariable=self.var_search, width=30)
        self._entry_search.grid(row=0, column=1, sticky='ew', pady=6)

        ttk.Button(frm, text="🔍 Chercher",
                   command=self._chercher_personne).grid(
            row=0, column=2, padx=(6, 0), pady=6)

        # Résultat recherche
        self._lbl_result = ttk.Label(frm, text="", foreground='gray',
                                     font=('Arial', 9, 'italic'))
        self._lbl_result.grid(row=1, column=1, columnspan=2, sticky='w')
        self._selected_pid: Optional[int] = self._data.get("related_person_id")

        # Type de lien
        ttk.Label(frm, text="Type de lien :").grid(
            row=2, column=0, sticky='e', padx=(0, 8), pady=6)
        self.var_lien = tk.StringVar(value=self._data.get("type_lien", TYPES_LIEN[0]))
        ttk.Combobox(frm, textvariable=self.var_lien,
                     values=TYPES_LIEN, state='readonly', width=20).grid(
            row=2, column=1, sticky='w', pady=6)

        # Note
        ttk.Label(frm, text="Note :").grid(
            row=3, column=0, sticky='ne', padx=(0, 8), pady=6)
        self.var_note = tk.StringVar(value=self._data.get("note", ""))
        ttk.Entry(frm, textvariable=self.var_note, width=40).grid(
            row=3, column=1, columnspan=2, sticky='ew', pady=6)

        # Boutons
        btn_frm = ttk.Frame(frm)
        btn_frm.grid(row=4, column=0, columnspan=3, sticky='e', pady=(16, 0))
        ttk.Button(btn_frm, text="❌ Annuler",
                   command=self.destroy).pack(side='left', padx=4)
        ttk.Button(btn_frm, text="✅ Enregistrer",
                   command=self._enregistrer).pack(side='left', padx=4)

    def _prefill(self):
        if self._selected_pid:
            try:
                rows = self.db.execute_query_list(
                    "SELECT first_name, last_name FROM persons WHERE id=?",
                    (self._selected_pid,))
                if rows:
                    self._lbl_result.config(
                        text=f"✔ {rows[0][0]} {rows[0][1]} (#{self._selected_pid})",
                        foreground='green')
            except Exception:
                pass

    def _chercher_personne(self):
        """Recherche dans persons par nom/prénom."""
        terme = self.var_search.get().strip()
        if not terme:
            return
        q = """
            SELECT id, first_name, last_name
            FROM persons
            WHERE first_name LIKE ? OR last_name LIKE ?
            ORDER BY last_name, first_name
            LIMIT 50
        """
        like = f"%{terme}%"
        try:
            rows = self.db.execute_query_list(q, (like, like))
        except Exception as e:
            messagebox.showerror("Erreur", str(e), parent=self)
            return

        if not rows:
            self._lbl_result.config(text="Aucun résultat.", foreground='gray')
            return

        if len(rows) == 1:
            self._selected_pid = rows[0][0]
            self._lbl_result.config(
                text=f"✔ {rows[0][1]} {rows[0][2]} (#{rows[0][0]})",
                foreground='green')
            return

        # Plusieurs résultats → mini liste de choix
        self._ouvrir_liste_choix(rows)

    def _ouvrir_liste_choix(self, rows):
        dlg = tk.Toplevel(self)
        dlg.title("Choisir une personne")
        dlg.geometry("360x300")
        dlg.transient(self)
        dlg.grab_set()

        lb = tk.Listbox(dlg, font=('Arial', 10))
        lb.pack(fill='both', expand=True, padx=8, pady=8)
        for pid, fn, ln in rows:
            lb.insert(tk.END, f"{fn} {ln}  (#{pid})")

        def choisir():
            sel = lb.curselection()
            if not sel:
                return
            pid, fn, ln = rows[sel[0]]
            self._selected_pid = pid
            self._lbl_result.config(
                text=f"✔ {fn} {ln} (#{pid})", foreground='green')
            dlg.destroy()

        ttk.Button(dlg, text="Choisir", command=choisir).pack(pady=4)
        dlg.wait_window()

    def _enregistrer(self):
        if not self._selected_pid:
            messagebox.showwarning("Attention",
                "Veuillez sélectionner une personne.", parent=self)
            return
        lien = self.var_lien.get()
        note = self.var_note.get().strip() or None

        try:
            if self.relation_id:
                self.db.execute_update("""
                    UPDATE person_relations
                    SET related_person_id=?, type_lien=?, note=?
                    WHERE id=?
                """, (self._selected_pid, lien, note, self.relation_id))
            else:
                self.db.execute_update("""
                    INSERT INTO person_relations
                        (person_id, related_person_id, type_lien, note)
                    VALUES (?, ?, ?, ?)
                """, (self.person_id, self._selected_pid, lien, note))
            self.saved = True
            self.destroy()
        except Exception as e:
            messagebox.showerror("Erreur", str(e), parent=self)


# ==============================================================================
#  TABLES À AJOUTER DANS DB.init_db()
# ==============================================================================
"""
    # Table des relations manuelles entre personnes
    cur.execute(\"\"\"
    CREATE TABLE IF NOT EXISTS person_relations (
        id                 INTEGER PRIMARY KEY AUTOINCREMENT,
        person_id          INTEGER NOT NULL REFERENCES persons(id),
        related_person_id  INTEGER NOT NULL REFERENCES persons(id),
        type_lien          TEXT NOT NULL,
        note               TEXT,
        UNIQUE(person_id, related_person_id, type_lien)
    );
    \"\"\")

    # Table des témoins d'événements
    cur.execute(\"\"\"
    CREATE TABLE IF NOT EXISTS witnesses (
        id                INTEGER PRIMARY KEY AUTOINCREMENT,
        event_id          INTEGER NOT NULL REFERENCES events(id),
        witness_person_id INTEGER NOT NULL REFERENCES persons(id),
        role              TEXT,
        note              TEXT,
        UNIQUE(event_id, witness_person_id)
    );
    \"\"\")
"""


# ==============================================================================
#  INTÉGRATION DANS classFenetreEditionIndividu2.py
# ==============================================================================
"""
1. Ajouter l'import en tête de fichier :
        from .classOngletRelations import OngletRelations

2. Dans __init__, après la création du notebook, ajouter :
        self.onglet_relations = OngletRelations(self.notebook, self.db,
                                                person_id=self.person_id)
        self.notebook.add(self.onglet_relations, text="Relations")

3. Si vous souhaitez que l'onglet se recharge quand on change de personne,
   appeler depuis la méthode qui gère le changement :
        self.onglet_relations.charger(new_person_id)
"""


# ==============================================================================
#  TEST STANDALONE
# ==============================================================================
if __name__ == "__main__":

    class FakeDB:
        def execute_query_list(self, q, params=()):
            # Simuler fratrie
            if "family_children fc1" in q:
                return [(2, "Pierre", "DUPONT", "1985-03-10"),
                        (3, "Anne",   "DUPONT", "1990-07-22")]
            # Pas de cousins / neveux / témoins / relations manuelles
            return []

        def execute_update(self, q, params=()):
            print(f"  DB UPDATE {params}")
            return 1

    root = tk.Tk()
    root.title("Test OngletRelations")
    root.geometry("800x500")

    nb = ttk.Notebook(root)
    nb.pack(fill='both', expand=True)

    onglet = OngletRelations(nb, FakeDB(), person_id=1)
    nb.add(onglet, text="Relations")

    root.mainloop()
