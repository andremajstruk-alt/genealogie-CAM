"""
Script de migration : deplace le marqueur "Sensitive:0" / "Sensitive:1"
(toute casse) depuis events.description vers la colonne events.sensible
(entier 0/1), et vide ensuite description pour ces lignes.

Contexte :
  A l'import GEDCOM, certaines NOTE contenaient litteralement "Sensitive:0"
  ou "Sensitive:1" comme texte. Avant correction du script d'import, ce texte
  etait stocke tel quel dans events.description au lieu d'etre interprete
  comme la valeur structurelle du booleen events.sensible (affiche par la
  case a cocher "Evenement sensible" dans la fenetre d'edition).

Ce script :
  1. Parcourt tous les events dont description matche exactement
     "sensitive:0" ou "sensitive:1" (insensible a la casse).
  2. Met a jour events.sensible avec la valeur extraite (0 ou 1).
  3. Vide events.description pour ces lignes (le texte n'a plus lieu d'y
     etre puisqu'il a ete entierement consomme comme marqueur structurel).

Usage :
    python migrer_sensitive_vers_sensible.py /chemin/vers/genealogie.db [--apply]

Par defaut (sans --apply) : mode dry-run, affiche un rapport sans rien modifier.
Une sauvegarde .bak3 est creee automatiquement avant toute modification.
"""

import sqlite3
import shutil
import sys
import os
import re

RE_SENSITIVE = re.compile(r"^\s*sensitive\s*:\s*([01])\s*$", re.IGNORECASE)


def migrer(db_path: str, apply_changes: bool = False):
    if not os.path.exists(db_path):
        print(f"❌ Fichier introuvable : {db_path}")
        return

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.execute("SELECT id, description, sensible FROM events WHERE description IS NOT NULL")
    rows = cur.fetchall()

    a_corriger_0 = []   # description='Sensitive:0' -> sensible doit valoir 0 (deja bon en general), description a vider
    a_corriger_1 = []   # description='Sensitive:1' -> sensible doit valoir 1 (probablement faux actuellement)
    incoherents = []    # cas où sensible actuel ne correspond pas au marqueur trouve (juste pour info)

    for event_id, description, sensible_actuel in rows:
        m = RE_SENSITIVE.match(description or "")
        if not m:
            continue
        valeur_attendue = int(m.group(1))
        if valeur_attendue == 1:
            a_corriger_1.append((event_id, sensible_actuel))
        else:
            a_corriger_0.append((event_id, sensible_actuel))

        if sensible_actuel != valeur_attendue:
            incoherents.append((event_id, description, sensible_actuel, valeur_attendue))

    total = len(a_corriger_0) + len(a_corriger_1)
    print(f"Evenements avec marqueur 'Sensitive:0' : {len(a_corriger_0)}")
    print(f"Evenements avec marqueur 'Sensitive:1' : {len(a_corriger_1)}")
    print(f"Total a migrer : {total}")

    if incoherents:
        print(f"\n⚠️  {len(incoherents)} evenement(s) ou sensible actuel "
              f"differe de la valeur du marqueur (seront corriges) :")
        for event_id, description, actuel, attendu in incoherents[:20]:
            print(f"   event_id={event_id} : description=\"{description}\" "
                  f"sensible actuel={actuel} -> {attendu}")
        if len(incoherents) > 20:
            print(f"   ... et {len(incoherents) - 20} autres")

    if not apply_changes:
        print("\n⚠️  Mode DRY-RUN : aucune modification effectuee.")
        print("Relancez avec --apply pour appliquer les changements.")
        conn.close()
        return

    migres = 0
    for event_id, _ in a_corriger_0:
        cur.execute(
            "UPDATE events SET sensible = 0, description = NULL WHERE id = ?",
            (event_id,)
        )
        migres += 1
    for event_id, _ in a_corriger_1:
        cur.execute(
            "UPDATE events SET sensible = 1, description = NULL WHERE id = ?",
            (event_id,)
        )
        migres += 1

    conn.commit()
    conn.close()

    print(f"\n✅ {migres} evenement(s) migre(s) avec succes.")


def main():
    if len(sys.argv) < 2:
        print("Usage : python migrer_sensitive_vers_sensible.py /chemin/vers/genealogie.db [--apply]")
        sys.exit(1)

    db_path = sys.argv[1]
    apply_changes = "--apply" in sys.argv

    if apply_changes:
        backup_path = db_path + ".bak3"
        shutil.copy2(db_path, backup_path)
        print(f"💾 Sauvegarde créée : {backup_path}")

    migrer(db_path, apply_changes=apply_changes)


if __name__ == "__main__":
    main()
