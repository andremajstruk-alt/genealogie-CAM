import sqlite3
from gedcom.parser import Parser
from gedcom.element.individual import IndividualElement
from gedcom.element.family import FamilyElement

DB_NAME = "genealogie.db"

def insert_person(cur, indi: IndividualElement):
    first_name = indi.get_name()[1] or ""
    last_name = indi.get_name()[0] or ""
    gender = indi.get_gender() or "U"
    birth_date, death_date = None, None

    # Parcours des événements de l'individu
    for child in indi.get_child_elements():
        tag = child.get_tag()
        if tag == "BIRT":
            birth_date = child.get_child_elements("DATE").get_value() if child.get_child_elements("DATE") else None
        if tag == "DEAT":
            death_date = child.get_child_elements("DATE").get_value() if child.get_child_elements("DATE") else None

    cur.execute("""
        INSERT INTO persons (first_name, last_name, gender, birth_date, death_date)
        VALUES (?, ?, ?, ?, ?)
    """, (first_name, last_name, gender, birth_date, death_date))
    return cur.lastrowid


def insert_family(cur, fam: FamilyElement, indi_map):
    father_id, mother_id = None, None

    husband = fam.get_husband()
    wife = fam.get_wife()
    children = fam.get_children()

    if husband and husband.get_pointer() in indi_map:
        father_id = indi_map[husband.get_pointer()]
    if wife and wife.get_pointer() in indi_map:
        mother_id = indi_map[wife.get_pointer()]

    cur.execute("""
        INSERT INTO families (father_id, mother_id)
        VALUES (?, ?)
    """, (father_id, mother_id))
    family_id = cur.lastrowid

    for child in children:
        if child.get_pointer() in indi_map:
            cur.execute("""
                INSERT INTO family_children (family_id, child_id)
                VALUES (?, ?)
            """, (family_id, indi_map[child.get_pointer()]))

    return family_id


def import_gedcom(filename):
    print("debut de l'importation gedcom")
    parser = Parser()
    parser.parse_file(filename)

    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()

    individuals = parser.get_element_list()
    indi_map = {}  # mapping GEDCOM pointer -> DB id

    # Première passe : on insère les individus
    for element in individuals:
        print(f"element en cours : {element}")
        if isinstance(element, IndividualElement):
            indi_id = insert_person(cur, element)
            indi_map[element.get_pointer()] = indi_id

    # Deuxième passe : on insère les familles
    for element in individuals:
        if isinstance(element, FamilyElement):
            insert_family(cur, element, indi_map)

    conn.commit()
    conn.close()
    print("✅ Import GEDCOM terminé avec succès.")


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python import_gedcom.py fichier.ged")
    else:
        import_gedcom(sys.argv[1])

