import pdfplumber
import re
import json
import pandas as pd

# ==========================================================
#  CONFIGURATION
# ==========================================================

SENTENCE_MAP = {
    "sentence1": "M", "Sentence1": "M",
    "sentence2": "WM", "Sentence2": "WM",
    "sentence3": "F", "Sentence3": "F",
    "sentence4": "WF", "Sentence4": "WF",
    "sentence5": "Couple", "Sentence5": "Couple",
    "sentence6": "WCouple", "Sentence6": "WCouple",
}

# ==========================================================
#  EXTRACTION PDF -> EXCEL + JSON
# ==========================================================

def extract_cft_pdf(pdf_path, excel_out="cft_phrases.xlsx"):
    """
    Lit un PDF CFT (3 colonnes : ref, anglais, français)
    et produit :
      - un Excel structuré
      - deux fichiers JSON (anglais / français)
    """

    data_rows = []

    # --- 1️⃣ Lecture structurée du PDF
    with pdfplumber.open(pdf_path) as pdf:
        for page_num, page in enumerate(pdf.pages, start=1):
            tables = page.extract_tables()
            print(f"page= {page} et tables = {len(tables)}")
            for table in tables:
                for row in table:
                    if not row or len(row) < 3:
                        print("no row or len(row)<3")
                        continue
                    col1, col2, col3 = [c.strip() if c else "" for c in row[:3]]
                    data_rows.append((col1, col2, col3))

    # --- 2️⃣ Fusion des lignes "Null" (continuation)
    merged = []
    for row in data_rows:
        ref, en, fr = row
        if ref and ref.lower() != "null":
            merged.append({"ref": ref, "en": en, "fr": fr})
        elif merged:
            merged[-1]["en"] += " " + en
            merged[-1]["fr"] += " " + fr

    # --- 3️⃣ Extraction du code GEDCOM et du type de phrase
    result = []
    for row in merged:
        ref_text = row["ref"]
        m = re.match(r"(\d+)([A-Z]+)\s+(.*)", ref_text)
        if not m:
            continue
        ref_num, code, label = m.groups()

        if int(ref_num) < 214000:  # table à partir de 214
            continue

        sentence_type = None
        for key, val in SENTENCE_MAP.items():
            if key.lower() in label.lower():
                sentence_type = val
                break

        result.append({
            "code": code,
            "ref": int(ref_num),
            "label": label,
            "type": sentence_type,
            "en": row["en"].strip(),
            "fr": row["fr"].strip()
        })

    # --- 4️⃣ Export Excel
    #df = pd.DataFrame(result)
    #df = df[["code", "type", "en", "fr", "ref", "label"]]
    #df.to_excel(excel_out, index=False)
    #print(f"✅ Fichier Excel exporté : {excel_out}")

    # --- 5️⃣ Export JSON
    en_dict = {}
    fr_dict = {}

    for r in result:
        key = f"{r['code']}_{r['type'] or 'UNK'}"
        en_dict[key] = r["en"]
        fr_dict[key] = r["fr"]

    with open("cft_en.json", "w", encoding="utf-8") as f:
        json.dump(en_dict, f, ensure_ascii=False, indent=2)

    with open("cft_fr.json", "w", encoding="utf-8") as f:
        json.dump(fr_dict, f, ensure_ascii=False, indent=2)

    print("✅ Fichiers JSON créés : cft_en.json / cft_fr.json")

# ==========================================================
#  CONVERSION INVERSE : EXCEL -> JSON
# ==========================================================

def excel_to_json(excel_path):
    """
    Recharge un fichier Excel CFT modifié et reconstruit
    les deux JSON (anglais et français)
    """
    df = pd.read_excel(excel_path)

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

    with open("cft_en.json", "w", encoding="utf-8") as f:
        json.dump(en_dict, f, ensure_ascii=False, indent=2)

    with open("cft_fr.json", "w", encoding="utf-8") as f:
        json.dump(fr_dict, f, ensure_ascii=False, indent=2)

    print(f"✅ JSON mis à jour à partir de {excel_path}")

# ==========================================================
#  UTILISATION
# ==========================================================

if __name__ == "__main__":
    # --- Étape 1 : extraction depuis le PDF
    pdf_path = r"C:\PERSO\genealogie\CAM\Dev\locals\langage_FR_CFT.pdf"
    extract_cft_pdf(pdf_path)

    # --- Étape 2 (facultative) : après modification Excel
    # excel_to_json("cft_phrases.xlsx")

