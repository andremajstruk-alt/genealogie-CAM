import sqlite3

class DB:
    def __init__(self, db_path):
        self.db_path = db_path
        self.conn = None
        self.cursor = None

    def connect(self):
        return sqlite3.connect(self.db_path)
    # _______________________________
    # section structure de la base 
    #_______________________________
    def init_db(self):
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        print(rf"j'initie la base {self.db_path}")

        # Table personnes
        cur.execute("""
        CREATE TABLE IF NOT EXISTS persons (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            gender TEXT CHECK(gender IN ('M','F','U')) DEFAULT 'U',
            birth_date TEXT,
            birth_place TEXT,       -- nouveau
            death_date TEXT,
            death_place TEXT,       -- nouveau
            occupation TEXT,        -- profession
            note TEXT               -- notes libres
        );
        """)

        # Table familles
        cur.execute("""
        CREATE TABLE IF NOT EXISTS families (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            father_id INTEGER,
            mother_id INTEGER,
            FOREIGN KEY(father_id) REFERENCES persons(id),
            FOREIGN KEY(mother_id) REFERENCES persons(id)
        );
        """)

        # Table enfants (relation N:N entre familles et personnes)
        cur.execute("""
        CREATE TABLE IF NOT EXISTS family_children (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            family_id INTEGER NOT NULL,
            child_id INTEGER NOT NULL,
            FOREIGN KEY(family_id) REFERENCES families(id),
            FOREIGN KEY(child_id) REFERENCES persons(id)
        );
        """)

        # Table événements
        cur.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            person_id INTEGER,
            family_id INTEGER,
            type TEXT NOT NULL,      -- BIRT, DEAT, MARR, etc.
            date TEXT,
            place TEXT,
            description TEXT,        -- description libre
            source TEXT,             -- référence source (acte, archive, etc.)
            FOREIGN KEY(person_id) REFERENCES persons(id),
            FOREIGN KEY(family_id) REFERENCES families(id)
        );
        """)

        # Table textes multilingues (phrases prêtes pour la chronique)
        cur.execute("""
        CREATE TABLE IF NOT EXISTS event_texts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_id INTEGER NOT NULL,
            language TEXT NOT NULL,  -- ex: 'fr', 'en', 'pl'
            sentence_key TEXT NOT NULL, -- ex: 'M', 'F', 'WM', 'WF', 'couple'
            text TEXT NOT NULL,
            FOREIGN KEY(event_id) REFERENCES events(id)
        );
        """)

        conn.commit()
        conn.close()


    # -----------------------------
    #   SECTION LECTURE
    # -----------------------------

    def get_person(self, person_id):
        conn = self.connect()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id, first_name, last_name, gender,
                   birth_date, birth_place,
                   death_date, death_place
            FROM persons WHERE id=?;
            """,
            (person_id,)
        )
        row = cursor.fetchone()
        conn.close()
        if not row:
            return None
        print(row)
        return {
            "id": row[0],
            "first_name": row[1],
            "last_name": row[2],
            "gender": row[3],
            "birth_date": row[4],
            "birth_place": row[5],
            "death_date": row[6],
            "death_place": row[7],
        }

    def get_parents(self, person_id):
        """
        Retourne les parents d'une personne sous forme de dict :
        {
            "father": {infos père ou None},
            "mother": {infos mère ou None}
        }
        """
        conn = self.connect()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT f.father_id, f.mother_id
            FROM families f
            JOIN family_children fc ON f.id = fc.family_id
            WHERE fc.child_id = ?
        """, (person_id,))
        row = cursor.fetchone()
        if not row:
            return {"father": None, "mother": None}

        father = self.get_person(row[0]) if row[0] else None
        mother = self.get_person(row[1]) if row[1] else None
        return {"father": father, "mother": mother}


   # def get_parents(self, person_id):
    #    conn = self.connect()
    #    cursor = conn.cursor()
    #    cursor.execute(
    #        "SELECT father_id, mother_id FROM families WHERE child_id=?;",
    #        (person_id,)
    #    )
    #    row = cursor.fetchone()
    #    conn.close()
    #    if not row:
    #        return {"father": None, "mother": None}
    #
    #    return {
    #        "father": self.get_person(row[0]) if row[0] else None,
    #        "mother": self.get_person(row[1]) if row[1] else None,
    #    }
    def get_father(self, person_id):
        parents = self.get_parents(person_id)
        return parents.get("father")

    def get_mother(self, person_id):
        parents = self.get_parents(person_id)
        return parents.get("mother")

    def _row_to_person_dict(self, row):
        """Transforme une ligne de table persons en dict."""
        if not row:
            return None
        columns = [desc[0] for desc in self.cursor.description]
        return dict(zip(columns, row))


    def get_children(self, family_id):
        """
        Retourne la liste des enfants d'une famille (sous forme de dictionnaires).
        """
        self.cursor.execute("""
            SELECT p.*
            FROM persons p
            JOIN family_children fc ON p.id = fc.child_id
            WHERE fc.family_id = ?
        """, (family_id,))
        rows = self.cursor.fetchall()

        return [self._row_to_person_dict(r) for r in rows]

    def get_children_of_person(self, person_id):
        """
        Retourne la liste des enfants d'un individu donné (père ou mère).
        """
        self.cursor.execute("""
            SELECT fc.child_id
            FROM family_children fc
            JOIN families f ON fc.family_id = f.id
            WHERE f.father_id = ? OR f.mother_id = ?
        """, (person_id, person_id))
        rows = self.cursor.fetchall()

        children = []
        for (child_id,) in rows:
            child = self.get_person(child_id)
            if child:
                children.append(child)
        return children
    
    #def get_children(self, person_id):
     #   conn = self.connect()
     #   cursor = conn.cursor()
     #   cursor.execute(
     #       "SELECT child_id FROM families WHERE father_id=? OR mother_id=?;",
     #       (person_id, person_id)
     #   )
     #   rows = cursor.fetchall()
     #   conn.close()
     #   return [self.get_person(r[0]) for r in rows]

    def get_spouses(self, person_id):
        conn = self.connect()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT spouse_id FROM marriages WHERE person_id=?;",
            (person_id,)
        )
        rows = cursor.fetchall()
        conn.close()
        return [self.get_person(r[0]) for r in rows]

    def get_events(self, person_id):
        """
        Retourne les événements (naissance, décès, mariage, etc.)
        """
        conn = self.connect()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT type, date, place, description
            FROM events WHERE person_id=?;
            """,
            (person_id,)
        )
        rows = cursor.fetchall()
        conn.close()
        events = []
        for r in rows:
            events.append({
                "type": r[0],
                "date": r[1],
                "place": r[2],
                "description": r[3],
            })
        return events

    # -----------------------------
    #   SECTION MISE À JOUR
    # -----------------------------

    def add_person(self, first_name, last_name, gender, birth_date=None, birth_place=None):
        conn = self.connect()
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO persons (first_name, last_name, gender, birth_date, birth_place)
            VALUES (?, ?, ?, ?, ?);
            """,
            (first_name, last_name, gender, birth_date, birth_place)
        )
        conn.commit()
        person_id = cursor.lastrowid
        conn.close()
        return person_id

    def update_person(self, person_id, **kwargs):
        """
        Exemple :
        db.update_person(10, first_name="Jean", birth_date="1900-01-01")
        """
        conn = self.connect()
        cursor = conn.cursor()

        # Génération dynamique de la requête
        fields = ", ".join([f"{k}=?" for k in kwargs.keys()])
        values = list(kwargs.values())
        values.append(person_id)

        cursor.execute(f"UPDATE persons SET {fields} WHERE id=?;", values)
        conn.commit()
        conn.close()

    def delete_person(self, person_id):
        conn = self.connect()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM persons WHERE id=?;", (person_id,))
        conn.commit()
        conn.close()

    def add_event(self, person_id, event_type, date=None, place=None, description=None):
        conn = self.connect()
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO events (person_id, type, date, place, description)
            VALUES (?, ?, ?, ?, ?);
            """,
            (person_id, event_type, date, place, description)
        )
        conn.commit()
        conn.close()
        
    @property
    def nombre_individus(self):
        if not self.cursor:
            return 0
        try:
            self.cursor.execute("SELECT COUNT(*) FROM persons")
            return self.cursor.fetchone()[0]
        except sqlite3.OperationalError:
            return 0

    @property
    def nombre_familles(self):
        if not self.cursor:
            return 0
        try:
            self.cursor.execute("SELECT COUNT(*) FROM families")
            return self.cursor.fetchone()[0]
        except sqlite3.OperationalError:
            return 0
    @property
    def path(self):
        return self.db_path


    def ensure_gedcom_table(self):
        """Crée la table gedcom_events si elle n'existe pas."""
        conn = self.connect()
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS gedcom_events (
                code TEXT PRIMARY KEY,
                description TEXT
            );
        """)
        conn.commit()
        conn.close()

    def import_gedcom_codes_from_json(self, json_path):
        """
        Importe dans la base les codes GEDCOM depuis un fichier JSON (français par exemple).
        S’il existe déjà, on le laisse inchangé.
        """
        self.ensure_gedcom_table()

        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        conn = self.connect()
        cur = conn.cursor()
        added, skipped = 0, 0

        for code, info in data.items():
            desc = info.get("Standard Event", "").strip()

            cur.execute("SELECT 1 FROM gedcom_events WHERE code = ?", (code,))
            if cur.fetchone():
                skipped += 1
                continue

            cur.execute("INSERT INTO gedcom_events (code, description) VALUES (?, ?)", (code, desc))
            added += 1

        conn.commit()
        conn.close()

        print(f"✅ Import GEDCOM terminé : {added} ajoutés, {skipped} déjà présents.")
        return {"added": added, "skipped": skipped}

