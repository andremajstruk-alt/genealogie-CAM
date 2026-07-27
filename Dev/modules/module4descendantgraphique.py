import tkinter as tk
from tkinter import ttk
import sqlite3


class CanvasDescendants(ttk.Frame):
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
        self._dessiner_descendants(conn, person_id, x=start_x, y=start_y, level=0, size_cache=size_cache)
        conn.close()

    def _compute_subtree_size(self, conn, person_id, cache):
        """
        Retourne un entier >= 1 représentant la "largeur" du sous-arbre :
        - si la personne n'a pas d'enfants => 1 (feuille)
        - sinon => somme des tailles des sous-arbres enfants
        Utilise cache pour éviter les recomputations.
        """
        if person_id in cache:
            return cache[person_id]

        cursor = conn.cursor()
        cursor.execute("SELECT id FROM families WHERE father_id=? OR mother_id=?", (person_id, person_id))
        families = cursor.fetchall()
        children = []
        for (fam_id,) in families:
            cursor.execute("SELECT child_id FROM family_children WHERE family_id=?", (fam_id,))
            enfants = cursor.fetchall()
            for (child_id,) in enfants:
                children.append(child_id)

        if not children:
            cache[person_id] = 1
            return 1

        total = 0
        for c in children:
            total += self._compute_subtree_size(conn, c, cache)
        cache[person_id] = total if total > 0 else 1
        return cache[person_id]

    def _dessiner_descendants(self, conn, person_id, x, y, level, size_cache):
        cursor = conn.cursor()
        cursor.execute("SELECT id, first_name, last_name, gender FROM persons WHERE id=?", (person_id,))
        person = cursor.fetchone()
        if not person:
            return
        pid, fn, ln, gender = person
        nom = f"{fn} {ln}".strip()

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

        box_width, box_height = 120, 30
        # rectangle et texte
        self.canvas.create_rectangle(int(x - box_width//2), int(y - box_height//2),
                                     int(x + box_width//2), int(y + box_height//2),
                                     fill=fill, outline="black")
        self.canvas.create_text(int(x), int(y), text=nom)

        # Récupérer enfants (tous les enfants de toutes les familles)
        cursor.execute("SELECT id FROM families WHERE father_id=? OR mother_id=?", (pid, pid))
        families = cursor.fetchall()
        all_children = []
        for (fam_id,) in families:
            cursor.execute("SELECT child_id FROM family_children WHERE family_id=?", (fam_id,))
            enfants = cursor.fetchall()
            for (child_id,) in enfants:
                all_children.append(child_id)

        if not all_children:
            return

        # calculer taille de chaque sous-arbre (nombre d'unités)
        child_sizes = []
        for child in all_children:
            size = self._compute_subtree_size(conn, child, size_cache)
            child_sizes.append(size)

        total_units = sum(child_sizes)
        # espacement horizontal minimum entre centres d'enfants
        h_spacing = max(140, box_width + 40)
        # largeur totale en pixels = (total_units - 1) * h_spacing   en traitant chaque unité comme h_spacing
        # mais nous devons centrer l'ensemble au point x
        total_width = (total_units - 1) * h_spacing if total_units > 1 else 0
        start_x = x - total_width / 2.0

        # positionner chaque enfant : son bloc occupe child_size * h_spacing
        accum = 0
        next_y = y + 80
        for size, child_id in zip(child_sizes, all_children):
            # centre du bloc de ce child = start_x + (accum + (size-1)/2) * h_spacing
            center_offset_units = accum + (size - 1) / 2.0
            child_x = start_x + center_offset_units * h_spacing
            # tracer la ligne parent->enfant
            self.canvas.create_line(int(x), int(y + box_height//2), int(child_x), int(next_y - box_height//2))
            # récursion
            self._dessiner_descendants(conn, child_id, child_x, next_y, level + 1, size_cache)
            # avancer l'accumulateur
            accum += size

