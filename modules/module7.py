import sqlite3
import tkinter as tk
from tkinter import ttk
DB_NAME = "C:\PERSO\genealogie\CAM\modules\genealogie.db"

class GroupeFamilial(ttk.Frame):
    def __init__(self, parent, db_name="C:\PERSO\genealogie\CAM\modules\genealogie.db"):
        super().__init__(parent)
        self.db_name = db_name
        self.current_person_id = None
        self.children_ids = []
        self.child_index = 0

        # --- Tableau
        self.colonnes = ("Rôle", "Nom", "Prénom", "Naissance", "Décès")
        self.tree = ttk.Treeview(self, columns=self.colonnes, show="headings", height=10)
        for col in self.colonnes:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=150)
        self.tree.pack(fill="both", expand=True)

        # --- Boutons navigation
        btn_frame = ttk.Frame(self)
        btn_frame.pack(fill="x", pady=5)

        self.btn_pere = ttk.Button(btn_frame, text="Père", command=self.go_father)
        self.btn_mere = ttk.Button(btn_frame, text="Mère", command=self.go_mother)
        self.btn_epoux = ttk.Button(btn_frame, text="Époux/Épouse", command=self.go_spouse)
        self.btn_enfant = ttk.Button(btn_frame, text="Enfant suivant", command=self.go_child)

        self.btn_pere.pack(side="left", padx=5)
        self.btn_mere.pack(side="left", padx=5)
        self.btn_epoux.pack(side="left", padx=5)
        self.btn_enfant.pack(side="left", padx=5)

    def get_person(self, cursor, person_id):
        """Récupère une personne par ID"""
        cursor.execute("PRAGMA database_list;")
        print("📂 Base utilisée :", cursor.fetchall())

        cursor.execute("PRAGMA table_info(persons);")
        print("📑 Colonnes de persons :", cursor.fetchall())

        cursor.execute("SELECT id, last_name, first_name, birth_date, death_date FROM persons WHERE id=?", (person_id,))
        return cursor.fetchone()

    def afficher_famille(self, person_id):
        """Affiche le groupe familial de la personne sélectionnée"""
        self.current_person_id = person_id
        self.children_ids = []
        self.child_index = 0

        conn = sqlite3.connect(self.db_name)
        cur = conn.cursor()

        # Nettoyer affichage
        self.tree.delete(*self.tree.get_children())

        # Personne principale
        person = self.get_person(cur, person_id)
        if not person:
            self.tree.insert("", "end", values=("Personne", "Inconnue", "", "", ""))
            conn.close()
            return

        pid, last, first, birth, death = person
        self.tree.insert("", "end", values=("Personne", last, first, birth or "", death or ""))

        # Famille
        cur.execute("SELECT id, father_id, mother_id FROM families WHERE father_id=? OR mother_id=?", (pid, pid))
        fam = cur.fetchone()

        self.father_id, self.mother_id, self.spouse_id = None, None, None

        if fam:
            fam_id, father_id, mother_id = fam
            self.father_id = father_id
            self.mother_id = mother_id

            # Père
            if father_id:
                p = self.get_person(cur, father_id)
                if p: self.tree.insert("", "end", values=("Père", p[1], p[2], p[3] or "", p[4] or ""))

            # Mère
            if mother_id:
                m = self.get_person(cur, mother_id)
                if m: self.tree.insert("", "end", values=("Mère", m[1], m[2], m[3] or "", m[4] or ""))

            # Conjoint
            if pid == father_id and mother_id:
                self.spouse_id = mother_id
                spouse = self.get_person(cur, mother_id)
                if spouse: self.tree.insert("", "end", values=("Épouse", spouse[1], spouse[2], spouse[3] or "", spouse[4] or ""))
            elif pid == mother_id and father_id:
                self.spouse_id = father_id
                spouse = self.get_person(cur, father_id)
                if spouse: self.tree.insert("", "end", values=("Époux", spouse[1], spouse[2], spouse[3] or "", spouse[4] or ""))

            # Enfants
            cur.execute("SELECT child_id FROM family_children WHERE family_id=?", (fam_id,))
            enfants = cur.fetchall()
            for (cid,) in enfants:
                c = self.get_person(cur, cid)
                if c:
                    self.tree.insert("", "end", values=("Enfant", c[1], c[2], c[3] or "", c[4] or ""))
                    self.children_ids.append(cid)

        conn.close()

    # --- Navigation
    def go_father(self):
        if self.father_id:
            self.afficher_famille(self.father_id)

    def go_mother(self):
        if self.mother_id:
            self.afficher_famille(self.mother_id)

    def go_spouse(self):
        if self.spouse_id:
            self.afficher_famille(self.spouse_id)

    def go_child(self):
        if self.children_ids:
            cid = self.children_ids[self.child_index]
            self.afficher_famille(cid)
            # Tourne en boucle sur les enfants
            self.child_index = (self.child_index + 1) % len(self.children_ids)

