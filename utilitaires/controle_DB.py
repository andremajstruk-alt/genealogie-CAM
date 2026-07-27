import sqlite3
import os
import sys

def diagnostic_db(db_path):
    """Affiche les tables et leurs colonnes dans une base SQLite"""
    if not os.path.exists(db_path):
        print(f"❌ Base introuvable : {db_path}")
        sys.exit(1)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    print(f"✅ Diagnostic de la base : {db_path}\n")

    # Liste des tables
    cur.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [t[0] for t in cur.fetchall()]
    if not tables:
        print("⚠️ Aucune table trouvée.")
    else:
        for table in tables:
            print(f"📌 Table : {table}")
            cur.execute(f"PRAGMA table_info({table});")
            cols = cur.fetchall()
            for col in cols:
                cid, name, ctype, notnull, dflt_value, pk = col
                print(f"   - {name} ({ctype}){' [PK]' if pk else ''}")
            print()

    conn.close()

if __name__ == "__main__":
    # Exemple d’utilisation : python db_diagnostic.py chemin/vers/base.db
    if len(sys.argv) < 2:
        print("Usage: python db_diagnostic.py chemin/vers/base.db")
        sys.exit(1)

    db_path = sys.argv[1]
    diagnostic_db(db_path)

