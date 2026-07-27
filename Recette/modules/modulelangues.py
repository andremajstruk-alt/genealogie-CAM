import json
import os

_current_language = "fr"
_phrases = {}

def charger_langue(langue: str):
    """Charge le fichier JSON correspondant à la langue."""
    global _current_language, _phrases
    chemin = os.path.join("locals", f"events_{langue}.json")
    if not os.path.exists(chemin):
        raise FileNotFoundError(f"Fichier de langue introuvable : {chemin}")
    with open(chemin, "r", encoding="utf-8") as f:
        _phrases = json.load(f)
    _current_language = langue

def generer_phrase(event_type: str, gender: str, **kwargs) -> str:
    """Retourne la phrase correspondant à l'événement et la langue chargée."""
    if not _phrases:
        charger_langue(_current_language)
    template = _phrases[event_type][gender]
    return template.format(**kwargs)

def langue_courante() -> str:
    return _current_language

def langues_disponibles() -> list[str]:
    """Renvoie la liste des codes de langues disponibles (fr, en, …)."""
    langs = []
    for nom_fichier in os.listdir("locals"):
        if nom_fichier.startswith("events_") and nom_fichier.endswith(".json"):
            code = nom_fichier[len("events_"):-len(".json")]
            langs.append(code)
    return langs

