class Family:
    def __init__(self, id, father_id=None, mother_id=None, children=None):
        self.id = id
        self.father_id = father_id
        self.mother_id = mother_id
        self.children = children or []

    def add_child(self, child_id):
        if child_id not in self.children:
            self.children.append(child_id)

    def __repr__(self):
        return f"Family(id={self.id}, father={self.father_id}, mother={self.mother_id}, children={self.children})"
    @property
    def parents(self):
        return [p for p in (self.father_id, self.mother_id) if p is not None]
