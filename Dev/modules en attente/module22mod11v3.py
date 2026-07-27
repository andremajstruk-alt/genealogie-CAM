import sqlite3
from datetime import datetime
from tkinter import ttk

DB_NAME = r"C:\PERSO\genealogie\CAM\bases\dev\genealogie.db"

from datetime import datetime, date

def parse_gedcom_date(date_str: str) -> date | None:
    """
    Convertit une date GEDCOM 'dd MMM YYYY' en objet datetime.date.
    Renvoie None si la date est vide ou invalide.
    """
    if not date_str or not date_str.strip():
        return None  # rien à parser
    try:
        # Normaliser les espaces
        date_str = " ".join(date_str.strip().split())
        return datetime.strptime(date_str, "%d %b %Y").date()
    except ValueError:
        return None  # format incorrect

# --- Exemple d'utilisation ---


def calcul_age(date_naissance, date_deces=None):
    print(f"ddn= {date_naissance}")
    """Retourne l'âge actuel si vivant, ou âge au décès."""
    if not date_naissance:
        return ""
    try:
        naissance = datetime.strptime(parse_gedcom_date(date_naissance), "%d/%m/%Y")
    except ValueError:
        return ""  # format non reconnu

    if date_deces:
        try:
            deces = datetime.strptime(parse_gedcom_date(date_deces), "%d/%m/%Y")
        except ValueError:
            return ""
        age = deces.year - naissance.year - (
            (deces.month, deces.day) < (naissance.month, naissance.day)
        )
    else:
        aujourd_hui = datetime.today()
        age = aujourd_hui.year - naissance.year - (
            (aujourd_hui.month, aujourd_hui.day) < (naissance.month, naissance.day)
        )
    return age

class GroupeFamilial(ttk.Frame):
    def __init__(self, parent, db_name=DB_NAME):
        super().__init__(parent)
        self.db_name = db_name

        # ---- Widgets visuels ----
        colonnes = ("Lien", "Nom complet", "Naissance", "Décès", "Âge")
        self.tree = ttk.Treeview(self, columns=colonnes, show="headings")
        for col in colonnes:
            self.tree.heading(col, text=col)
        self.tree.pack(fill="both", expand=True)

        # Cadre navigation (combobox conjoints / enfants)
        frm_nav = ttk.Frame(self)
        frm_nav.pack(fill="x", pady=5)
        # --- Boutons navigation ---
        frame_btn = ttk.Frame(self)
        frame_btn.pack(pady=5)

        
        ttk.Label(frm_nav, text="Conjoint(e):").pack(side="left")
        self.combo_spouse = ttk.Combobox(frm_nav, state="readonly", width=30)
        self.combo_spouse.pack(side="left", padx=5)
        self.combo_spouse.bind("<<ComboboxSelected>>", self.go_spouse)

        ttk.Label(frm_nav, text="Enfant:").pack(side="left", padx=10)
        self.combo_children = ttk.Combobox(frm_nav, state="readonly", width=30)
        self.combo_children.pack(side="left", padx=5)
        self.combo_children.bind("<<ComboboxSelected>>", self.go_children)

        ttk.Button(frame_btn, text="← Père", command=self.go_father).grid(row=0, column=0, padx=5)
        ttk.Button(frame_btn, text="Mère →", command=self.go_mother).grid(row=0, column=1, padx=5)

        # variables navigation
        self.current_person_id = None
        self.father_id = None
        self.mother_id = None
        self.spouse_ids = []
        self.children_ids = []

    # --- remplissage des données ---
    def afficher_famille(self, person_id):
        """Affiche la famille d'un individu donné"""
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
        age = calcul_age(birth, death)
        self.tree.insert("", "end", values=("Individu", f"{fn} {ln}", birth or "", death or "", age))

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
                spouse_names.append(f"{fn} {ln}")
                self.tree.insert("", "end", values=("Époux/Épouse", f"{fn} {ln}", birth or "", death or "", age))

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
                        self.tree.insert("", "end", values=("Père", f"{fn} {ln}", birth or "", death or "", age))
                if mother_id:
                    self.mother_id = mother_id
                    cursor.execute("SELECT first_name, last_name, birth_date, death_date FROM persons WHERE id=?", (mother_id,))
                    mother = cursor.fetchone()
                    if mother:
                        fn, ln, birth, death = mother
                        age = calcul_age(birth, death)
                        self.tree.insert("", "end", values=("Mère", f"{fn} {ln}", birth or "", death or "", age))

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
                    child_names.append(f"{fn} {ln}")
                    self.tree.insert("", "end", values=("Enfant", f"{fn} {ln}", birth or "", death or "", age))

        self.combo_children["values"] = child_names
        self.combo_children.set(child_names[0] if child_names else "")

        conn.close()

    # --- Navigation ---
    def go_father(self):
        if self.father_id:
            self.afficher_famille(self.father_id)

    def go_mother(self):
        if self.mother_id:
            self.afficher_famille(self.mother_id)

    def go_spouse(self, event=None):
        idx = self.combo_spouse.current()
        if idx >= 0 and idx < len(self.spouse_ids):
            self.afficher_famille(self.spouse_ids[idx])

    def go_children(self, event=None):
        idx = self.combo_children.current()
        if idx >= 0 and idx < len(self.children_ids):
            self.afficher_famille(self.children_ids[idx])

