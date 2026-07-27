# modules/import_gedcom.py
import sqlite3
from gedcom.element.individual import IndividualElement
from gedcom.parser import Parser
from tkinter import ttk, filedialog, messagebox


def insert_person(cursor, element):
    """Insère une personne dans la table persons"""
    data = {
        "first_name": None,
        "last_name": None,
        "gender": "U",
        "birth_date": None,
        "death_date": None,
    }

    for child in element.get_child_elements():
        if child.get_tag() == "NAME":
            parts = child.get_value().split("/")
            data["first_name"] = parts[0].strip() if parts[0] else None
            data["last_name"] = parts[1].strip() if len(parts) > 1 else None

        elif child.get_tag() == "SEX":
            data["gender"] = child.get_value().strip()[0].upper()

        elif child.get_tag() == "BIRT":
            # date naissance
            date_nodes = [c for c in child.get_child_elements() if c.get_tag() == "DATE"]
            data["birth_date"] = date_nodes[0].get_value() if date_nodes else None

        elif child.get_tag() == "DEAT":
            # date décès
            date_nodes = [c for c in child.get_child_elements() if c.get_tag() == "DATE"]
            data["death_date"] = date_nodes[0].get_value() if date_nodes else None
        if not data["first_name"]:
            data["first_name"] = "?"
        if not data["last_name"]:
            data["last_name"] = ""
        if data["gender"] =="?":
            data["gender"] = "U"

        print(f"name= {data['first_name']} , last = {data['last_name']}, sexe = {data['gender']}; DDN= {data['birth_date']}; DC= {data['death_date']}")
    cursor.execute(
        """
        INSERT INTO persons (first_name, last_name, gender, birth_date, death_date)
        VALUES (?, ?, ?, ?, ?)
        """,
        (data["first_name"], data["last_name"], data["gender"], data["birth_date"], data["death_date"])
    )
    return cursor.lastrowid


def insert_family(cursor, element, indi_to_dbid):
    """Insère une famille dans la table families + enfants"""
    father_id, mother_id = None, None
    children = []

    for child in element.get_child_elements():
        if child.get_tag() == "HUSB":
            ref = child.get_value().strip()
            father_id = indi_to_dbid.get(ref)
        elif child.get_tag() == "WIFE":
            ref = child.get_value().strip()
            mother_id = indi_to_dbid.get(ref)
        elif child.get_tag() == "CHIL":
            ref = child.get_value().strip()
            children.append(indi_to_dbid.get(ref))

    cursor.execute(
        "INSERT INTO families (father_id, mother_id) VALUES (?, ?)",
        (father_id, mother_id)
    )
    family_id = cursor.lastrowid

    for child_id in children:
        if child_id:
            cursor.execute(
                "INSERT INTO family_children (family_id, child_id) VALUES (?, ?)",
                (family_id, child_id)
            )

    return family_id


def import_gedcom(file_path, db_path="genealogie.db"):
    parser = Parser()
    parser.parse_file(file_path)

    root_child_elements = parser.get_root_child_elements()

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    indi_to_dbid = {}

    # 1) Import des individus
    for element in root_child_elements:
        if isinstance(element, IndividualElement):
            gedcom_id = element.get_pointer()
            db_id = insert_person(cursor, element)
            indi_to_dbid[gedcom_id] = db_id

    # 2) Import des familles
    for element in root_child_elements:
        if element.get_tag() == "FAM":
            insert_family(cursor, element, indi_to_dbid)

    conn.commit()
    conn.close()
    print(f"✅ Import terminé depuis {file_path} vers {db_path}")

def ouvrir_gedcom(db_name):
    fichier = filedialog.askopenfilename(
                title="Ouvrir un fichier GEDCOM",
                filetypes=[("Fichiers GEDCOM", "*.ged"), ("Tous les fichiers", "*.*")]
         )
    print(fichier)
    print(db_name)
    import_gedcom(fichier,db_name)

#if __name__ == "__main__":
 #   pass
   # if fichier:
   #     import_gedcom(fichier,db_path)

    #import sys
    #if len(sys.argv) < 2:
    #    print("Usage: python import_gedcom.py fichier.ged [genealogie.db]")
    #else:
    #    ged_path = sys.argv[1]
    #    db_path = sys.argv[2] if len(sys.argv) > 2 else "C:\PERSO\genealogie\CAM\modules\genealogie.db"
    #    import_gedcom(ged_path, db_path)

