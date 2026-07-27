import tkinter as tk
from tkinter import ttk
import sqlite3

class OngletDescendants(ttk.Frame):        #ttk.frame
    def __init__(self, parent, db_name):
        super().__init__(parent)
        self.db_name = db_name
        # utiliser la colonne #0 (tree) pour afficher le nom -> indentation automatique
        # et une colonne "Génération" pour afficher le niveau
        self.tree = ttk.Treeview(self, columns=("Generation",), show="tree headings")
        self.tree.heading("#0", text="Individu")
        self.tree.heading("Generation", text="Génération")
        # config visuelle
        self.tree.column("#0", anchor="w")
        self.tree.column("Generation", width=100, anchor="center", stretch=False)
        self.tree.pack(fill="both", expand=True)

    def afficher_arbre(self, person_id, generation=0, parent_node=""):
        # ===== NETTOYER SEULEMENT AU PREMIER APPEL =====
        if generation == 0:
            # Effacer tous les éléments du Treeview
            for item in self.tree.get_children():
                self.tree.delete(item)
        # ================================================
        """Affiche les descendants sous forme de liste indentée"""
        conn = sqlite3.connect(self.db_name.path)
        cursor = conn.cursor()
        print(f"dans descendant/afficher arbre id = {person_id}")
        # Individu
        cursor.execute("SELECT id, first_name, last_name FROM persons WHERE id=?", (person_id,))
        person = cursor.fetchone()
        if not person:
            conn.close()
            return
        pid, fn, ln = person
        nom = f"{fn} {ln}".strip()

        # --- chercher un conjoint (premier trouvé) pour l'afficher entre parenthèses ---
        spouse_name = ""
        try:
            cursor.execute(
                "SELECT father_id, mother_id FROM families WHERE father_id=? OR mother_id=?",
                (pid, pid)
            )
            fam_rows = cursor.fetchall()
            spouse_id = None
            for father_id, mother_id in fam_rows:
                if father_id == pid and mother_id:
                    spouse_id = mother_id
                    break
                if mother_id == pid and father_id:
                    spouse_id = father_id
                    break
            if spouse_id:
                cursor.execute("SELECT first_name, last_name FROM persons WHERE id=?", (spouse_id,))
                s = cursor.fetchone()
                if s:
                    sfn, sln = s
                    spouse_name = f"{sfn or ''} {sln or ''}".strip()
        except Exception:
            # ne pas bloquer l'affichage si requête spouse échoue
            spouse_name = ""

        display_name = nom
        if spouse_name:
            display_name = f"{nom} ({spouse_name})"

        # insérer le nom (avec éventuel conjoint) dans la colonne tree (#0) pour hériter de l'indentation
        if parent_node == "":
            node = self.tree.insert("", "end", text=display_name, values=(f"Génération {generation}",))
        else:
            node = self.tree.insert(parent_node, "end", text=display_name, values=(f"Génération {generation}",))

        # Récupérer les familles où il est parent
        cursor.execute("""
            SELECT id FROM families WHERE father_id=? OR mother_id=?
        """, (pid, pid))
        families = cursor.fetchall()
        for (fam_id,) in families:
            cursor.execute("SELECT child_id FROM family_children WHERE family_id=?", (fam_id,))
            enfants = cursor.fetchall()
            for (child_id,) in enfants:
                self.afficher_arbre(child_id, generation+1, node)

        conn.close()

