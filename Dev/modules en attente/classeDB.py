import sqlite3


# ------------------------
# Classe DB
# ------------------------
class DB:
    def __init__(self, db_path):
        self.db_path = db_path
        self.conn = None
        self.cursor = None

    def connect(self):
        self.conn = sqlite3.connect(self.db_path)
        self.cursor = self.conn.cursor()

    def close(self):
        if self.conn:
            self.conn.close()
            self.conn = None
            self.cursor = None

    def commit(self):
        if self.conn:
            self.conn.commit()

    def init_db(self):
        conn = sqlite3.connect(self)
        cur = conn.cursor()
        print(rf"j'initie la base {self}")

        # Table personnes
        cur.execute("""
        CREATE TABLE IF NOT EXISTS Persons (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            gender TEXT CHECK(gender IN ('M','F','U')) DEFAULT 'U',
            birth_date TEXT,
            death_date TEXT
        );
        """)

        # Table familles
        cur.execute("""
        CREATE TABLE IF NOT EXISTS families (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            father_id INTEGER,
            mother_id INTEGER,
            children TEXT,
            FOREIGN KEY(father_id) REFERENCES persons(id),
            FOREIGN KEY(mother_id) REFERENCES persons(id)
        )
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
        CREATE TABLE IF NOT EXISTS Event (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            person_id INTEGER,
            family_id INTEGER,
            type TEXT NOT NULL, -- naissance, mariage, décès, etc.
            date TEXT,
            place TEXT,
            FOREIGN KEY(person_id) REFERENCES Person(id),
            FOREIGN KEY(family_id) REFERENCES Family(id)
        );
        """)

        # Table textes multilingues
        cur.execute("""
        CREATE TABLE IF NOT EXISTS EventText (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_id INTEGER NOT NULL,
            language TEXT NOT NULL, -- ex: 'fr', 'en', 'pl'
            text TEXT NOT NULL,
            FOREIGN KEY(event_id) REFERENCES Event(id)
        );
        """)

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
