def afficher_famille(self, person_id):
    """Affiche la famille d'un individu donné et stocke les IDs pour navigation"""
    self.current_person_id = person_id
    self.father_id = None
    self.mother_id = None
    self.spouse_ids = []
    self.children_ids = []

    conn = sqlite3.connect(DB_NAME)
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
    age = calcul_age(birth, death)
    age_display = str(age) if age is not None else ""
    self.tree.insert("", "end", values=("Individu", f"{fn} {ln}", birth or "", death or "", age_display))

    # --- Époux/épouse ---
    cursor.execute("""
        SELECT id, father_id, mother_id 
        FROM families 
        WHERE father_id=? OR mother_id=?;
    """, (pid, pid))
    families_as_parent = cursor.fetchall()

    spouse_names = []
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
            age = calcul_age(birth, death)
            age_display = str(age) if age is not None else ""
            spouse_names.append(f"{fn} {ln}")
            self.tree.insert("", "end", values=("Époux/Épouse", f"{fn} {ln}", birth or "", death or "", age_display))

    self.combo_spouse["values"] = spouse_names
    self.combo_spouse.set(spouse_names[0] if spouse_names else "")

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
                    age = calcul_age(birth, death)
                    age_display = str(age) if age is not None else ""
                    self.tree.insert("", "end", values=("Père", f"{fn} {ln}", birth or "", death or "", age_display))
            if mother_id:
                self.mother_id = mother_id
                cursor.execute("SELECT first_name, last_name, birth_date, death_date FROM persons WHERE id=?", (mother_id,))
                mother = cursor.fetchone()
                if mother:
                    fn, ln, birth, death = mother
                    age = calcul_age(birth, death)
                    age_display = str(age) if age is not None else ""
                    self.tree.insert("", "end", values=("Mère", f"{fn} {ln}", birth or "", death or "", age_display))

    # --- Enfants ---
    child_names = []
    for fam_id, father_id, mother_id in families_as_parent:
        cursor.execute("SELECT child_id FROM family_children WHERE family_id=?", (fam_id,))
        enfants = cursor.fetchall()
        for (child_id,) in enfants:
            self.children_ids.append(child_id)
            cursor.execute("SELECT first_name, last_name, birth_date, death_date FROM persons WHERE id=?", (child_id,))
            child = cursor.fetchone()
            if child:
                fn, ln, birth, death = child
                age = calcul_age(birth, death)
                age_display = str(age) if age is not None else ""
                child_names.append(f"{fn} {ln}")
                self.tree.insert("", "end", values=("Enfant", f"{fn} {ln}", birth or "", death or "", age_display))

    self.combo_children["values"] = child_names
    self.combo_children.set(child_names[0] if child_names else "")

    conn.close()

