class Person:
    """Représente une personne avec accès par attributs et dictionnaire."""
        # copie toutes les clés/valeurs du dictionnaire dans l’objet
    #     self.__dict__.update(data or {})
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
        """Permet aussi d'accéder avec la syntaxe person['first_name']"""
        return getattr(self, key, None)

    def to_dict(self):
        """Retourne les données sous forme de dictionnaire."""
        return self.__dict__

    def __repr__(self):
        """Pour un affichage lisible dans les prints."""
        return f"<Person {self.first_name} {self.last_name} (id={getattr(self, 'id', '?')})>"
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    @property
    def is_alive(self):
        return self.death_date is None
    @property
    def birth_weekday(self):
        """Renvoie le jour de naissance (ex: 'lundi') ou None si la date n'est pas connue."""
        return self._get_weekday(self.birth_date)

    @property
    def birth_weekday_short(self):
        """Version abrégée du jour de naissance (ex: 'lun.')"""
        return self._get_weekday(self.birth_date, short=True)

    @staticmethod
    def _get_weekday(date_value, lang="fr", short=False):
        """Fonction interne pour calculer le jour de la semaine à partir d'une date."""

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
        """Retourne dict avec infos de base de la personne"""
        return {
            'first_name': self.first_name,
            'last_name': self.last_name,
            'full_name': f"{self.first_name} {self.last_name}",
            'birth_date': self.birth_date,  # À remplir depuis DB
            'birth_place': self.birth_place,
            'death_date': self.death_date,
            'death_place': self.death_place
        }

    def chronique_pere(self, db_connection):
        """Retourne dict avec infos du père"""
        # Récupérer le père depuis DB
        # Retourner le même dict que chronique_individu()
        father_id = self.get_father(self.id)
        data_father = get_person(father_id)
        print(f"dans chronique père on récupère {data_father}")
       

    def chronique_mere(self, db_connection):
        """Retourne dict avec infos de la mère"""
        # Récupérer la mère depuis DB
        # Retourner le même dict que chronique_individu()
        mother_id = self.get_mother(self.id)
        data_mother = get_person(mother_id)
        print(f"dans chronique mère on récupère {data_mother}")
        

    def chronique_enfants(self, db_connection):
        """Retourne dict de dicts avec tous les enfants"""
        # Retourne : {'enfant1_id': {dict}, 'enfant2_id': {dict}, ...}
        pass

