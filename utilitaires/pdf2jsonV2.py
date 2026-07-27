import PyPDF2
import re

def extract_cft_sentences(pdf_path):
    """
    Lit un PDF CFT et retourne deux listes :
    - phrases en anglais
    - phrases dans l'autre langue
    Le découpage se fait sur le point et corrige les retours à la ligne.
    """

    sentences_en = []
    sentences_other = []

    # 1️⃣ Lecture du PDF
    with open(pdf_path, 'rb') as f:
        reader = PyPDF2.PdfReader(f)
        full_text = ""
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                full_text += page_text + " "

    # 2️⃣ Normalisation : fusion des retours à la ligne dans une phrase
    full_text = full_text.replace('\n', ' ').replace('\r', ' ')
    full_text = ' '.join(full_text.split())  # supprime espaces multiples

    # 3️⃣ Découpage en phrases par le point
    raw_sentences = re.split(r'(?<=\.)\s+', full_text)

    # 4️⃣ Filtrage : enlever les lignes vides et lignes non-phrases
    raw_sentences = [s.strip() for s in raw_sentences if s.strip()]

    # 5️⃣ Séparation en anglais / autre langue selon schéma constant
    for i, s in enumerate(raw_sentences):
        # On suppose que chaque phrase anglaise est suivie de la phrase dans l'autre langue
        if i % 2 == 0:
            sentences_en.append(s)
        else:
            sentences_other.append(s)

    return sentences_en, sentences_other

# ---------------------------
# Exemple d'utilisation
# ---------------------------

pdf_path = "exemple_cft.pdf"
sentences_en, sentences_other = extract_cft_sentences(pdf_path)

print("Phrases en anglais :")
for s in sentences_en[:5]:
    print("-", s)

print("\nPhrases dans l'autre langue :")
for s in sentences_other[:5]:
    print("-", s)

