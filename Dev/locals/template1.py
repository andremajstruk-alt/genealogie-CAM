import re

def render_cft_chronicle(template, data, gender):
    """
    Génère des chroniques CFT naturelles à partir d'un template et d'un dictionnaire de données.
    
    Arguments :
    - template : str, template CFT avec placeholders classiques (%N, %D, %P, %A, %M, %S, %T)
                 et conditionnels (x{word})
    - data : dict, clés = placeholders classiques (%N, %D, %P, %A, %M, %S, %T, %F for father, %MOM for mother, %NP prénom, %NN nom, %WD weekday)
             valeurs = chaînes ou None

    Retour :
    - str : texte final avec remplacement complet et style naturel
    """
   
    # 0️⃣ Gestion du genre et sélection du template approprié
    if isinstance(template, dict):
        g = (gender or "U").upper()[0]
        template = template.get(g) or template.get("U") or ""

    # 1️⃣ Remplacement des placeholders classiques
    for key, value in data.items():
        template = template.replace(key, value or "")

    # 2️⃣ Remplacement conditionnel dynamique x{word} et x{mot_si|mot_sinon}
    pattern_cond = re.compile(r'([a-zA-Z])\{(.*?)\}')
    def conditional_replace(match):
        key = match.group(1).lower()
        contenu = match.group(2)
        placeholder_map = {
            "n": "%N", "d": "%D", "p": "%P", "a": "%A",
            "m": "%M", "s": "%S", "f": "%F", "o": "%MOM"
        }
        placeholder = placeholder_map.get(key, "")
        value = data.get(placeholder, "")

        # Nouvelle syntaxe : x{mot_si|mot_sinon}
        # -> mot_si si la donnée existe, mot_sinon si elle est absente
        if "|" in contenu:
            mot_si, mot_sinon = contenu.split("|", 1)
            return mot_si if value else mot_sinon

        # Syntaxe historique : x{mot} -> mot si la donnée existe, "" sinon
        return contenu if value else ""
    template = pattern_cond.sub(conditional_replace, template)

    # 3️⃣ Gestion prépositions automatiques
    if "%P" in data and data["%P"]:
        template = re.sub(r'\bp\{at\}', 'at', template)
    else:
        template = re.sub(r'\bp\{at\}', '', template)
    if "%A" in data and data["%A"]:
        template = re.sub(r'\ba\{lives at\}', 'lives at', template)
    else:
        template = re.sub(r'\ba\{lives at\}', '', template)

    # 4️⃣ Majuscules automatiques en début de phrase
    def capitalize_sentences(text):
        def cap(match):
            return match.group(1) + match.group(2).upper()
        return re.sub(r'(^|[.!?]\s+)(\w)', cap, text)
    template = capitalize_sentences(template)

    # 5️⃣ Accord pluriel simple (was/were)
    if "%N" in data and " and " in data["%N"]:
        template = re.sub(r'\bwas\b', 'were', template)

    # 6️⃣ Nettoyage final
    template = re.sub(r'\s+', ' ', template)
    template = re.sub(r'\s+([.,;:!?])', r'\1', template)
    template = template.strip()

    return template

# ---------------------------
# EXEMPLES D’UTILISATION
# ---------------------------

# Template complet pour naissance, décès, con

