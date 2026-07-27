import pdfplumber
import json
import re

sentence_map = {
    "sentence1": "M",
    "Sentence1": "M",
    "sentence2": "WM",
    "Sentence2": "WM",
    "sentence3": "F",
    "Sentence3": "F",
    "sentence4": "WF",
    "Sentence4": "WF",
    "sentence5": "Couple",
    "Sentence5": "Couple",
    "sentence6": "WCouple",
    "Sentence6": "WCouple",
}

def pdf_to_multilang_json(pdf_path, json_en, json_fr):
    """
    Lit un PDF contenant sur chaque ligne l'anglais suivi du français
    et produit deux JSON séparés.
    """
    data_en = {}
    data_fr = {}
    current_key = None
    inter=False
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if not text:
                continue
            if inter :
                words = page.extract_words()
            for raw_line in text.splitlines():
                if not raw_line.startswith("400") and inter == False:
                    print(f"row_line dans le while : {raw_line}")
                    continue
                inter = True

                print (f"raw_line = {raw_line}")
                line = raw_line.strip()

                if not line.startswith("400"):
                    # continuation de la phrase précédente
                    if current_key:
                        data_en[current_key[0]][current_key[1]] += " " + line
                        data_fr[current_key[0]][current_key[1]] += " " + line
                    continue

                # Exemple: 400001BIRT Sentence1 %N was born... %N est né...
                parts = line.split(" ", 2)
                if len(parts) < 3:
                    continue

                idcode = parts[0].strip()  # 400001BIRT
                sentence_name = parts[1].strip()
                phrase_both = parts[2].strip()

                m = re.match(r"\d+(?P<ev>\D+)", idcode)
                if not m:
                    continue
                event_code = m.group("ev")

                mykey = sentence_map.get(sentence_name, sentence_name)

                # séparer anglais et français par la dernière occurrence de ' %N ' française
                # plus simple: on coupe au dernier ". %N " ou juste ". " puis on reprend
                # ici comme exemple: split sur " . %N est"
                # → à ajuster selon ton PDF réel
                match = re.search(r"(\.\s*)(%N|%W)", phrase_both)
                print(f"phrase_both= {phrase_both} et match = {match} ")
                if match:
                    # on prend avant le match = anglais ; après = français
                    idx = match.start()
                    eng = phrase_both[:idx].strip()
                    fr = phrase_both[idx:].strip()
                else:
                    # si pas trouvé, on met tout en anglais
                    eng = phrase_both
                    fr = phrase_both

                data_en.setdefault(event_code, {})[mykey] = eng
                data_fr.setdefault(event_code, {})[mykey] = fr
                current_key = (event_code, mykey)

    with open(json_en, "w", encoding="utf-8") as f:
        json.dump(data_en, f, indent=2, ensure_ascii=False)

    with open(json_fr, "w", encoding="utf-8") as f:
        json.dump(data_fr, f, indent=2, ensure_ascii=False)

    print(f"Export terminé : {json_en} et {json_fr}")

# Utilisation
pdf_to_multilang_json(r"C:\PERSO\genealogie\CAM\Dev\locals\langage_FR_CFT.pdf", "events_endeb.json", "events_frdeb.json")

