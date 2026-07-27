# affichage du groupe familiale 
import sqlite3

DB_NAME = "genealogie.db"

def afficher_famille(person_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # --- Personne principale ---
    cursor.execute("SELECT id, last_name, first_name FROM Person WHERE id=?", (person_id,))
    person = cursor.fetchone()
    if not person:
        print("Personne introuvable.")
        return

    print(f"Personne : {person[0]} - {person[1]} {person[2]}")

    # --- Époux/épouse ---
    cursor.execute("SELECT id, father_id, mother_id, children FROM families WHERE father_id=? OR mother_id=?", (person_id, person_id))
    famille = cursor.fetchone()
    if famille:
        if famille[1] == person_id:  # c'est le père
            cursor.execute("SELECT id, last_name, first_name FROM Person WHERE id=?", (famille[2],))
            spouse = cursor.fetchone()
            role = "Épouse"
        else:  # c'est la mère
            cursor.execute("SELECT id, last_name, first_name FROM Person WHERE id=?", (famille[1],))
            spouse = cursor.fetchone()
            role = "Époux"

        if spouse:
            print(f"{role} : {spouse[0]} - {spouse[1]} {spouse[2]}")

        # --- Enfants ---
        enfants_ids = famille[3].split(",") if famille[3] else []
        print("Enfants :")
        for eid in enfants_ids:
            eid = eid.strip()
            if eid:
                cursor.execute("SELECT id, last_name, first_name FROM Person WHERE id=?", (eid,))
                enfant = cursor.fetchone()
                if enfant:
                    print(f"   {enfant[0]} - {enfant[1]} {enfant[2]}")

    # --- Parents ---
    cursor.execute("SELECT id, father_id, mother_id FROM families WHERE children LIKE ?", (f"%{person_id}%",))
    famille_parents = cursor.fetchone()
    if famille_parents:
        if famille_parents[1]:
            cursor.execute("SELECT id, last_name, first_name FROM Person WHERE id=?", (famille_parents[1],))
            pere = cursor.fetchone()
            if pere:
                print(f"Père : {pere[0]} - {pere[1]} {pere[2]}")

        if famille_parents[2]:
            cursor.execute("SELECT id, last_name, first_name FROM Person WHERE id=?", (famille_parents[2],))
            mere = cursor.fetchone()
            if mere:
                print(f"Mère : {mere[0]} - {mere[1]} {mere[2]}")

    conn.close()

