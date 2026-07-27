import tkinter as tk
from tkinter import ttk
import sqlite3

DB_NAME = "C:\PERSO\genealogie\CAM\modules\genealogie.db"
fam_ids=[]
class GroupeFamilial(ttk.Frame):
    def __init__(self, parent, db_name=DB_NAME):
        super().__init__(parent)
        self.db_name = db_name

        # Création du treeview
        colonnes = ("Rôle", "Nom", "Naissance", "Décès")
        self.tree = ttk.Treeview(self, columns=colonnes, show="headings")
        for col in colonnes:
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

    def afficher_famille(self, person_id):
        """Affiche la famille d'un individu donné"""
        global fam_ids
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        self.tree.delete(*self.tree.get_children())  # reset

        # --- 1. Personne de départ ---
        cursor.execute("""
            SELECT id, first_name, last_name, birth_date, death_date, gender
            FROM persons WHERE id=?;
        """, (person_id,))
        person = cursor.fetchone()
        if not person:
            conn.close()
            return
        fam_ids.append(person_id)

        pid, fn, ln, birth, death, gender = person
        self.tree.insert("", "end", values=("Individu", f"{fn} {ln}", birth or "", death or ""))

        # --- 2. Époux/épouse ---
        cursor.execute("""
            SELECT id, father_id, mother_id 
            FROM families 
            WHERE father_id=? OR mother_id=?;
        """, (pid, pid))
        families_as_parent = cursor.fetchall()

        spouse_ids = []
        for fam_id, father_id, mother_id in families_as_parent:
            if father_id == pid and mother_id:
                spouse_ids.append(mother_id)
            elif mother_id == pid and father_id:
                spouse_ids.append(father_id)

        for sid in spouse_ids:
            cursor.execute("SELECT first_name, last_name, birth_date, death_date FROM persons WHERE id=?", (sid,))
            spouse = cursor.fetchone()
            if spouse:
                fn, ln, birth, death = spouse
                print(spouse_ids)
                self.tree.insert("", "end", values=("Époux/Épouse", f"{fn} {ln}", birth or "", death or ""))
        fam_ids.append(sid)
        # --- 3. Parents (famille où il est enfant) ---
        cursor.execute("SELECT family_id FROM family_children WHERE child_id=?", (pid,))
        fam_child = cursor.fetchone()
        if fam_child:
            fam_id = fam_child[0]
            cursor.execute("SELECT father_id, mother_id FROM families WHERE id=?", (fam_id,))
            parents = cursor.fetchone()
            fam_ids.append(father_id)
            fam_ids.append(mother_id)
            if parents:
                father_id, mother_id = parents
                if father_id:
                    cursor.execute("SELECT first_name, last_name, birth_date, death_date FROM persons WHERE id=?", (father_id,))
                    father = cursor.fetchone()
                    if father:
                        fn, ln, birth, death = father
                        self.tree.insert("", "end", values=("Père", f"{fn} {ln}", birth or "", death or ""))
                
                if mother_id:
                    cursor.execute("SELECT first_name, last_name, birth_date, death_date FROM persons WHERE id=?", (mother_id,))

                    mother = cursor.fetchone()
                    if mother:
                        fn, ln, birth, death = mother
                        self.tree.insert("", "end", values=("Mère", f"{fn} {ln}", birth or "", death or ""))
                

        # --- 4. Enfants (familles où il est parent) ---
        for fam_id, father_id, mother_id in families_as_parent:
            cursor.execute("SELECT child_id FROM family_children WHERE family_id=?", (fam_id,))
            enfants = cursor.fetchall()
            for (child_id,) in enfants:
                cursor.execute("SELECT first_name, last_name, birth_date, death_date FROM persons WHERE id=?", (child_id,))
                child = cursor.fetchone()
                if child:
                    fn, ln, birth, death = child
                    self.tree.insert("", "end", values=("Enfant", f"{fn} {ln}", birth or "", death or ""))

        conn.close()
    def go_father(self):
        global fam_ids
        father_id = fam_ids[2]
        if self.father_id:
            self.afficher_famille(self.father_id)

    def go_mother(self):
        global fam_ids
        mother_id = fam_ids[3]
        if self.mother_id:
            self.afficher_famille(self.mother_id)

    def go_spouse(self):
        global fam_ids
        spouse_id = fam_ids[1]
        if self.spouse:
            self.afficher_famille(self.spouse_id)

    def go_child(self):
        if self.children_ids:
            cid = self.children_ids[self.child_index]
            self.afficher_famille(cid)
            # Tourne en boucle sur les enfants
            self.child_index = (self.child_index + 1) % len(self.children_ids)
