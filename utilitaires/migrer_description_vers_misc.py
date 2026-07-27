"""
Script de migration : deplace le texte des descriptions d'evenements
prefixees par "Description : " (toutes variantes de casse/espacement)
depuis events.description vers misc_data (via events.misc_id).

Contexte :
  A l'import GEDCOM, certaines NOTE contenaient litteralement
  "Description : <texte>" comme texte libre. Avant correction du script
  d'import, ce texte etait stocke tel quel (avec le prefixe) dans
  events.description, alors qu'il s'agit d'une information "diverse"
  qui doit etre dans misc_data et apparaitre dans le champ "Divers"
  de la fenetre d'edition d'evenement.

Ce script :
  1. Parcourt tous les events dont la colonne description matche le motif
     "^\\s*description\\s*:\\s*".
  2. Extrait le texte apres le prefixe.
  3. Upsert ce texte dans misc_data (reutilise une ligne existante si le
     texte y est deja, sinon en cree une nouvelle).
  4. Met a jour events.misc_id avec l'id obtenu, et vide events.description
     (sauf si l'evenement avait deja un misc_id non NULL : dans ce cas, par
     prudence, on ne touche pas a cet evenement et on le signale).

Usage :
    python migrer_description_vers_misc.py /chemin/vers/genealogie.db [--apply]

Par defaut (sans --apply) : mode dry-run, affiche un rapport sans rien modifier.
Une sauvegarde .bak est creee automatiquement avant toute modification.
"""

import sqlite3
import shutil
import sys
import os
import re

RE_PREFIXE = re.compile(r"^\s*description\s*:\s*", re.IGNORECASE)


def upsert_misc(cursor: sqlite3.Cursor, texte: str) -> int:
    texte = texte.strip()
    cursor.execute("SELECT id FROM misc_data WHERE texte = ?", (texte,))
    row = cursor.fetchone()
    if row:
        return row[0]
    cursor.execute("INSERT INTO misc_data (texte) VALUES (?)", (texte,))
    return cursor.lastrowid


def migrer(db_path: str, apply_changes: bool = False):
    if not os.path.exists(db_path):
        print(f"❌ Fichier introuvable : {db_path}")
        return

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # S'assurer que misc_data existe (au cas où)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS misc_data (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            texte TEXT NOT NULL UNIQUE
        )
    """)

    cur.execute("SELECT id, description, misc_id FROM events WHERE description IS NOT NULL")
    rows = cur.fetchall()

    candidats = []
    deja_misc = []

    for event_id, description, misc_id in rows:
        if not description or not RE_PREFIXE.match(description):
            continue
        texte_nettoye = RE_PREFIXE.sub("", description).strip()
        if misc_id:
            # Cas prudence : l'evenement a deja un misc_id renseigne.
            # On ne touche pas a description pour ne pas perdre d'info ;
            # on le signale pour verification manuelle.
            deja_misc.append((event_id, description, misc_id))
            continue
        candidats.append((event_id, texte_nettoye))

    print(f"Evenements a migrer (description -> misc_data) : {len(candidats)}")
    for event_id, texte in candidats[:20]:
        print(f"   event_id={event_id} : \"{texte[:60]}\"")
    if len(candidats) > 20:
        print(f"   ... et {len(candidats) - 20} autres")

    if deja_misc:
        print(f"\n⚠️  {len(deja_misc)} evenement(s) ont un prefixe 'Description :' "
              f"MAIS possedent deja un misc_id non vide -> ignores par securite, "
              f"a verifier manuellement :")
        for event_id, description, misc_id in deja_misc:
            print(f"   event_id={event_id} (misc_id existant={misc_id}) : \"{description[:60]}\"")

    if not apply_changes:
        print("\n⚠️  Mode DRY-RUN : aucune modification effectuee.")
        print("Relancez avec --apply pour appliquer les changements.")
        conn.close()
        return

    migres = 0
    for event_id, texte_nettoye in candidats:
        if texte_nettoye:
            misc_id = upsert_misc(cur, texte_nettoye)
            cur.execute(
                "UPDATE events SET misc_id = ?, description = NULL WHERE id = ?",
                (misc_id, event_id)
            )
        else:
            # Texte vide apres nettoyage (ex: NOTE était juste "Description :")
            cur.execute(
                "UPDATE events SET description = NULL WHERE id = ?",
                (event_id,)
            )
        migres += 1

    conn.commit()
    conn.close()

    print(f"\n✅ {migres} evenement(s) migre(s) avec succes.")


def main():
    if len(sys.argv) < 2:
        print("Usage : python migrer_description_vers_misc.py /chemin/vers/genealogie.db [--apply]")
        sys.exit(1)

    db_path = sys.argv[1]
    apply_changes = "--apply" in sys.argv

    if apply_changes:
        backup_path = db_path + ".bak2"
        shutil.copy2(db_path, backup_path)
        print(f"💾 Sauvegarde créée : {backup_path}")

    migrer(db_path, apply_changes=apply_changes)


if __name__ == "__main__":
    main()
