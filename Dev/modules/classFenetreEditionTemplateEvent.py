# modules/classFenetreEditionTemplateEvent.py
"""
Fenêtre d'édition des templates de phrases d'un événement (CFT-style).
=======================================================================

Principe (cf. discussion avec André) :
  - events_en.json est la REFERENCE STRUCTURELLE (figée, lecture seule ici).
    Tous les codes GEDCOM standards y sont, avec les 6 variantes
    M / WM / F / WF / couple / Wcouple.
  - events_<lang>.json (fr, pl, de, ...) sont des TRADUCTIONS PARTIELLES.
    Un champ vide en langue cible alors que l'anglais ne l'est pas
    = trou de traduction à combler.
  - Le marqueur littéral "[REVUE]" dans un champ signale une entrée
    reconstruite automatiquement (cf. réparation du JSON FR) qui doit
    être relue par André avant d'être considérée fiable.

Code couleur (appliqué uniquement aux champs de la langue cible) :
  - normal (fond blanc)  : ok, rien à signaler
  - orange (#fff3cd)     : anglais non vide / langue cible vide -> à traduire
  - rouge  (#f8d7da)     : champ contient "[REVUE]" -> à vérifier

Dès qu'un champ est modifié et enregistré, sa couleur est recalculée :
  - le orange disparaît automatiquement si le champ n'est plus vide
  - le rouge ne disparaît PAS tout seul : on demande confirmation à
    André avant de retirer le marqueur "[REVUE]" (bouton dédié), pour
    ne jamais effacer silencieusement un repère de relecture.
"""

import os
import json
import shutil
import tkinter as tk
from tkinter import ttk, messagebox

# Couleurs
COL_NORMAL = "white"
COL_MANQUANT = "#fff3cd"   # orange clair : à traduire
COL_REVUE = "#f8d7da"      # rouge clair : à vérifier
COL_ENGLISH_BG = "#f0f0f0" # fond grisé pour le bloc anglais (lecture seule)
COL_BG_LABEL = "#c0c0c0"   # fond gris pour label

VARIANTES = ["M", "WM", "F", "WF", "couple", "Wcouple"]

LABELS_VARIANTES = {
    "M": "Homme (M)",
    "WM": "Témoin / Homme (WM)",
    "F": "Femme (F)",
    "WF": "Témoin / Femme (WF)",
    "couple": "Couple",
    "Wcouple": "Témoin / Couple",
}

AIDE_PLACEHOLDERS = (
    "%N=nom principal  %S=conjoint  %D=date  %P=lieu  %M=texte libre/info  "
    "%W=témoin  %A=adresse  %WD=jour de semaine\n"
    "x{mot} = 'mot' affiché seulement si la donnée x est renseignée "
    "(ex: p{à} -> 'à' seulement si %P existe)"
)

REVUE_TAG = "[REVUE]"

# Codes GEDCOM standards (copie locale — évite de dépendre d'import_gedcomV5.py
# qui importe la librairie externe `gedcom`, non nécessaire ici).
GEDCOM_STANDARD_CODES = {
    "BIRT","CHR","DEAT","BURI","CREM","ADOP","BAPM","BARM","BASM","BLES",
    "CHRA","CONF","FCOM","ORDN","NATU","EMIG","IMMI","CENS","PROB","WILL",
    "GRAD","RETI","EVEN","CAST","DSCR","EDUC","IDNO","NATI","NCHI","NMR",
    "OCCU","PROP","RELI","RESI","SSN","TITL","ANUL","DIV","DIVF","ENGA",
    "MARB","MARC","MARR","MARL","MARS","SLGS",
}


def _locals_dir():
    """Localise le dossier locals/ relatif au module (best effort)."""
    here = os.path.dirname(os.path.abspath(__file__))
    candidats = [
        os.path.join(here, "..", "locals"),
        os.path.join(here, "locals"),
        os.path.join(here, "..", "..", "locals"),
        "locals",
    ]
    for c in candidats:
        if os.path.isdir(c):
            return os.path.abspath(c)
    # fallback : on suppose locals/ au même niveau que ce fichier
    return os.path.abspath(os.path.join(here, "..", "locals"))


