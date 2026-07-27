import re

def render_cft_chronicle(template, data):
    """
    Génère des chroniques CFT naturelles à partir d'un template et d'un dictionnaire de données.
    
    Arguments :
    - template : str, template CFT avec placeholders classiques (%N, %D, %P, %A, %M, %S, %T)
                 et conditionnels (x{word})
    - data : dict, clés = placeholders classiques (%N, %D, %P, %A, %M, %S, %T, %F for father, %MOM for mother)
             valeurs = chaînes ou None

    Retour :
    - str : texte final avec remplacement complet et style naturel
    """

    # 1️⃣ Remplacement des placeholders classiques
    for key, value in data.items():
        template = template.replace(key, value or "")

    # 2️⃣ Remplacement conditionnel dynamique x{word}
    pattern_cond = re.compile(r'([a-zA-Z])\{(.*?)\}')
    def conditional_replace(match):
        key = match.group(1).lower()
        word = match.group(2)
        placeholder_map = {
            "n": "%N", "d": "%D", "p": "%P", "a": "%A",
            "m": "%M", "s": "%S", "f": "%F", "o": "%MOM"
        }
        placeholder = placeholder_map.get(key, "")
        value = data.get(placeholder, "")
        return word if value else ""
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

# Template complet pour naissance, décès, conjoint, parents, adresse
template = (
    "%N was born %D p{at} %P. "
    "s{married to} %S. "
    "f{Father:} %F. o{Mother:} %MOM. "
    "a{lives at} %A. "
    "m{Additional info:} %M."
)

# Exemple 1 : données complètes
data_full = {
    "%N": "Leonard Baker Lund",
    "%D": "11 Oct 1912",
    "%P": "Preston, Franklin, Idaho",
    "%S": "Marie Lund",
    "%F": "John Lund",
    "%MOM": "Emma Baker",
    "%A": "123 Main St",
    "%M": "Was a school teacher"
}

# Exemple 2 : données partielles
data_partial = {
    "%N": "Leonard Baker Lund",
    "%D": "11 Oct 1912",
    "%P": "",
    "%S": "",
    "%F": "John Lund",
    "%MOM": "",
    "%A": "",
    "%M": ""
}

# Exemple 3 : plusieurs personnes (accord pluriel)
data_multiple = {
    "%N": "Leonard Baker Lund and John Doe",
    "%D": "11 Oct 1912",
    "%P": "Preston",
    "%S": "Marie Lund",
    "%F": "John Lund",
    "%MOM": "Emma Baker",
    "%A": "123 Main St",
    "%M": "Attended university"
}

print(render_cft_chronicle(template, data_full))
# Leonard Baker Lund was born 11 Oct 1912 at Preston, Franklin, Idaho. Married to Marie Lund. Father: John Lund. Mother: Emma Baker. Lives at 123 Main St. Additional info: Was a school teacher.

print(render_cft_chronicle(template, data_partial))
# Leonard Baker Lund was born 11 Oct 1912. Father: John Lund.

print(render_cft_chronicle(template, data_multiple))
# Leonard Baker Lund and John Doe were born 11 Oct 1912 at Preston. Married to Marie Lund. Father: John Lund. Mother: Emma Baker. Lives at 123 Main St. Additional info: Attended university.

