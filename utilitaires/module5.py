import pdfplumber
import json
import re

# Définition des limites de colonnes (en pixels)
COLS = [1, 113, 193, 367, 600]

# Traduction des types de phrases
SENTENCE_MAP = {
    "sentence1": "M", "Sentence1": "M",
    "sentence2": "WM", "Sentence2": "WM",
    "sentence3": "F", "Sentence3": "F",
    "sentence4": "WF", "Sentence4": "WF",
    "sentence5": "Couple", "Sentence5": "Couple",
    "sentence6": "WCouple", "Sentence6": "WCouple",
}

def classify_column(x0):
    """Retourne l'index de colonne en fonction de la position X du mot."""
    for i in range(len(COLS) - 1):
        if COLS[i] <= x0 < COLS[i + 1]:
            return i + 1
    return 4

def merge_lines(lines):
    """Fusionne les lignes sans référence (colonne1 vide) avec la précédente."""
    merged = []
    for line in lines:
        if line['col1']:  # nouvelle entrée
            merged.append(line)
        elif merged:
            # continuation : on concatène les phrases anglaises et françaises
            merged[-1]['col3'] += ' ' + line['col3'].strip()
            merged[-1]['col4'] += ' ' + line['col4'].strip()
    return merged

def pdf_to_json(pdf_path, json_en, json_fr):
    words_debug, lines_debug, parsed_debug = [], [], []
    data_en, data_fr = {}, {}

    start_processing = False
    current_event = None

    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            words = page.extract_words()
            words_debug.extend(words)
            
            # Regroupement des mots par ligne (par hauteur)
            lines_map = {}
            for w in words:
                y = round(w['bottom'], 1)
                lines_map.setdefault(y, []).append(w)
            
            for y, items in sorted(lines_map.items()):
                cols = {1: '', 2: '', 3: '', 4: ''}
                for w in items:
                    col_idx = classify_column(w['x0'])
                    cols[col_idx] += w['text'] + ' '

                line = {
                    'col1': cols[1].strip(),
                    'col2': cols[2].strip(),
                    'col3': cols[3].strip(),
                    'col4': cols[4].strip(),
                }
                lines_debug.append(line)

    # 1️⃣ Filtrage : ignorer avant la première ligne "400..."
    useful_lines = []
    found_400 = False
    for l in lines_debug:
        if not found_400 and l['col1'].startswith('400'):
            found_400 = True
        if found_400:
            useful_lines.append(l)

    # 2️⃣ Fusion des lignes continues
    merged = merge_lines(useful_lines)

    # 3️⃣ Parsing des données
    for line in merged:
        ref = line['col1']
        label = line['col2']
        en = line['col3'].strip()
        fr = line['col4'].strip()

        if not ref or not re.match(r'^400\d+', ref):
            continue

        # Extraire le code GEDCOM (ex: 400001BIRT → BIRT)
        m = re.match(r'^400\d+\s*([A-Z]+)', ref)
        if not m:
            continue
        event_code = m.group(1)

        # Si c'est un Standard Event
        if "Standard Event" in label:
            data_en.setdefault(event_code, {})["Standard Event"] = en.strip()
            data_fr.setdefault(event_code, {})["Standard Event"] = fr.strip()
            current_event = event_code
        else:
            # C’est une phrase sentenceX
            sentence_type = SENTENCE_MAP.get(label, label)
            if current_event:
                data_en.setdefault(current_event, {})[sentence_type] = en
                data_fr.setdefault(current_event, {})[sentence_type] = fr

        parsed_debug.append({
            "ref": ref,
            "event": event_code,
            "label": label,
            "en": en,
            "fr": fr
        })

    # Sauvegarde
    with open(json_en, "w", encoding="utf-8") as f:
        json.dump(data_en, f, indent=2, ensure_ascii=False)
    with open(json_fr, "w", encoding="utf-8") as f:
        json.dump(data_fr, f, indent=2, ensure_ascii=False)

    # Fichiers debug
    with open("debug_words.json", "w", encoding="utf-8") as f:
        json.dump(words_debug, f, indent=2, ensure_ascii=False)
    with open("debug_lines.json", "w", encoding="utf-8") as f:
        json.dump(lines_debug, f, indent=2, ensure_ascii=False)
    with open("debug_parsed.json", "w", encoding="utf-8") as f:
        json.dump(parsed_debug, f, indent=2, ensure_ascii=False)

    print(f"✅ Export terminé : {json_en} et {json_fr}")
    print(f"🩵 Debug : {len(words_debug)} mots, {len(lines_debug)} lignes, {len(parsed_debug)} phrases extraites")

# Exemple d’appel
pdf_to_json(
    r"C:\PERSO\genealogie\CAM\Dev\locals\langage_FR_CFT.pdf",
    "events_en.json",
    "events_fr.json"
)

