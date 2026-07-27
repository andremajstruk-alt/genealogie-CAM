"""
À intégrer dans classDBMigrations.py — Migration version 11.
==============================================================

Contexte : évolution de la table `places` pour supporter une adresse
structurée (rue, code postal, ville, pays) en complément du champ `nom`
existant (qui reste l'affichage principal partout dans l'application).

Aucune donnée existante n'est modifiée : les nouvelles colonnes sont
nullable et restent vides pour les lieux déjà en base (pas de parsing
automatique du nom existant — choix délibéré). Elles se complètent
manuellement, lieu par lieu, via la nouvelle fenêtre FenetreEditionLieu.

------------------------------------------------------------------
À AJOUTER dans classDBMigrations.py :
------------------------------------------------------------------

def migration_11(cursor):
    \"\"\"Version 11 — Ajout adresse structurée dans places (rue, code_postal, ville, pays).\"\"\"
    for col, defn in [
        ("rue",         "TEXT"),
        ("code_postal", "TEXT"),
        ("ville",       "TEXT"),
        ("pays",        "TEXT"),
    ]:
        try:
            cursor.execute(f"ALTER TABLE places ADD COLUMN {col} {defn}")
        except Exception:
            # Colonne déjà présente (migration déjà appliquée, ou base
            # construite directement avec le nouveau schéma) -> on ignore.
            pass

MIGRATIONS[11] = migration_11
SCHEMA_VERSION = 11

------------------------------------------------------------------
Notes
------------------------------------------------------------------
- Si votre moteur de migration utilise un nom de variable différent
  pour le dict des migrations (pas "MIGRATIONS"), adaptez la dernière
  ligne en conséquence — gardez la même logique : enregistrer la
  fonction sous la clé 11 et faire passer SCHEMA_VERSION à 11.
- Le `try/except` autour de chaque ALTER TABLE est défensif : si la
  table `places` n'existait pas encore du tout (base totalement vierge,
  jamais passée par init_db), il faudra que cette migration s'exécute
  après celle qui crée `places` (cf. import_gedcomV5._migration_douce,
  qui crée déjà `places` par sécurité — mais le schéma "officiel" de
  référence reste la chaîne de migrations versionnées).
- Aucun script de backfill n'est fourni : conformément à votre choix,
  les champs structurés des lieux déjà en base restent vides et se
  complètent manuellement via la fenêtre de détail du lieu (bouton
  "Lieu" dans la fenêtre d'édition d'événement, ou plus tard depuis le
  futur menu de gestion des lieux).
"""
