# Dev/modules/__init__.py

# --- Imports centralisés ---
from .module1configjson import *
from .classDB3 import DB
from .classGroupeFamilial import GroupeFamilial
from .module12recherche import FenetreRecherche
from .import_gedcomV5 import import_gedcom, ouvrir_gedcom
from .moduleongletascendant import OngletAscendants
from .module2arbredecendant import OngletDescendants
from .module3ascendantgraphique import CanvasAscendants
from .module4descendantgraphique import CanvasDescendants
from .ongletchronique import OngletChronique
from .ClassPerson import Person
from .classFamily import Family
from .choixlangue import changer_langue
from .classFenetreEditionIndividu2 import FenetreEditionIndividu
from .classGestionEvenements import GestionEvenements
from .classFenetreEditionEvenement import FenetreEditionEvenement


# --- Optionnel : version centralisée ---
__version__ = "1.0"

# --- Contrôle de l'import public ---
__all__ = [
    "DB",
    "GroupeFamilial",
    "FenetreRecherche",
    "import_gedcom",
    "ouvrir_gedcom",
    "OngletAscendants",
    "OngletDescendants",
    "CanvasAscendants",
    "CanvasDescendants",
    "OngletChronique",
    "Person",
    "Family",
    "charger_config",
    "sauvegarder_config",
    "charger_profil",
    "sauvegarder_profil",
    "changer_langue",
    "FenetreEditionIndividu",
    "GestionEvenements",
    "FenetreEditionEvenement",
        
]
