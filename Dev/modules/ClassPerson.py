"""
ClassPerson.py — Représentation en mémoire d'une personne (Person).

Fournit :
  - Person       : accès par attribut ou par clé (person['first_name']),
                    propriétés dérivées (full_name, is_alive, jour de
                    naissance), et méthodes "chronique_*" qui préparent les
                    dictionnaires consommés par ongletchronique.py /
                    chronique_render.py.
  - Person.from_db(db, id) : factory tolérante (accepte que db.get_person()
                    renvoie une Person, un dict, ou un tuple/list), pour ne
                    pas coupler cette classe à une implémentation DB précise.

Note (repérée lors de la revue, sans impact actuel) : chronique_enfants()
teste `hasattr(db_connection, "get_children")`, mais classDB3.DB n'expose
pas de méthode get_children — cette branche ne se déclenche donc jamais
avec la DB actuelle du projet, on passe systématiquement par le fallback SQL
(families / family_children). Ce n'est pas un bug (le hasattr protège
correctement), juste du code prévu pour une évolution future de DB.
"""

import datetime


class Person:
    """Représente une personne avec accès par attributs et par clé (dict-like)."""

    def __init__(self, id, first_name, last_name, gender,
                 birth_date=None, birth_place=None,
                 death_date=None, death_place=None, occupation=None, note=None):
        self.id = id
        self.first_name = first_name
        self.last_name = last_name
        self.gender = gender
        self.birth_date = birth_date
        self.birth_place = birth_place
        self.death_date = death_date
        self.death_place = death_place
        self.occupation = occupation
        self.note = note

    def __getitem__(self, key):
        """Permet aussi d'accéder avec la syntaxe person['first_name']."""
        return getattr(self, key, None)

    def to_dict(self):
        """Retourne les données sous forme de dictionnaire."""
        return self.__dict__

    def __repr__(self):
        """Pour un affichage lisible dans les prints."""
        return f"<Person {self.first_name} {self.last_name} (id={getattr(self, 'id', '?')})>"

    @property
    def full_name(self):
        """Prénom + nom, espaces superflus retirés."""
        return f"{self.first_name} {self.last_name}".strip()

    @property
    def is_alive(self):
        """True si aucune date de décès n'est renseignée (ne vérifie pas la plausibilité de l'âge)."""
        return self.death_date is None

    @property
    def birth_weekday(self):
        """Renvoie le jour de naissance (ex: 'lundi') ou None si la date n'est pas connue."""
        return self._get_weekday(self.birth_date)

    @property
    def birth_weekday_short(self):
        """Version abrégée du jour de naissance (ex: 'lun.')."""
        return self._get_weekday(self.birth_date, short=True)

    @staticmethod
    def _get_weekday(date_value, lang="fr", short=False):
        """
        Calcule le jour de la semaine à partir d'une date.
        Accepte une chaîne (plusieurs formats tolérés) ou un datetime.date.
        Retourne None si la date est vide ou dans un format non reconnu.

        NOTE : duplique la logique de module2fctdate.get_weekday() (même
        dictionnaire fr/en/pl). Les deux existent indépendamment ; à unifier
        un jour si on veut une seule source de vérité pour les jours de semaine.
        """
        if not date_value:
            return None

        # --- Conversion texte → datetime.date ---
        if isinstance(date_value, str):
            for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d %b %Y", "%d %B %Y"):
                try:
                    date_value = datetime.datetime.strptime(date_value, fmt).date()
                    break
                except ValueError:
                    continue
            else:
                return None
        elif not isinstance(date_value, datetime.date):
            return None

        # --- Dictionnaires des jours ---
        weekdays = {
            "fr": {
                0: ("lundi", "lun."),
                1: ("mardi", "mar."),
                2: ("mercredi", "mer."),
                3: ("jeudi", "jeu."),
                4: ("vendredi", "ven."),
                5: ("samedi", "sam."),
                6: ("dimanche", "dim."),
            },
            "en": {
                0: ("Monday", "Mon."),
                1: ("Tuesday", "Tue."),
                2: ("Wednesday", "Wed."),
                3: ("Thursday", "Thu."),
                4: ("Friday", "Fri."),
                5: ("Saturday", "Sat."),
                6: ("Sunday", "Sun."),
            },
            "pl": {
                0: ("poniedziałek", "pon."),
                1: ("wtorek", "wto."),
                2: ("środa", "śr."),
                3: ("czwartek", "czw."),
                4: ("piątek", "pt."),
                5: ("sobota", "sob."),
                6: ("niedziela", "nie."),
            },
        }

        day_index = date_value.weekday()  # 0 = lundi
        lang_data = weekdays.get(lang, weekdays["fr"])
        full, abbr = lang_data.get(day_index, ("", ""))

        return abbr if short else full

    def chronique_individu(self):
        """Retourne un dict avec les infos de base de la personne, pour l'onglet Chronique."""
        return {
            'first_name': self.first_name,
            'last_name': self.last_name,
            'full_name': f"{self.first_name} {self.last_name}",
            'gender': self.gender,
            'birth_date': self.birth_date,
            'birth_place': self.birth_place,
            'death_date': self.death_date,
            'death_place': self.death_place
        }

    # --- Factory utile pour créer une Person depuis la DB sans coupler __init__ à la DB ---
    @classmethod
    def from_db(cls, db, person_id):
        """Crée et renvoie une instance Person à partir de la DB.

        Comportement :
        - Si `db.get_person(person_id)` renvoie déjà une `Person`, la renvoie.
        - Si la DB renvoie un dict, utilise les clés pour construire l'instance.
        - Si la DB renvoie un tuple/list, tente `cls(*row)`.
        - Retourne None si introuvable ou en cas d'erreur.
        """
        if db is None:
            return None

        row = None
        try:
            row = db.get_person(person_id)
        except Exception:
            # db.get_person peut lever si la connexion n'est pas ouverte; caller doit gérer la connexion
            return None

        if row is None:
            return None

        if isinstance(row, cls):
            return row

        if isinstance(row, dict):
            # construction explicite depuis dict
            return cls(
                row.get('id'),
                row.get('first_name'),
                row.get('last_name'),
                row.get('gender'),
                row.get('birth_date'),
                row.get('birth_place'),
                row.get('death_date'),
                row.get('death_place'),
                row.get('occupation'),
                row.get('note'),
            )

        # si tuple/list, tenter unpack
        try:
            return cls(*row)
        except Exception:
            return None

    def chronique_pere(self, db_connection):
        """Retourne dict avec infos du père (ou None). Utilise l'objet db_connection passé."""
        if db_connection is None:
            return None

        try:
            father_id = db_connection.get_father(self.id)
        except Exception:
            father_id = None

        if not father_id:
            return None

        father = None
        try:
            father = db_connection.get_person(father_id)
        except Exception:
            return None

        # Si la DB renvoie un tuple/dict, convertir/adapter
        if isinstance(father, Person):
            return father.chronique_individu()
        if isinstance(father, dict):
            # map dict -> même format
            return {
                'first_name': father.get('first_name'),
                'last_name': father.get('last_name'),
                'full_name': f"{father.get('first_name','')} {father.get('last_name','')}".strip(),
                'birth_date': father.get('birth_date'),
                'birth_place': father.get('birth_place'),
                'death_date': father.get('death_date'),
                'death_place': father.get('death_place'),
            }
        # si tuple/list
        try:
            f = Person.from_db(db_connection, father_id)
            return f.chronique_individu() if f else None
        except Exception:
            return None

    def chronique_mere(self, db_connection):
        """Retourne dict avec infos de la mère (ou None). Utilise l'objet db_connection passé."""
        if db_connection is None:
            return None

        try:
            mother_id = db_connection.get_mother(self.id)
        except Exception:
            mother_id = None

        if not mother_id:
            return None

        mother = None
        try:
            mother = db_connection.get_person(mother_id)
        except Exception:
            return None

        if isinstance(mother, Person):
            return mother.chronique_individu()
        if isinstance(mother, dict):
            return {
                'first_name': mother.get('first_name'),
                'last_name': mother.get('last_name'),
                'full_name': f"{mother.get('first_name','')} {mother.get('last_name','')}".strip(),
                'birth_date': mother.get('birth_date'),
                'birth_place': mother.get('birth_place'),
                'death_date': mother.get('death_date'),
                'death_place': mother.get('death_place'),
            }
        try:
            m = Person.from_db(db_connection, mother_id)
            return m.chronique_individu() if m else None
        except Exception:
            return None

    def chronique_enfants(self, db_connection):
        """Retourne dict de dicts avec tous les enfants {child_id: dict, ...}.

        Stratégie :
        - Si la DB expose `get_children(person_id)` l'utiliser (voir NOTE en
          tête de fichier : jamais le cas avec classDB3.DB aujourd'hui).
        - Sinon, rechercher les familles où la personne est parent et collecter les enfants.
        """
        if db_connection is None:
            return {}

        # si DB fournit get_children
        if hasattr(db_connection, "get_children"):
            try:
                children = db_connection.get_children(self.id) or []
                result = {}
                for c in children:
                    if isinstance(c, Person):
                        result[c.id] = c.chronique_individu()
                    elif isinstance(c, dict):
                        result[c.get('id')] = {
                            'first_name': c.get('first_name'),
                            'last_name': c.get('last_name'),
                            'full_name': f"{c.get('first_name','')} {c.get('last_name','')}".strip(),
                            'birth_date': c.get('birth_date'),
                            'birth_place': c.get('birth_place'),
                            'death_date': c.get('death_date'),
                            'death_place': c.get('death_place'),
                        }
                    else:
                        # tenter de récupérer via from_db si c est un id
                        try:
                            cid = c.id if hasattr(c, "id") else int(c)
                            p = Person.from_db(db_connection, cid)
                            if p:
                                result[p.id] = p.chronique_individu()
                        except Exception:
                            continue
                return result
            except Exception:
                pass

        # fallback : requêter les tables families / family_children
        enfants = {}
        try:
            cursor = getattr(db_connection, "cursor", None)
            connected_here = False
            if cursor is None and hasattr(db_connection, "connect"):
                db_connection.connect()
                cursor = db_connection.cursor
                connected_here = True
            if cursor is None:
                return {}

            cursor.execute("SELECT id FROM families WHERE father_id=? OR mother_id=?", (self.id, self.id))
            family_rows = cursor.fetchall()
            family_ids = [r[0] for r in family_rows]

            for fid in family_ids:
                cursor.execute("SELECT child_id FROM family_children WHERE family_id=?", (fid,))
                for (child_id,) in cursor.fetchall():
                    child = None
                    try:
                        child = db_connection.get_person(child_id)
                    except Exception:
                        child = None

                    if isinstance(child, Person):
                        enfants[child.id] = child.chronique_individu()
                    elif isinstance(child, dict):
                        enfants[child.get('id')] = {
                            'first_name': child.get('first_name'),
                            'last_name': child.get('last_name'),
                            'full_name': f"{child.get('first_name','')} {child.get('last_name','')}".strip(),
                            'birth_date': child.get('birth_date'),
                            'birth_place': child.get('birth_place'),
                            'death_date': child.get('death_date'),
                            'death_place': child.get('death_place'),
                        }
                    else:
                        p = Person.from_db(db_connection, child_id)
                        if p:
                            enfants[p.id] = p.chronique_individu()

            if connected_here and hasattr(db_connection, "close"):
                db_connection.close()

        except Exception:
            return enfants

        return enfants
