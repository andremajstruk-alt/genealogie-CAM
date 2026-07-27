import tkinter as tk
from tkinter import ttk
import sqlite3

class CanvasAscendants(ttk.Frame):
    def __init__(self, parent, db_name):
        super().__init__(parent)
        self.db_name = db_name

        # état : parents au dessus (True) ou en dessous (False)
        self.parents_above = True

        # translation horizontale appliquée au dessin (en pixels)
        self._translate_x = 0

        # dernier id affiché (pour redessiner après toggle/translate)
        self._last_person_id = None

        # barre d'outils
        toolbar = ttk.Frame(self)
        toolbar.pack(side="top", fill="x", padx=4, pady=4)

        # bouton inversion direction
        self.btn_toggle_direction = ttk.Button(toolbar, text="Parents au‑dessus", command=self._toggle_direction)
        self.btn_toggle_direction.pack(side="left", padx=2)

        # boutons translation
        self.btn_move_left = ttk.Button(toolbar, text="◀", width=3, command=lambda: self._translate(-30))
        self.btn_move_left.pack(side="left", padx=2)
        self.btn_move_right = ttk.Button(toolbar, text="▶", width=3, command=lambda: self._translate(30))
        self.btn_move_right.pack(side="left", padx=2)

        # Canvas pour le dessin
        self.canvas = tk.Canvas(self, bg="white")
        self.canvas.pack(fill="both", expand=True)

    def _toggle_direction(self):
        # suppression explicite des éléments précédents puis redraw propre
        self.parents_above = not self.parents_above
        self.btn_toggle_direction.config(text="Parents au‑dessus" if self.parents_above else "Parents en‑dessous")
        if self._last_person_id is not None:
            # effacer avant redessiner pour garantir aucune ligne résiduelle
            self.canvas.delete("all")
            self.afficher_arbre(self._last_person_id)

    def _translate(self, dx: int):
        """Translate le dessin de dx pixels (positif = droite). Redessine proprement."""
        # mettre à jour le décalage logique
        self._translate_x += dx
        # redessiner complètement pour éviter lignes résiduelles / artefacts
        if self._last_person_id is not None:
            # effacer d'abord
            self.canvas.delete("all")
            self.afficher_arbre(self._last_person_id)

    def afficher_arbre(self, person_id):
        self.canvas.delete("all")  # Nettoyer avant redessiner
        self._last_person_id = person_id
        conn = sqlite3.connect(self.db_name.path)
        size_cache = {}
        # position de départ calculée depuis la largeur du canvas + translation
        cw = self.canvas.winfo_width() or 1200
        ch = self.canvas.winfo_height() or 800
        start_x = cw // 2 + self._translate_x
        # si parents au-dessus, commencer plus bas ; sinon plus haut
        start_y = int(ch * 0.85) if self.parents_above else int(ch * 0.25)
        self._dessiner_ascendants(conn, person_id, x=start_x, y=start_y, level=0, size_cache=size_cache)
        conn.close()

    def _compute_ancestor_subtree_size(self, conn, person_id, cache):
        """
        Taille du sous-arbre d'ascendants (unités).
        Feuille (pas de parents connus) -> 1.
        Sinon -> somme des tailles des parents.
        """
        if person_id in cache:
            return cache[person_id]

        cursor = conn.cursor()
        cursor.execute("SELECT family_id FROM family_children WHERE child_id=?", (person_id,))
        fam = cursor.fetchone()
        parents = []
        if fam:
            fam_id = fam[0]
            cursor.execute("SELECT father_id, mother_id FROM families WHERE id=?", (fam_id,))
            row = cursor.fetchone()
            if row:
                father_id, mother_id = row
                if father_id:
                    parents.append(father_id)
                if mother_id:
                    parents.append(mother_id)

        if not parents:
            cache[person_id] = 1
            return 1

        total = 0
        for p in parents:
            total += self._compute_ancestor_subtree_size(conn, p, cache)
        cache[person_id] = total if total > 0 else 1
        return cache[person_id]

    def _dessiner_ascendants(self, conn, person_id, x, y, level, size_cache):
        """Dessine la personne et remonte vers ses parents (option parents au-dessus ou en-dessous)."""
        cursor = conn.cursor()
        cursor.execute("SELECT id, first_name, last_name, gender FROM persons WHERE id=?", (person_id,))
        person = cursor.fetchone()
        if not person:
            return
        pid, fn, ln, gender = person
        nom = f"{fn or ''} {ln or ''}".strip()

        # choix couleur selon genre
        if isinstance(gender, str):
            g = gender.upper()
        else:
            g = ""
        if g == "F":
            fill = "lightpink"
        elif g == "M":
            fill = "lightblue"
        else:
            fill = "#E8E8E8"  # neutre

        # Dessiner un rectangle + texte
        box_width, box_height = 120, 30
        self.canvas.create_rectangle(int(x - box_width//2), int(y - box_height//2),
                                     int(x + box_width//2), int(y + box_height//2),
                                     fill=fill, outline="black")
        self.canvas.create_text(int(x), int(y), text=nom)

        # Récupérer parents (au plus une famille liée comme enfant)
        cursor.execute("SELECT family_id FROM family_children WHERE child_id=?", (pid,))
        fam = cursor.fetchone()
        parents = []
        if fam:
            fam_id = fam[0]
            cursor.execute("SELECT father_id, mother_id FROM families WHERE id=?", (fam_id,))
            row = cursor.fetchone()
            if row:
                father_id, mother_id = row
                # garder l'ordre (father, mother) si existants
                if father_id:
                    parents.append(father_id)
                if mother_id:
                    parents.append(mother_id)

        if not parents:
            return

        # Calculer tailles, espacement horizontal
        parent_sizes = [self._compute_ancestor_subtree_size(conn, p, size_cache) for p in parents]
        total_units = sum(parent_sizes)
        h_spacing = max(100, box_width + 10)
        total_width = (total_units - 1) * h_spacing if total_units > 1 else 0
        start_x = x - total_width / 2.0

        # vertical spacing selon option
        vert_spacing = 80
        if self.parents_above:
            parent_y = y - vert_spacing
            line_start_y = parent_y + box_height//2
            line_end_y = y - box_height//2
            print(f"Parents au-dessus :{parent_y} , {line_start_y} , {line_end_y}")
        else:
            parent_y = y +  vert_spacing
            line_end_y = y  + (box_height //2)
            line_start_y = parent_y - box_height//2

        accum = 0.0
        for size, parent_id in zip(parent_sizes, parents):
            center_offset_units = accum + (size - 1) / 2.0
            parent_x = start_x + center_offset_units * h_spacing

            # tracer ligne parent <-> enfant
            self.canvas.create_line(int(parent_x), int(line_start_y), int(x), int(line_end_y))

            # récursion
            self._dessiner_ascendants(conn, parent_id, parent_x, parent_y, level + 1, size_cache)

            accum += size

