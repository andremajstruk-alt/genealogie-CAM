import json
import os

# Charge les templates d'une langue
def load_templates(lang="fr"):
    path = os.path.join(r"locals", f"events_{lang}.json")
    if not os.path.exists(path):
        raise FileNotFoundError(f"Fichier de langue {path} introuvable")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

# Rend une phrase à partir d'un template
def render_event(templates, event_type, data, gender=None):
    # print(templates)
    
    if event_type != "parents_intro":
        event_type = str(event_type)[:4]
        event_type = event_type.upper()
        tpl = templates.get(event_type)
    else:
        
        evenement = str(event_type.upper())
        tpl = templates.get(evenement)
        print (tpl, evenement, type(evenement))
        tpl2 = templates.get('BIRT')
        print(f"TPL2 = {tpl2}")
    if tpl is None:
        return f"[Aucun template pour {event_type}]"

    # si plusieurs gabarits par genre
    if isinstance(tpl, dict) and gender in tpl:
        tpl = tpl[gender]
    print(f"dans render tpl = {tpl} pour un event = {event_type}")
   # return tpl.format(**data)
    return tpl

