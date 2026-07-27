import tkinter as tk
from tkinter import ttk, messagebox
from typing import Optional, List, Dict


# ==============================================================================
#  ONGLET RELATIONS  v2
#
#  Nouveautes vs v1 :
#   - Cache en base (table relations_cache) : chargement immediat si deja calcule
#   - Oncles / Tantes : nouveau noeud dedie
#   - Cousins hierarchiques : affiches SOUS leur oncle/tante
#   - Calcul cousins en Python (2 requetes simples au lieu d une seule complexe)
#   - Bouton Recalculer : vide le cache et refait le calcul
# ==============================================================================

CATEGORIES = [
    "Fratrie",
    "Oncles / Tantes",
    "Cousins",
    "Neveux / Nieces",
    "Temoins",
    "Parrain / Marraine",
    "Autres relations",
]

TYPES_LIEN = [
    "Parrain", "Marraine", "Ami(e)", "Voisin(e)",
    "Collegue", "Tuteur / Tutrice", "Autre",
]


class OngletRelations(ttk.Frame):
    """
    Widget Frame a inserer dans un ttk.Notebook.

    Utilisation :
        onglet = OngletRelations(notebook, db, person_id=42)
        notebook.add(onglet, text="Relations")
        onglet.charger(42)
    """

    def __init__(self, parent, db, person_id=None):
        super().__init__(parent)
        self.db        = db
        self.person_id = person_id
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        self._build_toolbar()
        self._build_treeview()
        if person_id:
            self.charger(person_id)

    # ======================================================================
    #  UI
    # ======================================================================

    def _build_toolbar(self):
        tb = tk.Frame(self, bg="#E3EAE9", bd=1, relief=tk.RAISED)
        tb.grid(row=0, column=0, sticky="ew")
        for i, (label, cmd) in enumerate([
            ("+ Ajouter",  self._ajouter_relation),
            ("Modifier",   self._modifier_relation),
            ("Supprimer",  self._supprimer_relation),
            ("Recalculer", self._recalculer),
        ]):
            tk.Button(tb, text=label, command=cmd,
                      relief=tk.FLAT, bg="#E3EAE9", width=13).grid(
                row=0, column=i, padx=2, pady=2)

    def _build_treeview(self):
        frm = ttk.Frame(self)
        frm.grid(row=1, column=0, sticky="nsew", padx=4, pady=4)
        frm.rowconfigure(0, weight=1)
        frm.columnconfigure(0, weight=1)

        cols = ("Nom", "Id", "Lien", "Evenement", "Date", "Note")
        self.tree = ttk.Treeview(frm, columns=cols,
                                 show="tree headings", selectmode="browse")
        self.tree.grid(row=0, column=0, sticky="nsew")

        self.tree.column("#0",        width=200, stretch=False, anchor="w")
        self.tree.heading("#0",       text="Categorie / Nom")
        self.tree.column("Nom",       width=160, anchor="w",      stretch=False)
        self.tree.column("Id",        width=50,  anchor="center", stretch=False)
        self.tree.column("Lien",      width=120, anchor="w",      stretch=False)
        self.tree.column("Evenement", width=80,  anchor="w",      stretch=False)
        self.tree.column("Date",      width=90,  anchor="center", stretch=False)
        self.tree.column("Note",      width=200, anchor="w",      stretch=True)

        self.tree.heading("Nom",       text="Nom complet")
        self.tree.heading("Id",        text="N")
        self.tree.heading("Lien",      text="Type de lien")
        self.tree.heading("Evenement", text="Evenement")
        self.tree.heading("Date",      text="Date")
        self.tree.heading("Note",      text="Note")

        vsb = ttk.Scrollbar(frm, orient="vertical",   command=self.tree.yview)
        hsb = ttk.Scrollbar(frm, orient="horizontal", command=self.tree.xview)
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.tree.tag_configure("cat",      font=("Arial", 9, "bold"),   foreground="#2c5f8a")
        self.tree.tag_configure("sous_cat", font=("Arial", 9, "italic"), foreground="#555588")
        self.tree.tag_configure("manuel",   foreground="#555555")
        self.tree.tag_configure("auto",     foreground="#222222")

        self.tree.bind("<Double-1>", self._on_double_click)

    # ======================================================================
    #  CHARGEMENT PRINCIPAL
    # ======================================================================

    def charger(self, person_id: int):
        """Charge depuis le cache si disponible, sinon calcule et met en cache."""
        self.person_id = person_id
        self.tree.delete(*self.tree.get_children())
        if self._cache_existe(person_id):
            donnees = self._lire_cache(person_id)
        else:
            donnees = self._calculer_toutes_relations(person_id)
            self._ecrire_cache(person_id, donnees)
        self._afficher(donnees)

    def _recalculer(self):
        """Vide le cache de cette personne et refait le calcul."""
        if not self.person_id:
            return
        try:
            self.db.execute_update(
                "DELETE FROM relations_cache WHERE person_id = ?",
                (self.person_id,))
        except Exception as e:
            print(f"[Relations] _recalculer : {e}")
        self.charger(self.person_id)

    # ======================================================================
    #  CACHE
    # ======================================================================

    def _cache_existe(self, person_id: int) -> bool:
        try:
            rows = self.db.execute_query_list(
                "SELECT COUNT(*) FROM relations_cache WHERE person_id = ?",
                (person_id,))
            return bool(rows and rows[0][0] > 0)
        except Exception:
            return False

    def _lire_cache(self, person_id: int) -> dict:
        result = {cat: [] for cat in CATEGORIES}
        try:
            rows = self.db.execute_query_list("""
                SELECT rc.categorie, rc.related_person_id,
                       p.first_name, p.last_name,
                       rc.type_lien, rc.event_code, rc.date,
                       rc.note, rc.source, rc.relation_id,
                       rc.parent_person_id,
                       pp.first_name, pp.last_name
                FROM relations_cache rc
                JOIN persons p  ON p.id  = rc.related_person_id
                LEFT JOIN persons pp ON pp.id = rc.parent_person_id
                WHERE rc.person_id = ?
                ORDER BY rc.categorie, rc.parent_person_id, p.last_name
            """, (person_id,))
            for row in rows:
                cat, pid, fn, ln, lien, ev, date, note, src, rid, ppid, pfn, pln = row
                if cat not in result:
                    result[cat] = []
                result[cat].append({
                    "person_id":   pid,
                    "nom":         f"{fn} {ln}",
                    "lien":        lien or "",
                    "event_code":  ev or "",
                    "date":        date or "",
                    "note":        note or "",
                    "source":      src or "auto",
                    "relation_id": rid,
                    "parent_pid":  ppid,
                    "parent_nom":  f"{pfn} {pln}" if pfn else "",
                })
        except Exception as e:
            print(f"[Relations] _lire_cache : {e}")
        return result

    def _ecrire_cache(self, person_id: int, donnees: dict):
        try:
            self.db.execute_update(
                "DELETE FROM relations_cache WHERE person_id = ?", (person_id,))
            for cat, lignes in donnees.items():
                for lig in lignes:
                    self.db.execute_update("""
                        INSERT INTO relations_cache
                            (person_id, categorie, related_person_id,
                             type_lien, event_code, date, note,
                             source, relation_id, parent_person_id)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        person_id, cat,
                        lig.get("person_id"),
                        lig.get("lien") or None,
                        lig.get("event_code") or None,
                        lig.get("date") or None,
                        lig.get("note") or None,
                        lig.get("source", "auto"),
                        lig.get("relation_id") or None,
                        lig.get("parent_pid") or None,
                    ))
        except Exception as e:
            print(f"[Relations] _ecrire_cache : {e}")

    # ======================================================================
    #  CALCUL
    # ======================================================================

    def _calculer_toutes_relations(self, person_id: int) -> dict:
        result = {cat: [] for cat in CATEGORIES}
        result["Fratrie"]          = self._get_fratrie(person_id)
        oncles_tantes              = self._get_oncles_tantes(person_id)
        result["Oncles / Tantes"]  = oncles_tantes
        result["Cousins"]          = self._get_cousins(oncles_tantes)
        result["Neveux / Nieces"]  = self._get_neveux(person_id)
        result["Temoins"]          = self._get_temoins(person_id)
        for rel in self._get_relations_manuelles(person_id):
            lien = rel.get("lien", "Autre")
            if lien in ("Parrain", "Marraine"):
                result["Parrain / Marraine"].append(rel)
            else:
                result["Autres relations"].append(rel)
        return result

    def _get_fratrie(self, person_id: int) -> list:
        return self._rows_to_dicts("""
            SELECT DISTINCT p.id, p.first_name, p.last_name, p.birth_date
            FROM family_children fc1
            JOIN family_children fc2 ON fc1.family_id = fc2.family_id
            JOIN persons p ON p.id = fc2.child_id
            WHERE fc1.child_id = ? AND fc2.child_id != ?
            ORDER BY p.birth_date
        """, (person_id, person_id), lien="Frere / Soeur")

    def _get_oncles_tantes(self, person_id: int) -> list:
        """
        Etape 1 : trouver les parents.
        Etape 2 : trouver les freres/soeurs de chaque parent.
        """
        try:
            parents = self.db.execute_query_list("""
                SELECT f.father_id, f.mother_id
                FROM family_children fc
                JOIN families f ON f.id = fc.family_id
                WHERE fc.child_id = ?
            """, (person_id,))
        except Exception as e:
            print(f"[Relations] parents : {e}")
            return []

        parent_ids = []
        for row in parents:
            if row[0]: parent_ids.append(row[0])
            if row[1]: parent_ids.append(row[1])
        if not parent_ids:
            return []

        oncles_tantes = []
        deja_vus = set()
        for parent_id in parent_ids:
            try:
                freres = self.db.execute_query_list("""
                    SELECT DISTINCT p.id, p.first_name, p.last_name, p.birth_date
                    FROM family_children fc1
                    JOIN family_children fc2 ON fc1.family_id = fc2.family_id
                    JOIN persons p ON p.id = fc2.child_id
                    WHERE fc1.child_id = ? AND fc2.child_id != ?
                    ORDER BY p.birth_date
                """, (parent_id, parent_id))
            except Exception as e:
                print(f"[Relations] oncles parent {parent_id} : {e}")
                continue
            for row in freres:
                pid = row[0]
                if pid in deja_vus: continue
                deja_vus.add(pid)
                oncles_tantes.append({
                    "person_id": pid, "nom": f"{row[1]} {row[2]}",
                    "lien": "Oncle / Tante", "event_code": "",
                    "date": row[3] or "", "note": "", "source": "auto",
                    "relation_id": None, "parent_pid": None, "parent_nom": "",
                })
        return oncles_tantes

    def _get_cousins(self, oncles_tantes: list) -> list:
        """
        Pour chaque oncle/tante : chercher ses enfants.
        parent_pid = id oncle/tante pour affichage hierarchique.
        """
        cousins = []
        deja_vus = set()
        for ot in oncles_tantes:
            ot_id, ot_nom = ot["person_id"], ot["nom"]
            try:
                enfants = self.db.execute_query_list("""
                    SELECT DISTINCT p.id, p.first_name, p.last_name, p.birth_date
                    FROM families f
                    JOIN family_children fc ON fc.family_id = f.id
                    JOIN persons p ON p.id = fc.child_id
                    WHERE f.father_id = ? OR f.mother_id = ?
                    ORDER BY p.birth_date
                """, (ot_id, ot_id))
            except Exception as e:
                print(f"[Relations] cousins de {ot_id} : {e}")
                continue
            for row in enfants:
                pid = row[0]
                if pid in deja_vus: continue
                deja_vus.add(pid)
                cousins.append({
                    "person_id": pid, "nom": f"{row[1]} {row[2]}",
                    "lien": "Cousin(e)", "event_code": "",
                    "date": row[3] or "", "note": "", "source": "auto",
                    "relation_id": None,
                    "parent_pid": ot_id,   # cle pour regroupement
                    "parent_nom": ot_nom,
                })
        return cousins

    def _get_neveux(self, person_id: int) -> list:
        """Enfants des freres et soeurs."""
        try:
            freres = self.db.execute_query_list("""
                SELECT DISTINCT fc2.child_id
                FROM family_children fc1
                JOIN family_children fc2 ON fc1.family_id = fc2.family_id
                WHERE fc1.child_id = ? AND fc2.child_id != ?
            """, (person_id, person_id))
        except Exception as e:
            print(f"[Relations] neveux (fratrie) : {e}")
            return []

        neveux = []
        deja_vus = set()
        for (sib_id,) in freres:
            try:
                enfants = self.db.execute_query_list("""
                    SELECT DISTINCT p.id, p.first_name, p.last_name, p.birth_date
                    FROM families f
                    JOIN family_children fc ON fc.family_id = f.id
                    JOIN persons p ON p.id = fc.child_id
                    WHERE f.father_id = ? OR f.mother_id = ?
                    ORDER BY p.birth_date
                """, (sib_id, sib_id))
            except Exception as e:
                print(f"[Relations] neveux de {sib_id} : {e}")
                continue
            for row in enfants:
                pid = row[0]
                if pid in deja_vus: continue
                deja_vus.add(pid)
                neveux.append({
                    "person_id": pid, "nom": f"{row[1]} {row[2]}",
                    "lien": "Neveu / Niece", "event_code": "",
                    "date": row[3] or "", "note": "", "source": "auto",
                    "relation_id": None, "parent_pid": None, "parent_nom": "",
                })
        return neveux

    def _get_temoins(self, person_id: int) -> list:
        rows = []
        try:
            data = self.db.execute_query_list("""
                SELECT DISTINCT p.id, p.first_name, p.last_name,
                                e.event_code, e.date
                FROM witnesses w
                JOIN events e  ON e.id  = w.event_id
                JOIN persons p ON p.id  = w.witness_person_id
                WHERE e.person_id = ?
                ORDER BY e.date
            """, (person_id,))
            for row in data:
                pid, fn, ln, ev_code, date = row
                rows.append({
                    "person_id": pid, "nom": f"{fn} {ln}",
                    "lien": "Temoin", "event_code": ev_code or "",
                    "date": date or "", "note": "", "source": "auto",
                    "relation_id": None, "parent_pid": None, "parent_nom": "",
                })
        except Exception as e:
            print(f"[Relations] _get_temoins : {e}")
        return rows

    def _get_relations_manuelles(self, person_id: int) -> list:
        rows = []
        try:
            data = self.db.execute_query_list("""
                SELECT r.id, r.related_person_id, p.first_name, p.last_name,
                       r.type_lien, r.note
                FROM person_relations r
                JOIN persons p ON p.id = r.related_person_id
                WHERE r.person_id = ?
                ORDER BY r.type_lien, p.last_name
            """, (person_id,))
            for row in data:
                rel_id, pid, fn, ln, lien, note = row
                rows.append({
                    "person_id": pid, "nom": f"{fn} {ln}",
                    "lien": lien or "Autre", "event_code": "",
                    "date": "", "note": note or "", "source": "manuel",
                    "relation_id": rel_id, "parent_pid": None, "parent_nom": "",
                })
        except Exception as e:
            print(f"[Relations] _get_relations_manuelles : {e}")
        return rows

    def _rows_to_dicts(self, query: str, params: tuple, lien: str) -> list:
        rows = []
        try:
            data = self.db.execute_query_list(query, params)
            for row in data:
                pid, fn, ln = row[0], row[1], row[2]
                date = row[3] if len(row) > 3 else ""
                rows.append({
                    "person_id": pid, "nom": f"{fn} {ln}",
                    "lien": lien, "event_code": "",
                    "date": date or "", "note": "", "source": "auto",
                    "relation_id": None, "parent_pid": None, "parent_nom": "",
                })
        except Exception as e:
            print(f"[Relations] _rows_to_dicts '{lien}' : {e}")
        return rows

    # ======================================================================
    #  AFFICHAGE TREEVIEW
    # ======================================================================

    def _afficher(self, donnees: dict):
        """
        Cousins : regroupes sous chaque oncle/tante.
        Toutes les autres categories : liste plate.
        """
        self.tree.delete(*self.tree.get_children())

        for cat in CATEGORIES:
            lignes = donnees.get(cat, [])

            if cat == "Cousins":
                groupes = {}
                for lig in lignes:
                    ppid = lig.get("parent_pid") or 0
                    if ppid not in groupes:
                        groupes[ppid] = {"nom": lig.get("parent_nom", "Inconnu"), "enfants": []}
                    groupes[ppid]["enfants"].append(lig)

                noeud_cat = self.tree.insert("", "end",
                    text=f"  Cousins  ({len(lignes)})",
                    values=("", "", "", "", "", ""),
                    tags=("cat",), open=len(lignes) > 0)

                for ppid, groupe in groupes.items():
                    noeud_ot = self.tree.insert(noeud_cat, "end",
                        text=f"    via {groupe['nom']}",
                        values=("", "", "", "", "", ""),
                        tags=("sous_cat",), open=True)
                    for lig in groupe["enfants"]:
                        self._inserer_ligne(noeud_ot, lig)
            else:
                noeud_cat = self.tree.insert("", "end",
                    text=f"  {cat}  ({len(lignes)})",
                    values=("", "", "", "", "", ""),
                    tags=("cat",), open=len(lignes) > 0)
                for lig in lignes:
                    self._inserer_ligne(noeud_cat, lig)

    def _inserer_ligne(self, parent: str, lig: dict):
        self.tree.insert(parent, "end", text="",
            values=(
                lig.get("nom", ""),
                lig.get("person_id", ""),
                lig.get("lien", ""),
                lig.get("event_code", ""),
                lig.get("date", ""),
                lig.get("note", ""),
            ),
            tags=(
                lig.get("source", "auto"),
                f"pid_{lig.get('person_id', '')}",
                f"relid_{lig.get('relation_id', '')}",
            ))

    # ======================================================================
    #  ACTIONS TOOLBAR
    # ======================================================================

    def _ajouter_relation(self):
        if not self.person_id: return
        dlg = _DialogRelation(self, self.db, self.person_id)
        self.wait_window(dlg)
        if dlg.saved: self._recalculer()

    def _modifier_relation(self):
        rel_id, _ = self._get_selection_ids()
        if rel_id is None:
            messagebox.showwarning("Attention",
                "Selectionnez une relation manuelle a modifier.", parent=self)
            return
        dlg = _DialogRelation(self, self.db, self.person_id, relation_id=rel_id)
        self.wait_window(dlg)
        if dlg.saved: self._recalculer()

    def _supprimer_relation(self):
        rel_id, _ = self._get_selection_ids()
        if rel_id is None:
            messagebox.showwarning("Attention",
                "Selectionnez une relation manuelle a supprimer.", parent=self)
            return
        if not messagebox.askyesno("Confirmation", "Supprimer cette relation ?", parent=self):
            return
        try:
            self.db.execute_update("DELETE FROM person_relations WHERE id = ?", (rel_id,))
            self._recalculer()
        except Exception as e:
            messagebox.showerror("Erreur", str(e), parent=self)

    def _on_double_click(self, event):
        sel = self.tree.selection()
        if not sel: return
        tags = self.tree.item(sel[0], "tags")
        pid = None
        for t in tags:
            if t.startswith("pid_"):
                try: pid = int(t[4:])
                except ValueError: pass
        if pid:
            # A brancher sur FenetreEditionIndividu
            messagebox.showinfo("Personne",
                f"Ouvrir fiche personne ID={pid}", parent=self)

    def _get_selection_ids(self):
        sel = self.tree.selection()
        if not sel: return None, None
        tags = self.tree.item(sel[0], "tags")
        rel_id = pid = None
        for t in tags:
            if t.startswith("relid_"):
                try:
                    v = int(t[6:])
                    rel_id = v if v else None
                except ValueError: pass
            if t.startswith("pid_"):
                try: pid = int(t[4:])
                except ValueError: pass
        return rel_id, pid


# ==============================================================================
#  DIALOG RELATION MANUELLE
# ==============================================================================

class _DialogRelation(tk.Toplevel):

    def __init__(self, parent, db, person_id: int, relation_id=None):
        super().__init__(parent)
        self.db = db; self.person_id = person_id
        self.relation_id = relation_id; self.saved = False
        self.title("Relation manuelle")
        self.geometry("480x280"); self.resizable(False, False)
        self.transient(parent); self.grab_set()
        self._data = {}
        if relation_id: self._charger(relation_id)
        self._build(); self._prefill()

    def _charger(self, rel_id):
        try:
            rows = self.db.execute_query_list(
                "SELECT related_person_id, type_lien, note FROM person_relations WHERE id=?",
                (rel_id,))
            if rows:
                self._data = {"related_person_id": rows[0][0],
                              "type_lien": rows[0][1], "note": rows[0][2] or ""}
        except Exception as e:
            print(f"[_DialogRelation] {e}")

    def _build(self):
        frm = ttk.Frame(self, padding=16)
        frm.pack(fill="both", expand=True)
        frm.columnconfigure(1, weight=1)

        ttk.Label(frm, text="Personne liee :").grid(row=0, column=0, sticky="e", padx=(0,8), pady=6)
        self.var_search = tk.StringVar()
        ttk.Entry(frm, textvariable=self.var_search, width=30).grid(row=0, column=1, sticky="ew", pady=6)
        ttk.Button(frm, text="Chercher", command=self._chercher_personne).grid(row=0, column=2, padx=(6,0), pady=6)

        self._lbl_result = ttk.Label(frm, text="", foreground="gray", font=("Arial", 9, "italic"))
        self._lbl_result.grid(row=1, column=1, columnspan=2, sticky="w")
        self._selected_pid = self._data.get("related_person_id")

        ttk.Label(frm, text="Type de lien :").grid(row=2, column=0, sticky="e", padx=(0,8), pady=6)
        self.var_lien = tk.StringVar(value=self._data.get("type_lien", TYPES_LIEN[0]))
        ttk.Combobox(frm, textvariable=self.var_lien, values=TYPES_LIEN, state="readonly", width=20).grid(row=2, column=1, sticky="w", pady=6)

        ttk.Label(frm, text="Note :").grid(row=3, column=0, sticky="ne", padx=(0,8), pady=6)
        self.var_note = tk.StringVar(value=self._data.get("note", ""))
        ttk.Entry(frm, textvariable=self.var_note, width=40).grid(row=3, column=1, columnspan=2, sticky="ew", pady=6)

        btn_frm = ttk.Frame(frm)
        btn_frm.grid(row=4, column=0, columnspan=3, sticky="e", pady=(16,0))
        ttk.Button(btn_frm, text="Annuler",    command=self.destroy).pack(side="left", padx=4)
        ttk.Button(btn_frm, text="Enregistrer", command=self._enregistrer).pack(side="left", padx=4)

    def _prefill(self):
        if self._selected_pid:
            try:
                rows = self.db.execute_query_list(
                    "SELECT first_name, last_name FROM persons WHERE id=?", (self._selected_pid,))
                if rows:
                    self._lbl_result.config(
                        text=f"ok {rows[0][0]} {rows[0][1]} (#{self._selected_pid})",
                        foreground="green")
            except Exception: pass

    def _chercher_personne(self):
        terme = self.var_search.get().strip()
        if not terme: return
        like = f"%{terme}%"
        try:
            rows = self.db.execute_query_list(
                "SELECT id, first_name, last_name FROM persons "
                "WHERE first_name LIKE ? OR last_name LIKE ? "
                "ORDER BY last_name, first_name LIMIT 50", (like, like))
        except Exception as e:
            messagebox.showerror("Erreur", str(e), parent=self); return
        if not rows:
            self._lbl_result.config(text="Aucun resultat.", foreground="gray"); return
        if len(rows) == 1:
            self._selected_pid = rows[0][0]
            self._lbl_result.config(
                text=f"ok {rows[0][1]} {rows[0][2]} (#{rows[0][0]})", foreground="green"); return
        self._ouvrir_liste_choix(rows)

    def _ouvrir_liste_choix(self, rows):
        dlg = tk.Toplevel(self); dlg.title("Choisir une personne")
        dlg.geometry("360x300"); dlg.transient(self); dlg.grab_set()
        lb = tk.Listbox(dlg, font=("Arial", 10))
        lb.pack(fill="both", expand=True, padx=8, pady=8)
        for pid, fn, ln in rows:
            lb.insert(tk.END, f"{fn} {ln}  (#{pid})")
        def choisir():
            sel = lb.curselection()
            if not sel: return
            pid, fn, ln = rows[sel[0]]
            self._selected_pid = pid
            self._lbl_result.config(text=f"ok {fn} {ln} (#{pid})", foreground="green")
            dlg.destroy()
        ttk.Button(dlg, text="Choisir", command=choisir).pack(pady=4)
        dlg.wait_window()

    def _enregistrer(self):
        if not self._selected_pid:
            messagebox.showwarning("Attention", "Veuillez selectionner une personne.", parent=self); return
        lien = self.var_lien.get(); note = self.var_note.get().strip() or None
        try:
            if self.relation_id:
                self.db.execute_update(
                    "UPDATE person_relations SET related_person_id=?, type_lien=?, note=? WHERE id=?",
                    (self._selected_pid, lien, note, self.relation_id))
            else:
                self.db.execute_update(
                    "INSERT INTO person_relations (person_id, related_person_id, type_lien, note) VALUES (?,?,?,?)",
                    (self.person_id, self._selected_pid, lien, note))
            self.saved = True; self.destroy()
        except Exception as e:
            messagebox.showerror("Erreur", str(e), parent=self)


# ==============================================================================
#  TABLES A AJOUTER DANS DB.init_db()
# ==============================================================================
#
#   CREATE TABLE IF NOT EXISTS person_relations (
#       id INTEGER PRIMARY KEY AUTOINCREMENT,
#       person_id INTEGER NOT NULL REFERENCES persons(id),
#       related_person_id INTEGER NOT NULL REFERENCES persons(id),
#       type_lien TEXT NOT NULL,
#       note TEXT,
#       UNIQUE(person_id, related_person_id, type_lien)
#   );
#
#   CREATE TABLE IF NOT EXISTS witnesses (
#       id INTEGER PRIMARY KEY AUTOINCREMENT,
#       event_id INTEGER NOT NULL REFERENCES events(id),
#       witness_person_id INTEGER NOT NULL REFERENCES persons(id),
#       role TEXT, note TEXT,
#       UNIQUE(event_id, witness_person_id)
#   );
#
#   CREATE TABLE IF NOT EXISTS relations_cache (
#       id INTEGER PRIMARY KEY AUTOINCREMENT,
#       person_id INTEGER NOT NULL REFERENCES persons(id),
#       categorie TEXT NOT NULL,
#       related_person_id INTEGER NOT NULL REFERENCES persons(id),
#       type_lien TEXT, event_code TEXT, date TEXT, note TEXT,
#       source TEXT DEFAULT 'auto',
#       relation_id INTEGER,
#       parent_person_id INTEGER REFERENCES persons(id)
#   );
#   CREATE INDEX IF NOT EXISTS idx_relations_cache_person ON relations_cache(person_id);
#
# ==============================================================================
#  INTEGRATION classFenetreEditionIndividu2.py
# ==============================================================================
#
#   from .classOngletRelations import OngletRelations
#
#   self.onglet_relations = OngletRelations(self.notebook, self.db,
#                                           person_id=self.person_id)
#   self.notebook.add(self.onglet_relations, text="Relations")
#
#   Pour recharger : self.onglet_relations.charger(new_person_id)
#


# ==============================================================================
#  TEST STANDALONE
# ==============================================================================
if __name__ == "__main__":

    class FakeDB:
        def execute_query_list(self, q, params=()):
            if "relations_cache" in q and "COUNT" in q: return [(0,)]
            if "relations_cache" in q: return []
            if "witnesses" in q: return []
            if "person_relations" in q: return []
            # Parents personne 1
            if "family_children fc" in q and "families f" in q and params == (1,):
                return [(10, 20)]
            # Fratrie personne 1
            if "fc1.child_id = ?" in q and params == (1, 1):
                return [(2, "Pierre", "DUPONT", "1985-03-10"),
                        (3, "Anne",   "DUPONT", "1990-07-22")]
            # Oncles/tantes : freres du pere (10)
            if "fc1.child_id = ?" in q and params == (10, 10):
                return [(30, "Jean",   "MARTIN", "1950-01-01"),
                        (31, "Louise", "MARTIN", "1953-06-15")]
            # Oncles/tantes : freres de la mere (20)
            if "fc1.child_id = ?" in q and params == (20, 20):
                return [(32, "Henri", "DUPONT", "1948-03-22")]
            # Enfants des oncles/tantes (cousins)
            if "father_id = ? OR f.mother_id = ?" in q:
                ot_id = params[0]
                return [(400 + ot_id, "Cousin", f"de_{ot_id}", "1975-01-01")]
            return []

        def execute_update(self, q, params=()):
            print(f"  DB WRITE {str(params)[:60]}")
            return 1

    root = tk.Tk()
    root.title("Test OngletRelations v2 - avec cousins hierarchiques")
    root.geometry("950x560")
    nb = ttk.Notebook(root)
    nb.pack(fill="both", expand=True)
    onglet = OngletRelations(nb, FakeDB(), person_id=1)
    nb.add(onglet, text="Relations")
    root.mainloop()
