import tkinter as tk
from tkinter import ttk
import sqlite3

class OngletAscendants(ttk.Frame):
    def __init__(self, parent, db_name):
        super().__init__(parent)
        self.db_name = db_name
        self.tree = ttk.Treeview(self, columns=("Generation",), show="tree headings")
        self.tree.heading("#0", text="Individu")
        self.tree.heading("Generation", text="Génération")
        self.tree.column("#0",anchor="w")
        self.tree.column("Generation", width=100, anchor="center",stretch=False)
        self.tree.pack(fill="both", expand=True)

    def afficher_arbre(self, person_id, generation=0, parent_node=""):
        # ===== NETTOYER SEULEMENT AU PREMIER APPEL =====
        if generation == 0:
            # Effacer tous les éléments du Treeview
            for item in self.tree.get_children():
                self.tree.delete(item)
    # ================================================
        """Affiche les ascendants sous forme de liste indentée"""
        conn = sqlite3.connect(self.db_name.path)
        cursor = conn.cursor()
        print(f"dans onglet ascendant/afficher arbre id= {person_id}")
        # Récupérer individu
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


        # Ajouter l’individu dans l’arbre
        # if parent_node == "":
        #    node = self.tree.insert("", "end", text=f"Génération {generation}", values=(nom,))
        # else:
        #    node = self.tree.insert(parent_node, "end", text=f"Génération {generation}", values=(nom,))

        # Récupérer les parents
        cursor.execute("""
            SELECT family_id FROM family_children WHERE child_id=?
        """, (pid,))
        fam_child = cursor.fetchone()
        if fam_child:
            fam_id = fam_child[0]
            cursor.execute("SELECT father_id, mother_id FROM families WHERE id=?", (fam_id,))
            parents = cursor.fetchone()
            if parents:
                father_id, mother_id = parents
                if father_id:
                    self.afficher_arbre(father_id, generation+1, node)
                if mother_id:
                    self.afficher_arbre(mother_id, generation+1, node)

        conn.close()

