# modules/chronique_render.py
"""
Rendu partagé d'une phrase de chronique pour UN événement.
==============================================================

Objectif
--------
Factoriser la logique de rendu (templates JSON multilingues + moteur
template1.render_cft_chronicle) afin qu'elle soit identique :
  - dans l'onglet "Chronique" (vue globale de toute la vie de la personne),
  - dans la fenêtre d'édition d'un événement (aperçu temps réel du champ
    "Chronique" pour CET événement particulier).

Principe retenu (pour l'instant) : rendu 100% automatique via templates.
Aucun texte de chronique n'est stocké en base ; il est recalculé à chaque
affichage à partir des données de l'événement (date, lieu, divers...).

Si on décide plus tard de permettre un texte figé/validé par l'utilisateur,
c'est ICI qu'il faudra ajouter le point de bascule (texte stocké vs calculé).
"""

from typing import Optional

from locals.templates import load_templates, render_event
from locals.template1 import render_cft_chronicle
from modules.module2fctdate import get_weekday


# ==============================================================================
#  CACHE DES TEMPLATES (évite de relire le JSON à chaque appel)
# ==============================================================================
_templates_cache: dict[str, dict] = {}


def get_templates(lang: str = "fr") -> dict:
    """Charge (et met en cache) les templates de chronique pour une langue."""
    if lang not in _templates_cache:
        _templates_cache[lang] = load_templates(lang)
    return _templates_cache[lang]


def invalider_cache_templates(lang: Optional[str] = None) -> None:
    """Utile si les fichiers JSON de templates sont modifiés en cours de session."""
    if lang is None:
        _templates_cache.clear()
    else:
        _templates_cache.pop(lang, None)


# ==============================================================================
#  CONSTRUCTION DE LA PHRASE
# ==============================================================================

def construire_phrase_event(
    event_code: str,
    date: Optional[str] = None,
    place_nom: Optional[str] = None,
    divers_texte: Optional[str] = None,
    first_name: str = "",
    last_name: str = "",
    gender: str = "U",
    lang: str = "fr",
) -> str:
    """
    Construit la phrase de chronique pour un événement donné.

    Paramètres
    ----------
    event_code   : code GEDCOM ou personnalisé de l'événement (ex: "BIRT", "MARR")
    date         : date de l'événement (texte brut, format GEDCOM ou libre)
    place_nom    : nom du lieu (déjà résolu, ex: depuis places.nom)
    divers_texte : texte des informations diverses (déjà résolu, ex: misc_data.texte)
    first_name   : prénom de la personne concernée
    last_name    : nom de la personne concernée
    gender       : 'M' / 'F' / 'U' — utilisé pour le choix du gabarit et les accords
    lang         : langue des templates ("fr", "en", "pl", ...)

    Retourne
    --------
    str : phrase de chronique prête à l'affichage, ou message d'erreur explicite
          entre crochets si le template est introuvable / le rendu échoue.
    """
    if not event_code:
        return "(aucun type d'événement défini)"

    templates = get_templates(lang)

    data = {
        "%NP": first_name or "",
        "%NN": (last_name or "").upper(),
        "%WD": get_weekday(date, lang, False) if date else "",
        "%D":  date or "",
        "%P":  place_nom or "",
        "%S":  divers_texte or "",
    }

    try:
        tpl = render_event(templates, event_code, data, gender=gender)
        return render_cft_chronicle(tpl, data, gender)
    except Exception as e:
        return f"[Erreur rendu événement {event_code} : {e}]"
