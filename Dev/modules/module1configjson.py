import os
import json

CONFIG_FILE = "config.json"

def charger_config(clef, default=None):
    """Récupère la valeur associée à clef depuis le JSON, ou default si non trouvée"""
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            try:
                data = json.load(f)
            except json.JSONDecodeError:
                data = {}
        return data.get(clef, default)
    return default

def sauvegarder_config(clef, valeur):
    """Sauvegarde la valeur associée à clef dans le JSON (sans effacer les autres clefs)"""
    data = {}
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            try:
                data = json.load(f)
            except json.JSONDecodeError:
                data = {}

    data[clef] = valeur  # mise à jour / ajout

    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


# ---------- Fonctions profil complet ----------

def sauvegarder_profil(base_active, person_id, largeur, hauteur):
    """Sauvegarde toutes les infos utiles d'un seul coup"""
    profil = {
        "base_active": base_active,
        "dernier_id": person_id,
        "fenetre_largeur": largeur,
        "fenetre_hauteur": hauteur
    }
    sauvegarder_config("profil", profil)

def charger_profil(default=None):
    """Charge le profil complet (renvoie dict)"""
    return charger_config("profil", default=default or {})

