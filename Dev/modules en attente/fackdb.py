from collections import namedtuple

Person = namedtuple("Person", ["id", "first_name", "last_name",
                               "gender", "birth_weekday",
                               "birth_date", "birth_place"])

class FakeDB:
    def __init__(self):
        # On simule trois personnes : l'enfant + père + mère
        self._people = {
            1: Person(1, "Jean", "Durand", "M",
                      "lundi", "01/01/1990", "Paris"),
            2: Person(2, "Pierre", "Durand", "M",
                      "mercredi", "12/03/1965", "Lyon"),
            3: Person(3, "Marie", "Martin", "F",
                      "jeudi", "05/07/1968", "Marseille")
        }
        self._father = {1: 2}  # l’enfant 1 a pour père 2
        self._mother = {1: 3}  # et pour mère 3

    def get_person(self, person_id):
        return self._people.get(person_id)

    def get_father(self, person_id):
        fid = self._father.get(person_id)
        return self._people.get(fid)

    def get_mother(self, person_id):
        mid = self._mother.get(person_id)
        return self._people.get(mid)

