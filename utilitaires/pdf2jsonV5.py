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
# version lowercase pour lookup simple
SENTENCE_MAP_LC = {k.lower(): v for k, v in SENTENCE_MAP.items()}


# ----------------------------
# Utilitaires
# ----------------------------
def _parse_ref(ref_text):
    """
    Parse une colonne ref type "400291EDUC Sentence1" et retourne
    (ref_num:int, code:str, label:str) ou (None, None, None) si non reconnu.
    """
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
    Si text contient anglais + français concaténés (ex: "English. Français."),
    on split sur le premier point (.) et renvoie (en, fr).
    Si pas de séparation détectée, retourne (text, "").
    On utilise re.split sur (?<=\.)\s+ pour garder le point dans la phrase.
    """
    if not text:
        return "", ""
    # Normalise espaces
    t = " ".join(text.split()).strip()
    parts = re.split(r'(?<=\.)\s+', t)
    parts = [p.strip() for p in parts if p.strip()]
    if len(parts) >= 2:
        en = parts[0]
        fr = " ".join(parts[1:])
        return en, fr
    else:
        return t, ""


# ----------------------------
# Fonction principale : PDF -> Excel + JSON
# ----------------------------
def pdf_to_cft_json(pdf_path, excel_out="cft_phrases.xlsx", json_en="cft_en.json", json_fr="cft_fr.json"):
    """
    Extrait les phrases CFT depuis le PDF et produit :
      - un Excel listant code/type/en/fr/ref/label
      - deux JSON (anglais / français) avec clés CODE_TYPE
    Le code gère 2 modes :
      - si pdfplumber détecte des tables (3 colonnes) : on les utilise et fusionne les lignes Null
      - sinon : fallback sur extraction texte (détection des lignes débutant par '400' et concat)
    """
    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        raise FileNotFoundError(pdf_path)

    rows = []  # tuples (col1, col2, col3) brutes parcourues dans l'ordre du document
    used_table_mode = False

    with pdfplumber.open(str(pdf_path)) as pdf:
        for page in pdf.pages:
            # 1) Tentative table extraction
            tables = page.extract_tables()
            if tables:
                used_table_mode = True
                for table in tables:
                    for row in table:
                        # Normalise la ligne : on veut au moins 3 colonnes (ou '' si manquante)
                        if not row:
                            continue
                        # assure 3 colonnes
                        while len(row) < 3:
                            row.append("")
                        col1, col2, col3 = (row[0] or "", row[1] or "", row[2] or "")
                        rows.append((col1.strip(), col2.strip(), col3.strip()))
            else:
                # si pas de table, on fera fallback texte ci-dessous
                pass

        # Si aucune table trouvée sur TOUT le document, on fallback à la lecture par lignes
        if not used_table_mode:
            rows = []
            for page in pdf.pages:
                text = page.extract_text() or ""
                for raw_line in text.splitlines():
                    line = raw_line.rstrip("\n").rstrip("\r")
                    # On tente de découper en 3 colonnes si la ligne commençe par 400...
                    # On conserve le raw_line complet dans la 3e colonne si pas de split fiable.
                    if line.strip().startswith("400"):
                        # split en 3 morceaux max : idcode, sentence_label, reste
                        parts = line.strip().split(" ", 2)
                        col1 = ""
                        col2 = ""
                        col3 = ""
                        if len(parts) >= 1:
                            col1 = parts[0]
                        if len(parts) >= 2:
                            col2 = parts[1]
                        if len(parts) >= 3:
                            # le reste peut contenir la phrase ou la partie de phrase
                            col3 = parts[2]
                        rows.append((col1 + (" " + col2 if col2 else ""), col3, ""))  # on met la phrase en col2 (anglais+fr)
                    else:
                        # continuation : on met la ligne dans la 2e colonne (anglais) si possible,
                        # sinon dans la 3e pour marquer la continuation francais (on fusionnera ensuite)
                        rows.append(("", line.strip(), ""))

    # ----------------------------
    # Merge des lignes "Null" ou vides de la 1ère colonne -> continuation
    # ----------------------------
    merged = []
    for col1, col2, col3 in rows:
        first = (col1 or "").strip()
        en = (col2 or "").strip()
        fr = (col3 or "").strip()

        if not first or first.lower() == "null":
            # continuation of previous
            if not merged:
                # pas de ligne précédente => ignore
                continue
            if en:
                # Append with space (préserver si la précédente vide)
                if merged[-1]["en"]:
                    merged[-1]["en"] += " " + en
                else:
                    merged[-1]["en"] = en
            if fr:
                if merged[-1]["fr"]:
                    merged[-1]["fr"] += " " + fr
                else:
                    merged[-1]["fr"] = fr
        else:
            # nouvelle ligne
            merged.append({"ref_raw": first, "en": en or "", "fr": fr or ""})

    # ----------------------------
    # Après fusion, parser chaque ligne : extraire numéro, code, label, type et séparer en/fr si nécessaire
    # ----------------------------
    result_rows = []  # dicts with keys: code,type,en,fr,ref,label
    for item in merged:
        ref_raw = item["ref_raw"]
        ref_num, code, label = _parse_ref(ref_raw)
        if ref_num is None:
            # pas de format reconnu => skip
            continue

        # On ne s'intéresse aux "sentenceN" uniquement
        label_lower = (label or "").lower()
        sentence_match = re.search(r"sentence\s*(\d+)", label_lower, re.I)
        if not sentence_match:
            # skip headers (ex: "Standard Event ..." etc.)
            continue
        n = sentence_match.group(1)
        sentence_key = f"sentence{n}"
        sentence_type = SENTENCE_MAP_LC.get(sentence_key.lower(), None)

        # récupération des textes
        en_text = item.get("en", "").strip()
        fr_text = item.get("fr", "").strip()

        # si la colonne fr est vide mais en contient EN+FR concaténés -> split
        if (not fr_text) and en_text:
            e, f = _split_combined_en_fr(en_text)
            # si on a bien split en deux parties, on les prend
            if f:
                en_text, fr_text = e, f

        # si la colonne en est vide mais fr contient les deux (rare) -> split inverse
        if (not en_text) and fr_text:
            e, f = _split_combined_en_fr(fr_text)
            if f:
                en_text, fr_text = e, f

        # final cleanup
        en_text = en_text.strip()
        fr_text = fr_text.strip()

        result_rows.append({
            "code": code,
            "type": sentence_type or "UNK",
            "en": en_text,
            "fr": fr_text,
            "ref": ref_num,
            "label": label
        })

    # ----------------------------
    # Export Excel
    # ----------------------------
    if result_rows:
        df = pd.DataFrame(result_rows)
        df = df[["code", "type", "en", "fr", "ref", "label"]]
        df.to_excel(excel_out, index=False)
        print(f"✅ Excel exporté : {excel_out}")
    else:
        print("⚠️ Aucune ligne résultat trouvée après parsing. Vérifie le PDF / l'extraction table/text.")

    # ----------------------------
    # Export JSON
    # ----------------------------
    en_dict = {}
    fr_dict = {}
    for r in result_rows:
        key = f"{r['code']}_{r['type']}"
        en_dict[key] = r["en"]
        fr_dict[key] = r["fr"]

    with open(json_en, "w", encoding="utf-8") as f:
        json.dump(en_dict, f, ensure_ascii=False, indent=2)
    with open(json_fr, "w", encoding="utf-8") as f:
        json.dump(fr_dict, f, ensure_ascii=False, indent=2)

    print(f"✅ JSON créés : {json_en} / {json_fr} (total {len(result_rows)} phrases traitées)")
    return result_rows


# ----------------------------
# Fonction inverse : Excel -> JSON
# ----------------------------
def excel_to_json(excel_path, json_en="cft_en.json", json_fr="cft_fr.json"):
    """
    Recharge un Excel (colonnes : code, type, en, fr, ref, label) et reconstruit les 2 JSON.
    Utilisé pour mettre à jour les JSON après édition Excel.
    """
    excel_path = Path(excel_path)
    if not excel_path.exists():
        raise FileNotFoundError(excel_path)

    df = pd.read_excel(str(excel_path), dtype=str).fillna("")
    en_dict = {}
    fr_dict = {}
    for _, row in df.iterrows():
        code = str(row.get("code", "")).strip()
        type_ = str(row.get("type", "")).strip() or "UNK"
        en = str(row.get("en", "")).strip()
        fr = str(row.get("fr", "")).strip()
        if not code:
            continue
        key = f"{code}_{type_}"
        en_dict[key] = en
        fr_dict[key] = fr

    with open(json_en, "w", encoding="utf-8") as f:
        json.dump(en_dict, f, ensure_ascii=False, indent=2)
    with open(json_fr, "w", encoding="utf-8") as f:
        json.dump(fr_dict, f, ensure_ascii=False, indent=2)

    print(f"✅ JSON mis à jour depuis {excel_path} : {json_en} / {json_fr}")


# ----------------------------
# Exemple d'utilisation
# ----------------------------
if __name__ == "__main__":
    # modifier le chemin vers ton PDF
    pdf_path = r"C:\PERSO\genealogie\CAM\Dev\locals\langage_FR_CFT.pdf"
    pdf_to_cft_json(pdf_path, excel_out="cft_phrases.xlsx", json_en="cft_en.json", json_fr="cft_fr.json")

    # Après retouches dans Excel, exécuter :
    # excel_to_json("cft_phrases.xlsx")

