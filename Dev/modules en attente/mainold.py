from ast import main
from Dev.modules.saisie_donneesV2 import save_data, ouvrir_saisie
from Dev.modules.recherche import rechercher_personne
from Dev.modules.affichage import afficher_individu
from Dev.modules.init_db import create_database
from Dev.modules.module13mainframe import main

print("🚀 Application GeneaChronique lancée main.py")

if __name__ == "__main__":
    # Initialiser la base au lancement
    create_database()
    print("Base initialisée.main.py")
# Exemple d'appels pour tester
main()
# ouvrir_saisie()
#save_data("Jean Dupont")
#rechercher_personne("Dupont")
afficher_individu(1)
