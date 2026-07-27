import pdfplumber
import json
import re
import pandas as pd


sentence_map = {
    "sentence1": "M",
    "sentence2": "WM",
    "Sentence3": "F",
    "sentence4": "WF",
    "Sentence5": "Couple",
    "sentence6": "WCouple"    
}

def pdf_to_multilang_json(pdf_path, json_en, json_fr):
    """
    Lit un PDF contenant sur chaque ligne l'anglais suivi du français
    et produit deux JSON séparés.
    """
    data_en = {}
    data_fr = {}
    current_key = None

    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            if page.page_number < 110 :
                continue
            table_settings = {
                "vertical_strategy": "explicit",  # Utiliser les lignes explicites
                "horizontal_strategy": "text",
                "explicit_vertical_lines": [1, 113, 193, 367, 600],  # Coordonnées x
            }

            tableau = page.find_table(table_settings=table_settings)

            if tableau:
                #table = tableau[0]
               # df= table.to_pandas()
                # Méthode 1 : Extract basique
                data = tableau.extract()
               #  df=tableau.to_pandas()
                # print(f"Toutes les données de la page {page.page_number}:", data)
                print(f"Première ligne de la page {page.page_number}:", data[0:5])
                print(f"Cellule [2,1]de la page {page.page_number}:", data[2][1])
                #print(f"la version pendas: {df}")
       # im = page.to_image()
    
        # Dessiner des lignes verticales pour tester
       # im.draw_vlines([113, 193, 367], stroke="red", stroke_width=2)
    
        # Sauvegarder ou afficher
       # im.save("test_lines.png")

            
if __name__ == "__main__":
    # modifier le chemin vers ton PDF
    pdf_path = r"C:\PERSO\genealogie\CAM\Dev\locals\langage_FR_CFT.pdf"
    pdf_to_multilang_json(pdf_path, json_en="cft_en.json", json_fr="cft_fr.json")
    #pdf_to_multilang_json(pdf_path, excel_out="cft_phrases.xlsx", json_en="cft_en.json", json_fr="cft_fr.json")
    # Après retouches dans Excel, exécuter :
    # excel_to_json("cft_phrases.xlsx")