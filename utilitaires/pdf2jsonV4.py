import pdfplumber
import re
import json
import pandas as pd
from pathlib import Path

# ----------------------------
# Configuration / mapping
# ----------------------------
SENTENCE_MAP = {
    "sentence1": "M",
    "sentence2": "WM",
    "sentence3": "F",
    "sentence4": "WF",
    "sentence5": "Couple",
    "sentence6": "WCouple",
}
SENTENCE_MAP_LC = {k.lower(): v for k, v in SENTENCE_MAP.items()}


# ----------------------------
# Fonctions utilitaires
# ----------------------------
def _parse_ref(ref_text):
    """Extrait (numéro, code, label) depuis la colonne référence."""
    if not ref_text:
        return None, None, None
    ref_text = ref_text.strip()
    m = re.match(r"^(\d+)([A-Z]+)\s*(.*)$", ref_text)
    if not m:
        return None, None, None
    ref_num = int(m.group(1))
    code = m.group(2)
    label = (m.group(3) or "").strip()
    return ref_num, code, label


def _split_combined_en_fr(text):
    """
    Si texte contient anglais + français concaténés ("English. Français."),
    on split sur le premier point (.) pour séparer les deux langues.
    """
    if not text:
        return "", ""
    t = " ".join(text.split()).strip()
    parts = re.split(r'(?<=\.)\s+', t)
    if len(parts) >= 2:
        en = parts[0].strip()
        fr = " ".join(parts[1:]).strip()
        return en, fr
    else:
        return t, ""


# ----------------------------
# Fonction principale
# ----------------------------
def pdf_to_cft_json(
    pdf_path,
    excel_out="cft_phrases.xlsx",
    json_en="cft_en.json",
    json_fr="cft_fr.json",
    debug=False,
):
    """
    Extrait les phrases CFT depuis un PDF et produit :
      - un Excel listant code/type/en/fr/ref/label
      - deux JSON (anglais / français)
    Gère :
      ✅ fusion des lignes 'Null'
      ✅ séparation anglais / français
      ✅ inclusion des headers "Standard Event ..."
      ✅ export debug (raw + fusion + parsing)
    """
    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        raise FileNotFoundError(pdf_path)

    rows = []
    used_table_mode = False

    with pdfplumber.open(str(pdf_path)) as pdf:
        for page in pdf.pages:
            tables = page.extract_tables()
            if tables:
                used_table_mode = True
                for table in tables:
                    for row in table:
                        if not row:
                            continue
                        while len(row) < 3:
                            row.append("")
                        col1, col2, col3 = (row[0] or "", row[1] or "", row[2] or "")
                        rows.append((col1.strip(), col2.strip(), col3.strip()))
            else:
                text = page.extract_text() or ""
                for raw_line in text.splitlines():
                    if raw_line.strip():
                        rows.append((raw_line.strip(), "", ""))

    # --- Ignore les lignes avant la première référence "400..."
    start_index = 0
    for i, (col1, _, _) in enumerate(rows):
        if col1.strip().startswith("400"):
            start_index = i
            break
    rows = rows[start_index:]

    if debug:
        with open("debug_raw_rows.json", "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=2)
        print(f"🩵 Debug : {len(rows)} lignes brutes enregistrées dans debug_raw_rows.json")

    # --- Fusion des lignes "Null" / continuation
    merged = []
    for col1, col2, col3 in rows:
        first = (col1 or "").strip()
        en = (col2 or "").strip()
        fr = (col3 or "").strip()

        if not first or first.lower() == "null":
            if not merged:
                continue
            if en:
                merged[-1]["en"] += (" " + en).strip()
            if fr:
                merged[-1]["fr"] += (" " + fr).strip()
        else:
            merged.append({"ref_raw": first, "en": en, "fr": fr})

    if debug:
        with open("debug_merged_rows.json", "w", encoding="utf-8") as f:
            json.dump(merged, f, ensure_ascii=False, indent=2)
        print(f"🩵 Debug : {len(merged)} lignes fusionnées enregistrées dans debug_merged_rows.json")

    # --- Parsing final
    result_rows = []
    for item in merged:
        ref_raw = item["ref_raw"]
        ref_num, code, label = _parse_ref(ref_raw)
        if ref_num is None:
            continue

        # On garde tout à partir de "400..."
        if ref_num < 400000:
            continue

        # Détection SentenceN
        label_lower = (label or "").lower()
        sentence_match = re.search(r"sentence\s*(\d+)", label_lower, re.I)
        if sentence_match:
            n = sentence_match.group(1)
            sentence_key = f"sentence{n}"
            sentence_type = SENTENCE_MAP_LC.get(sentence_key.lower(), "UNK")
        else:
            sentence_type = "HEADER"

        en_text = item["en"].strip()
        fr_text = item["fr"].strip()

        if not fr_text and en_text:
            e, f = _split_combined_en_fr(en_text)
            if f:
                en_text, fr_text = e, f

        result_rows.append(
            {
                "code": code,
                "type": sentence_type,
                "en": en_text,
                "fr": fr_text,
                "ref": ref_num,
                "label": label,
            }
        )

    if debug:
        with open("debug_parsed_rows.json", "w", encoding="utf-8") as f:
            json.dump(result_rows, f, ensure_ascii=False, indent=2)
        print(f"🩵 Debug : {len(result_rows)} lignes parsées enregistrées dans debug_parsed_row_

