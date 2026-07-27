import tkinter as tk
from tkinter import ttk
import sqlite3

class OngletAscendants(ttk.Frame):
    def __init__(self, parent, db_name):
        super().__init__(parent)
        self.db_name = db_name
        self.tree = ttk.Treeview(self, columns=("Nom"), show="tree headings")
        self.tree.heading("#0", text="Génération")
        self.tree.heading("Nom", text="Individu")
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
        nom = f"{fn} {ln}"

        # Ajouter l’individu dans l’arbre
        if parent_node == "":
            node = self.tree.insert("", "end", text=f"Génération {generation}", values=(nom,))
        else:
            node = self.tree.insert(parent_node, "end", text=f"Génération {generation}", values=(nom,))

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

