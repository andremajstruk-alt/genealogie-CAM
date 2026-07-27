import tkinter as tk
from tkinter import ttk
import sqlite3

class OngletDescendants(ttk.Frame):        #ttk.frame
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
        nom = f"{fn} {ln}"

        if parent_node == "":
            node = self.tree.insert("", "end", text=f"Génération {generation}", values=(nom,))
        else:
            node = self.tree.insert(parent_node, "end", text=f"Génération {generation}", values=(nom,))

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