class FenetreEditionTemplateEvent(tk.Toplevel):
    """
    Fenêtre modale d'édition des 6 phrases (templates) d'un code événement,
    pour une langue cible donnée, avec l'anglais affiché en référence.
    """

    def __init__(self, parent, db=None, lang_defaut: str = "fr"):
        super().__init__(parent)
        self.db = db
        self.title("Édition des phrases d'événement")
        self.geometry("900x680")
        self.resizable(True, True)
        self.transient(parent)
        self.grab_set()

        self.locals_dir = _locals_dir()
        self.lang_courante = lang_defaut

        # --- Chargement anglais (référence) ---
        self.path_en = os.path.join(self.locals_dir, "events_en.json")
        self.data_en = self._charger_json(self.path_en)

        # --- Détecter les langues disponibles (hors "en") ---
        self.langues_dispo = self._detecter_langues()
        if self.lang_courante not in self.langues_dispo:
            self.lang_courante = self.langues_dispo[0] if self.langues_dispo else "fr"

        self.path_lang = self._path_for_lang(self.lang_courante)
        self.data_lang = self._charger_json(self.path_lang)

        # Codes connus dans event_types (DB) — inclut les codes personnalisés
        # créés via le menu "Ajouter un nouvel événement…", qui ne sont PAS
        # forcément déjà présents dans events_en.json / events_<lang>.json.
        self._codes_db: dict[str, dict] = {}   # code -> {"label":..., "description":...}
        if self.db is not None:
            try:
                rows = self.db.execute_query_list(
                    "SELECT code, label, description FROM event_types")
                for code, label, desc in rows or []:
                    self._codes_db[code] = {"label": label or "", "description": desc or ""}
            except Exception:
                pass

        # Union de tous les codes connus : référence anglaise + traduction
        # courante + table event_types (custom codes pas encore dans les JSON)
        tous_les_codes = (
            set(k for k in self.data_en.keys() if isinstance(self.data_en.get(k), dict))
            | set(k for k in self.data_lang.keys() if isinstance(self.data_lang.get(k), dict))
            | set(self._codes_db.keys())
        )

        self.codes_gedcom = sorted(c for c in tous_les_codes if c.upper() in GEDCOM_STANDARD_CODES)
        self.codes_perso  = sorted(c for c in tous_les_codes if c.upper() not in GEDCOM_STANDARD_CODES)
        self.codes = sorted(tous_les_codes)

        self.filtre_categorie = "Tous"
        self.code_courant = self.codes[0] if self.codes else None

        # Widgets dynamiques par variante
        self._entries_en: dict[str, tk.Text] = {}
        self._entries_lang: dict[str, tk.Text] = {}

        self._build_ui()
        if self.code_courant:
            self._charger_code(self.code_courant)

    # ==========================================================================
    #  CHARGEMENT / SAUVEGARDE JSON
    # ==========================================================================
    def _charger_json(self, path) -> dict:
        if not os.path.exists(path):
            return {}
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError as e:
            messagebox.showerror(
                "JSON invalide",
                f"Le fichier :\n{path}\n\n"
                f"contient une erreur de syntaxe JSON :\n"
                f"  {e.msg}\n  ligne {e.lineno}, colonne {e.colno}\n\n"
                f"Corrigez le fichier puis relancez la fenêtre.",
                parent=self
            )
            return {}
        except Exception as e:
            messagebox.showerror("Erreur", f"Impossible de lire {path} :\n{e}", parent=self)
            return {}

    def _sauver_json(self, path, data: dict):
        """Sauvegarde avec backup .bak automatique avant écrasement."""
        try:
            if os.path.exists(path):
                shutil.copy2(path, path + ".bak")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            messagebox.showerror("Erreur", f"Impossible d'enregistrer {path} :\n{e}", parent=self)
            return False

    def _detecter_langues(self) -> list[str]:
        """Scanne locals/ pour trouver les fichiers events_<lang>.json (hors en)."""
        langues = []
        try:
            for fn in os.listdir(self.locals_dir):
                if fn.startswith("events_") and fn.endswith(".json"):
                    lang = fn[len("events_"):-len(".json")]
                    if lang != "en":
                        langues.append(lang)
        except Exception:
            pass
        if not langues:
            langues = ["fr"]
        return sorted(langues)

    def _path_for_lang(self, lang: str) -> str:
        return os.path.join(self.locals_dir, f"events_{lang}.json")

    # ==========================================================================
    #  CONSTRUCTION UI
    # ==========================================================================
    def _build_ui(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        # --- Bandeau supérieur : choix code + langue ---
        top = ttk.Frame(self, padding=8)
        top.grid(row=0, column=0, sticky="ew")
        top.columnconfigure(5, weight=1)

        ttk.Label(top, text="Catégorie :").grid(row=0, column=0, padx=(0, 4))
        self.var_categorie = tk.StringVar(value="Tous")
        self.combo_categorie = ttk.Combobox(
            top, textvariable=self.var_categorie,
            values=["Tous", "GEDCOM standard", "Personnalisé"],
            state="readonly", width=14)
        self.combo_categorie.grid(row=0, column=1, padx=(0, 16))
        self.combo_categorie.bind("<<ComboboxSelected>>", self._on_change_categorie)

        ttk.Label(top, text="Code événement :").grid(row=0, column=2, padx=(0, 4))
        self.var_code = tk.StringVar(value=self.code_courant or "")
        self.combo_code = ttk.Combobox(top, textvariable=self.var_code,
                                       values=self.codes, state="readonly", width=12)
        self.combo_code.grid(row=0, column=3, padx=(0, 16))
        self.combo_code.bind("<<ComboboxSelected>>", self._on_change_code)

        self.lbl_desc_gedcom = ttk.Label(top, text="", foreground="gray", background=COL_ENGLISH_BG,   wraplength=260)
        self.lbl_desc_gedcom.grid(row=0, column=4, padx=(0, 16), sticky="w")

        ttk.Label(top, text="Langue cible :").grid(row=1, column=0, padx=(0, 4), pady=(6, 0))
        self.var_lang = tk.StringVar(value=self.lang_courante)
        self.combo_lang = ttk.Combobox(top, textvariable=self.var_lang,
                                       values=self.langues_dispo, state="readonly", width=8)
        self.combo_lang.grid(row=1, column=1, padx=(0, 16), pady=(6, 0), sticky="w")
        self.combo_lang.bind("<<ComboboxSelected>>", self._on_change_lang)

        # --- Aide placeholders ---
        ttk.Label(self, text=AIDE_PLACEHOLDERS, foreground="gray",
                  font=("Arial", 9, "italic"), wraplength=860, justify="left").grid(
            row=1, column=0, sticky="w", padx=10, pady=(0, 6))

        # --- Corps : 2 colonnes (EN réf. / langue cible) ---
        body = ttk.Frame(self)
        body.grid(row=2, column=0, sticky="nsew", padx=8)
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        # Colonne anglais (lecture seule)
        frm_en = ttk.LabelFrame(body, text="Anglais (référence — lecture seule)")
        frm_en.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        frm_en.columnconfigure(0, weight=1)

        # Colonne langue cible (édition)
        self.frm_lang = ttk.LabelFrame(body, text=f"Traduction ({self.lang_courante})")
        self.frm_lang.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        self.frm_lang.columnconfigure(0, weight=1)

        for i, var in enumerate(VARIANTES):
            # --- bloc EN ---
            ttk.Label(frm_en, text=LABELS_VARIANTES[var],
                      font=("Arial", 9, "bold")).grid(row=2 * i, column=0, sticky="w",
                                                       padx=4, pady=(6, 0))
            txt_en = tk.Text(frm_en, height=2, wrap="word", bg=COL_ENGLISH_BG,
                             font=("Arial", 9), state="disabled")
            txt_en.grid(row=2 * i + 1, column=0, sticky="ew", padx=4, pady=(0, 2))
            self._entries_en[var] = txt_en

            # --- bloc langue cible ---
            row_lbl = ttk.Frame(self.frm_lang)
            row_lbl.grid(row=2 * i, column=0, sticky="ew", padx=4, pady=(6, 0))
            row_lbl.columnconfigure(0, weight=1)
            ttk.Label(row_lbl, text=LABELS_VARIANTES[var],
                      font=("Arial", 9, "bold")).grid(row=0, column=0, sticky="w")

            btn_verif = ttk.Button(row_lbl, text="✓ Marquer vérifié", width=16,
                                   command=lambda v=var: self._marquer_verifie(v))
            btn_verif.grid(row=0, column=1, sticky="e")
            btn_verif.grid_remove()  # affiché seulement si [REVUE] présent

            txt_lang = tk.Text(self.frm_lang, height=2, wrap="word",
                               font=("Arial", 9))
            txt_lang.grid(row=2 * i + 1, column=0, sticky="ew", padx=4, pady=(0, 2))
            txt_lang.bind("<KeyRelease>", lambda e, v=var: self._on_edit(v))
            self._entries_lang[var] = txt_lang
            # on mémorise le bouton pour pouvoir l'afficher/masquer dynamiquement
            setattr(txt_lang, "_btn_verifie", btn_verif)

        # --- Aperçu en direct ---
        frm_apercu = ttk.LabelFrame(self, text="Aperçu (données factices)")
        frm_apercu.grid(row=3, column=0, sticky="ew", padx=8, pady=(8, 0))
        frm_apercu.columnconfigure(0, weight=1)
        self.txt_apercu = tk.Text(frm_apercu, height=3, wrap="word",
                                  state="disabled", bg="#f5f5f5", font=("Arial", 9))
        self.txt_apercu.grid(row=0, column=0, sticky="ew", padx=4, pady=4)

        # --- Boutons bas ---
        frm_btn = ttk.Frame(self)
        frm_btn.grid(row=4, column=0, sticky="ew", padx=8, pady=8)
        frm_btn.columnconfigure(0, weight=1)
        ttk.Button(frm_btn, text="Aperçu", command=self._rafraichir_apercu).grid(
            row=0, column=1, padx=4)
        ttk.Button(frm_btn, text="Enregistrer", command=self._enregistrer).grid(
            row=0, column=2, padx=4)
        ttk.Button(frm_btn, text="Fermer", command=self.destroy).grid(
            row=0, column=3, padx=4)

    # ==========================================================================
    #  CHANGEMENT DE CODE / LANGUE
    # ==========================================================================
    def _on_change_categorie(self, event=None):
        self.filtre_categorie = self.var_categorie.get()
        if self.filtre_categorie == "GEDCOM standard":
            valeurs = self.codes_gedcom
        elif self.filtre_categorie == "Personnalisé":
            valeurs = self.codes_perso
        else:
            valeurs = self.codes
        self.combo_code.config(values=valeurs)
        if valeurs:
            self.code_courant = valeurs[0]
            self.var_code.set(self.code_courant)
            self._charger_code(self.code_courant)
        else:
            self.code_courant = None
            self.var_code.set("")
            messagebox.showinfo(
                "Aucun code",
                f"Aucun code « {self.filtre_categorie} » trouvé.", parent=self)

    def _on_change_code(self, event=None):
        nouveau = self.var_code.get()
        if nouveau and nouveau != self.code_courant:
            self.code_courant = nouveau
            self._charger_code(nouveau)

    def _on_change_lang(self, event=None):
        nouvelle = self.var_lang.get()
        if nouvelle and nouvelle != self.lang_courante:
            self.lang_courante = nouvelle
            self.path_lang = self._path_for_lang(nouvelle)
            self.data_lang = self._charger_json(self.path_lang)
            self.frm_lang.config(text=f"Traduction ({nouvelle})")
            if self.code_courant:
                self._charger_code(self.code_courant)

    def _charger_code(self, code: str):
        """Remplit les 12 champs (6 EN + 6 langue cible) pour le code donné."""
        tpl_en = self.data_en.get(code, {}) or {}
        tpl_lang = self.data_lang.get(code, {}) or {}

        # Description GEDCOM ou personnalisée — ordre de priorité :
        #   1. table gedcom_events (description officielle GEDCOM)
        #   2. table event_types (label/description d'un code personnalisé)
        #   3. clé "Standard Event" héritée de l'export CFT dans le JSON
        desc = ""
        if self.db is not None:
            try:
                rows = self.db.execute_query_list(
                    "SELECT description FROM gedcom_events WHERE code=?", (code,))
                if rows and rows[0][0]:
                    desc = rows[0][0]
            except Exception:
                pass

        if not desc and code in self._codes_db:
            info = self._codes_db[code]
            desc = info.get("description") or info.get("label") or ""

        if not desc:
            for source in (tpl_lang, tpl_en):
                for k, v in source.items():
                    if k not in VARIANTES and isinstance(v, str) and v.strip():
                        desc = v.strip()
                        break
                if desc:
                    break

        categorie = "GEDCOM standard" if code.upper() in GEDCOM_STANDARD_CODES else "Personnalisé"
        self.lbl_desc_gedcom.config(text=f"[{categorie}]   {desc}" if desc else f"[{categorie}] (pas de description)")

        for var in VARIANTES:
            val_en = tpl_en.get(var, "") or ""
            val_lang = tpl_lang.get(var, "") or ""

            txt_en = self._entries_en[var]
            txt_en.config(state="normal")
            txt_en.delete("1.0", "end")
            txt_en.insert("1.0", val_en)
            txt_en.config(state="disabled")

            txt_lang = self._entries_lang[var]
            txt_lang.delete("1.0", "end")
            txt_lang.insert("1.0", val_lang)
            self._appliquer_couleur(var)

        self._rafraichir_apercu()

    # ==========================================================================
    #  GESTION COULEURS / STATUT
    # ==========================================================================
    def _appliquer_couleur(self, var: str):
        txt_lang = self._entries_lang[var]
        val_lang = txt_lang.get("1.0", "end-1c")
        val_en = self._entries_en[var].get("1.0", "end-1c")
        btn = getattr(txt_lang, "_btn_verifie", None)

        if REVUE_TAG in val_lang:
            txt_lang.config(bg=COL_REVUE)
            if btn:
                btn.grid()
        elif val_en.strip() and not val_lang.strip():
            txt_lang.config(bg=COL_MANQUANT)
            if btn:
                btn.grid_remove()
        else:
            txt_lang.config(bg=COL_NORMAL)
            if btn:
                btn.grid_remove()

    def _on_edit(self, var: str):
        """Recalcule la couleur à chaque frappe (sans toucher au fichier)."""
        self._appliquer_couleur(var)

    def _marquer_verifie(self, var: str):
        """Retire le marqueur [REVUE] après confirmation explicite d'André."""
        txt_lang = self._entries_lang[var]
        val = txt_lang.get("1.0", "end-1c")
        if REVUE_TAG not in val:
            return
        if not messagebox.askyesno(
            "Confirmer la vérification",
            f"Le champ « {LABELS_VARIANTES[var]} » du code {self.code_courant} "
            f"est marqué {REVUE_TAG}.\n\n"
            "Confirmez-vous avoir relu et validé cette phrase ?\n"
            "Le marqueur sera retiré définitivement.",
            parent=self
        ):
            return
        nouveau = val.replace(REVUE_TAG, "").strip()
        txt_lang.delete("1.0", "end")
        txt_lang.insert("1.0", nouveau)
        self._appliquer_couleur(var)

    # ==========================================================================
    #  APERÇU
    # ==========================================================================
    def _rafraichir_apercu(self):
        """Construit un aperçu simple à partir du template 'M' (ou le premier non vide)."""
        tpl = None
        for var in ["M", "couple", "F", "WM", "WF", "Wcouple"]:
            txt = self._entries_lang[var].get("1.0", "end-1c").strip()
            if not txt:
                txt = self._entries_en[var].get("1.0", "end-1c").strip()
            if txt:
                tpl = txt
                break

        self.txt_apercu.config(state="normal")
        self.txt_apercu.delete("1.0", "end")
        if not tpl:
            self.txt_apercu.insert("1.0", "(aucun template renseigné pour ce code)")
        else:
            data_factice = {
                "%N": "Jean Dupont", "%S": "Marie Martin", "%D": "12 mai 1850",
                "%P": "Toulouse", "%M": "menuisier", "%W": "Pierre Durand",
                "%A": "rue de la Paix", "%WD": "lundi",
            }
            try:
                from locals.template1 import render_cft_chronicle
                rendu = render_cft_chronicle(tpl, data_factice, "M")
            except Exception:
                rendu = tpl
                for k, v in data_factice.items():
                    rendu = rendu.replace(k, v)
            self.txt_apercu.insert("1.0", rendu)
        self.txt_apercu.config(state="disabled")

    # ==========================================================================
    #  ENREGISTREMENT
    # ==========================================================================
    def _enregistrer(self):
        if not self.code_courant:
            return

        if self.code_courant not in self.data_lang:
            self.data_lang[self.code_courant] = {}

        for var in VARIANTES:
            val = self._entries_lang[var].get("1.0", "end-1c").strip()
            self.data_lang[self.code_courant][var] = val

        if self._sauver_json(self.path_lang, self.data_lang):
            messagebox.showinfo(
                "Enregistré",
                f"Templates « {self.code_courant} » enregistrés pour la langue "
                f"« {self.lang_courante} ».\n(Sauvegarde .bak créée)",
                parent=self
            )
            # Invalider le cache de chronique_render si présent, pour que
            # l'onglet Chronique reflète immédiatement la modification.
            try:
                from . import chronique_render
                if hasattr(chronique_render, "invalider_cache_templates"):
                    chronique_render.invalider_cache_templates()
            except Exception:
                pass

            for var in VARIANTES:
                self._appliquer_couleur(var)


# ==============================================================================
#  TEST STANDALONE
# ==============================================================================
if __name__ == "__main__":
    root = tk.Tk()
    root.withdraw()
    dlg = FenetreEditionTemplateEvent(root, db=None, lang_defaut="fr")
    root.wait_window(dlg)
    root.destroy()
