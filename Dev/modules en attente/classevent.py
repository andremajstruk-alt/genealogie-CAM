class Event:
    def __init__(self, id, type, date=None, place=None, person_id=None, family_id=None, description=None):
        self.id = id
        self.type = type      # ex: "BIRT", "DEAT", "MARR", etc.
        self.date = date
        self.place = place
        self.person_id = person_id
        self.family_id = family_id
        self.description = description

    def __repr__(self):
        who = f"Person {self.person_id}" if self.person_id else f"Family {self.family_id}"
        return f"Event({self.type}, {self.date}, {self.place}, {who})"
    class Event:
    
