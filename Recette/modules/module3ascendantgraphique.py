import tkinter as tk
from tkinter import ttk
import sqlite3

class CanvasAscendants(ttk.Frame):
    def __init__(self, parent, db_name):
        super().__init__(parent)
        self.db_name = db_name
        self.canvas = tk.Canvas(self, bg="white")
        self.canvas.pack(fill="both", expand=True)

    def afficher_arbre(self, person_id):
        self.canvas.delete("all")  # Nettoyer avant redessiner
        conn = sqlite3.connect(self.db_name.path)
        self._dessiner_ascendants(conn, person_id, x=400, y=50, level=0)
        conn.close()

    def _dessiner_ascendants(self, conn, person_id, x, y, level):
        """Dessine la personne et remonte vers ses parents"""
        cursor = conn.cursor()
        cursor.execute("SELECT id, first_name, last_name FROM persons WHERE id=?", (person_id,))
        person = cursor.fetchone()
        if not person:
            return
        pid, fn, ln = person
        nom = f"{fn} {ln}"

        # Dessiner un rectangle + texte
        box_width, box_height = 120, 30
        self.canvas.create_rectangle(x - box_width//2, y - box_height//2,
                                     x + box_width//2, y + box_height//2,
                                     fill="lightblue")
        self.canvas.create_text(x, y, text=nom)

        # Récupérer parents
        cursor.execute("SELECT family_id FROM family_children WHERE child_id=?", (pid,))
        fam = cursor.fetchone()
        if fam:
            fam_id = fam[0]
            cursor.execute("SELECT father_id, mother_id FROM families WHERE id=?", (fam_id,))
            parents = cursor.fetchone()
            if parents:
                father_id, mother_id = parents
                next_y = y + 80
                # On décale les parents horizontalement
                if father_id:
                    father_x = x - 150
                    self.canvas.create_line(x, y + box_height//2, father_x, next_y - box_height//2)
                    self._dessiner_ascendants(conn, father_id, father_x, next_y, level + 1)
                if mother_id:
                    mother_x = x + 150
                    self.canvas.create_line(x, y + box_height//2, mother_x, next_y - box_height//2)
                    self._dessiner_ascendants(conn, mother_id, mother_x, next_y, level + 1)

