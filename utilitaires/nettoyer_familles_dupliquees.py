"""
Script de nettoyage des familles dupliquées.

Contexte : un bug dans classGroupeFamilial.py (_sauvegarder_statut) recréait
une nouvelle famille à chaque clic sur le radio bouton "Absent délibérément",
au lieu de réutiliser la famille existante avec le même (father_id, mother_id).
Résultat : plusieurs lignes "families" identiques, toutes liées au même enfant
via family_children -> l'enfant apparaît plusieurs fois (clones) dans le treeview.

Ce script :
1. Identifie les groupes de familles ayant le même father_id ET mother_id
   (NULL traité comme une valeur normale via IS).
2. Pour chaque groupe de doublons, conserve la famille avec le plus petit id.
3. Réassigne toutes les références family_children des familles en double
   vers la famille conservée (en évitant les doublons child_id/family_id).
4. Supprime les familles en double devenues orphelines.

Usage :
    python nettoyer_familles_dupliquees.py /chemin/vers/genealogie.db [--dry-run]

Par défaut le script fonctionne en mode dry-run (aucune modification) sauf si
--apply est passé explicitement. Une sauvegarde .bak du fichier est créée
avant toute modification.
"""

import sqlite3
import shutil
import sys
import os
from collections import defaultdict


def nettoyer(db_path: str, apply_changes: bool = False):
    if not os.path.exists(db_path):
        print(f"❌ Fichier introuvable : {db_path}")
        return

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Charger toutes les familles
    cur.execute("SELECT id, father_id, mother_id FROM families ORDER BY id")
    rows = cur.fetchall()

    groupes = defaultdict(list)
    for fam_id, father_id, mother_id in rows:
        key = (father_id, mother_id)
        groupes[key].append(fam_id)

    doublons_total = 0
    enfants_reassignes = 0
    familles_supprimees = 0

    for (father_id, mother_id), fam_ids in groupes.items():
        if len(fam_ids) <= 1:
            continue  # pas de doublon pour ce couple de parents

        fam_ids_sorted = sorted(fam_ids)
        fam_a_garder = fam_ids_sorted[0]
        fam_a_supprimer = fam_ids_sorted[1:]
        doublons_total += len(fam_a_supprimer)

        print(f"\n👥 Parents (father_id={father_id}, mother_id={mother_id})")
        print(f"   Famille conservée : id={fam_a_garder}")
        print(f"   Familles en double à fusionner/supprimer : {fam_a_supprimer}")

        for fam_id in fam_a_supprimer:
            # Récupérer les enfants liés à cette famille en double
            cur.execute("SELECT child_id FROM family_children WHERE family_id=?", (fam_id,))
            enfants = [r[0] for r in cur.fetchall()]

            for child_id in enfants:
                # Vérifier si l'enfant est déjà lié à la famille conservée
                cur.execute(
                    "SELECT 1 FROM family_children WHERE family_id=? AND child_id=?",
                    (fam_a_garder, child_id)
                )
                deja_lie = cur.fetchone() is not None

                if apply_changes:
                    if not deja_lie:
                        cur.execute(
                            "INSERT INTO family_children (family_id, child_id) VALUES (?, ?)",
                            (fam_a_garder, child_id)
                        )
                        enfants_reassignes += 1
                    cur.execute(
                        "DELETE FROM family_children WHERE family_id=? AND child_id=?",
                        (fam_id, child_id)
                    )
                else:
                    action = "ignoré (déjà lié)" if deja_lie else "à réassigner"
                    print(f"     enfant id={child_id} : {action}")

            if apply_changes:
                cur.execute("DELETE FROM families WHERE id=?", (fam_id,))
                familles_supprimees += 1

    print("\n" + "=" * 50)
    print(f"Total doublons détectés : {doublons_total}")

    if not apply_changes:
        print("\n⚠️  Mode DRY-RUN : aucune modification effectuée.")
        print("Relancez avec --apply pour appliquer les changements.")
        conn.close()
        return

    # Sauvegarde avant commit (déjà faite avant ouverture, voir main())
    conn.commit()
    conn.close()

    print(f"✅ Enfants réassignés : {enfants_reassignes}")
    print(f"✅ Familles en double supprimées : {familles_supprimees}")


def main():
    if len(sys.argv) < 2:
        print("Usage : python nettoyer_familles_dupliquees.py /chemin/vers/genealogie.db [--apply]")
        sys.exit(1)

    db_path = sys.argv[1]
    apply_changes = "--apply" in sys.argv

    if apply_changes:
        backup_path = db_path + ".bak"
        shutil.copy2(db_path, backup_path)
        print(f"💾 Sauvegarde créée : {backup_path}")

    nettoyer(db_path, apply_changes=apply_changes)


if __name__ == "__main__":
    main()
