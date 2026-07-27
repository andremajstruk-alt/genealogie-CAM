class GroupeFamilial(ttk.Frame):
    def __init__(self, parent, db_name=DB_NAME):
        super().__init__(parent)
        self.db_name = db_name
        self.current_person_id = None
        self.father_id = None
        self.mother_id = None
        self.spouse_ids = []
        self.children_ids = []

        # Treeview
        colonnes = ("Rôle", "Nom", "Naissance", "Décès")
        self.tree = ttk.Treeview(self, columns=colonnes, show="headings")
        for col in colonnes:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=150)
        self.tree.pack(fill="both", expand=True)

        # Boutons de navigation
        frame_btn = ttk.Frame(self)
        frame_btn.pack(pady=5)

        ttk.Button(frame_btn, text="← Père", command=self.go_father).grid(row=0, column=0, padx=5)
        ttk.Button(frame_btn, text="Mère →", command=self.go_mother).grid(row=0, column=1, padx=5)
        ttk.Button(frame_btn, text="Époux/Épouse", command=self.go_spouse).grid(row=0, column=2, padx=5)
        ttk.Button(frame_btn, text="Enfant ↓", command=self.go_children).grid(row=0, column=3, padx=5)

    def afficher_famille(self, person_id):
        """Affiche la famille d'un individu donné et stocke les IDs pour navigation"""
        self.current_person_id = person_id
        self.father_id = None
        self.mother_id = None
        self.spouse_ids = []
        self.children_ids = []

        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        self.tree.delete(*self.tree.get_children())

        # --- Individu ---
        cursor.execute("""
            SELECT id, first_name, last_name, birth_date, death_date, gender
            FROM persons WHERE id=?;
        """, (person_id,))
        person = cursor.fetchone()
        if not person:
            conn.close()
            return

        pid, fn, ln, birth, death, gender = person
        self.tree.insert("", "end", values=("Individu", f"{fn} {ln}", birth or "", death or ""))

        # --- Époux/épouse ---
        cursor.execute("""
            SELECT id, father_id, mother_id 
            FROM families 
            WHERE father_id=? OR mother_id=?;
        """, (pid, pid))
        families_as_parent = cursor.fetchall()

        for fam_id, father_id, mother_id in families_as_parent:
            if father_id == pid and mother_id:
                self.spouse_ids.append(mother_id)
            elif mother_id == pid and father_id:
                self.spouse_ids.append(father_id)

        for sid in self.spouse_ids:
            cursor.execute("SELECT first_name, last_name, birth_date, death_date FROM persons WHERE id=?", (sid,))
            spouse = cursor.fetchone()
            if spouse:
                fn, ln, birth, death = spouse
                self.tree.insert("", "end", values=("Époux/Épouse", f"{fn} {ln}", birth or "", death or ""))

        # --- Parents ---
        cursor.execute("SELECT family_id FROM family_children WHERE child_id=?", (pid,))
        fam_child = cursor.fetchone()
        if fam_child:
            fam_id = fam_child[0]
            cursor.execute("SELECT father_id, mother_id FROM families WHERE id=?", (fam_id,))
            parents = cursor.fetchone()
            if parents:
                father_id, mother_id = parents
                if father_id:
                    self.father_id = father_id
                    cursor.execute("SELECT first_name, last_name, birth_date, death_date FROM persons WHERE id=?", (father_id,))
                    father = cursor.fetchone()
                    if father:
                        fn, ln, birth, death = father
                        self.tree.insert("", "end", values=("Père", f"{fn} {ln}", birth or "", death or ""))
                if mother_id:
                    self.mother_id = mother_id
                    cursor.execute("SELECT first_name, last_name, birth_date, death_date FROM persons WHERE id=?", (mother_id,))
                    mother = cursor.fetchone()
                    if mother:
                        fn, ln, birth, death = mother
                        self.tree.insert("", "end", values=("Mère", f"{fn} {ln}", birth or "", death or ""))

        # --- Enfants ---
        for fam_id, father_id, mother_id in families_as_parent:
            cursor.execute("SELECT child_id FROM family_children WHERE family_id=?", (fam_id,))
            enfants = cursor.fetchall()
            for (child_id,) in enfants:
                self.children_ids.append(child_id)
                cursor.execute("SELECT first_name, last_name, birth_date, death_date FROM persons WHERE id=?", (child_id,))
                child = cursor.fetchone()
                if child:
                    fn, ln, birth, death = child
                    self.tree.insert("", "end", values=("Enfant", f"{fn} {ln}", birth or "", death or ""))

        conn.close()

    # --- Navigation ---
    def go_father(self):
        if self.father_id:
            self.afficher_famille(self.father_id)

    def go_mother(self):
        if self.mother_id:
            self.afficher_famille(self.mother_id)

    def go_spouse(self):
        if self.spouse_ids:
            self.afficher_famille(self.spouse_ids[0])  # 👉 on prend le 1er conjoint trouvé

    def go_children(self):
        if self.children_ids:
            self.afficher_famille(self.children_ids[0])  # 👉 on prend le 1er enfant

