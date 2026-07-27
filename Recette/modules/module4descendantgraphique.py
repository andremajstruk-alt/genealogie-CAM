import tkinter as tk
from tkinter import ttk
import sqlite3


class CanvasDescendants(ttk.Frame):
    def __init__(self, parent, db_name):
        super().__init__(parent)
        self.db_name = db_name
        self.canvas = tk.Canvas(self, bg="white")
        self.canvas.pack(fill="both", expand=True)

    def afficher_arbre(self, person_id):
        # print(f"arbre graphic descendant id= {person_id}")
        self.canvas.delete("all")
        conn = sqlite3.connect(self.db_name.path)
        self._dessiner_descendants(conn, person_id, x=400, y=50, level=0)
        conn.close()

    def _dessiner_descendants(self, conn, person_id, x, y, level):
        cursor = conn.cursor()
        cursor.execute("SELECT id, first_name, last_name FROM persons WHERE id=?", (person_id,))
        person = cursor.fetchone()
        if not person:
            return
        pid, fn, ln = person
        nom = f"{fn} {ln}"

        box_width, box_height = 120, 30
        self.canvas.create_rectangle(x - box_width//2, y - box_height//2,
                                     x + box_width//2, y + box_height//2,
                                     fill="lightgreen")
        self.canvas.create_text(x, y, text=nom)

        # Récupérer familles où il est parent
        cursor.execute("SELECT id FROM families WHERE father_id=? OR mother_id=?", (pid, pid))
        families = cursor.fetchall()

        if families:
            next_y = y + 80
            children_x_positions = []
            all_children = []
            for (fam_id,) in families:
                cursor.execute("SELECT child_id FROM family_children WHERE family_id=?", (fam_id,))
                enfants = cursor.fetchall()
                for (child_id,) in enfants:
                    all_children.append(child_id)

            # Positionner les enfants horizontalement
            start_x = x - (len(all_children) - 1) * 150 // 2
            for i, child_id in enumerate(all_children):
                child_x = start_x + i * 150
                children_x_positions.append(child_x)
                self.canvas.create_line(x, y + box_height//2, child_x, next_y - box_height//2)
                self._dessiner_descendants(conn, child_id, child_x, next_y, level + 1)

