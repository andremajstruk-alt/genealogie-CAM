import pandas as pd
import json
from pathlib import Path

def excel_to_json(file_path: str, output_path: str = None, lang: str = "fr"):
    """
    Convertit un fichier Excel contenant les templates CFT en JSON structuré.
    
    :param file_path: Chemin vers le fichier Excel (avec colonnes ref_raw, code, label, en, fr)
    :param output_path: (optionnel) Chemin du fichier JSON de sortie
    :param lang: "fr" ou "en" selon la colonne à exporter
    :return: Dictionnaire JSON
    """
    df = pd.read_excel(file_path, dtype=str).fillna("")
    result = {}

    for _, row in df.iterrows():
        code = row.get("code", "").strip()
        label = row.get("label", "").strip()
        text = row.get(lang, "").strip()

        if not code:
            continue

        # Initialisation du bloc GEDCOM
        if code not in result:
            result[code] = {}

        # Label = type de phrase
        if label.lower().startswith("standard event"):
            result[code]["Standard Event"] = text
        elif label.lower().startswith("sentence"):
            # Mappe sentenceX vers M / WM / F / WF / couple / Wcouple
            mapping = {
                "sentence1": "M",
                "sentence2": "WM",
                "sentence3": "F",
                "sentence4": "WF",
                "sentence5": "couple",
                "sentence6": "Wcouple"
            }
            key = mapping.get(label.lower(), label)
            result[code][key] = text

    if output_path:
        Path(output_path).write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")

    return result

