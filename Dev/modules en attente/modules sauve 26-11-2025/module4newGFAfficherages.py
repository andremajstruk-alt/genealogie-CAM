from pydoc import text
import tkinter as tk
from tkinter import ttk
import sqlite3
from datetime import date
from turtle import heading, width
from typing import Optional, List, Any, TYPE_CHECKING
if TYPE_CHECKING:
    from Dev.modules.classDB3 import DB  # éviter import cyclique
from modules.module2fctdate import normalize_to_date, calcul_age
from .classFenetreEditionIndividu import FenetreEditionIndividu

from datetime import datetime, date

# --- Chargement facultatif de Pillow pour plus de formats / redimensionnement ---
try:
    from PIL import Image, ImageTk
    _PIL_AVAILABLE = True
except Exception:
    _PIL_AVAILABLE = False

def _load_icon(path: str, size=(16, 16)) -> Optional[tk.PhotoImage]:
    """Charge et retourne une PhotoImage (Pillow si disponible, sinon tk.PhotoImage).
    Retourne None si le fichier est introuvable ou non chargé."""
    try:
        if _PIL_AVAILABLE:
            img = Image.open(path).convert("RGBA")
            img = img.resize(size, Image.LANCZOS)
            return ImageTk.PhotoImage(img)
        else:
            # tk.PhotoImage supporte PNG/GIF selon l'installation Tcl/Tk
            return tk.PhotoImage(file=path)
    except Exception:
        return None

def format_date(date_value):
    """
    Accepte soit un datetime.date, soit une string 'DD MON YYYY'.
    Retourne 'dd/mm/yyyy' ou '' si vide.
    """
    if not date_value:
        return ""
    if isinstance(date_value, date):  # datetime.date ou datetime.datetime
        return date_value.strftime("%d/%m/%Y")
    # sinon string du style '01 MAY 1980'
    try:
        dt = datetime.strptime(date_value, "%d %b %Y")
        return dt.strftime("%d/%m/%Y")
    except Exception:
        return str(date_value)  # fallback

class GroupeFamilial(ttk.Frame):
    def __init__(self, parent, db_name: "DB"):
        super().__init__(parent)
        # db_name est une instance de DB (classDB3.DB)
        self.db: "DB" = db_name
        self.db_name: Any = db_name

        self._current_person_id: Optional[int] = None
        self.father_id: Optional[int] = None
        self.mother_id: Optional[int] = None
        self.spouse_ids: List[int] = []
        self.children_ids: List[int] = []

        # print (f"dans class GF current id = {self._current_person_id}")
        # --- barre de navigation ---
        frm_nav = ttk.Frame(self)
        frm_nav.pack(fill="x", pady=5)

        ttk.Label(frm_nav, text="Conjoint(e):").pack(side="left")
        self.combo_spouse = ttk.Combobox(frm_nav, state="readonly", width=30)
        self.combo_spouse.pack(side="left", padx=5)
        self.combo_spouse.bind("<<ComboboxSelected>>", self.go_spouse)

        ttk.Label(frm_nav, text="Enfant:").pack(side="left", padx=10)
        self.combo_children = ttk.Combobox(frm_nav, state="readonly", width=30)
        self.combo_children.pack(side="left", padx=5)
        self.combo_children.bind("<<ComboboxSelected>>", self.go_children)

        btn_frame = ttk.Frame(frm_nav)
        btn_frame.pack(side="right")

        # --- Chargement des icônes (conservez les fichiers sous Dev/locals/icones/) ---
        # Remplacez les noms par ceux que vous avez extraits (ex: father.png, mother.png)
        self.icon_father = _load_icon("Dev/locals/icones/father.ico", (16,16))
        self.icon_mother = _load_icon("Dev/locals/icones/mother.ico", (16,16))

        # Création des boutons : avec icônes si disponibles, sinon texte seul
        if self.icon_father:
            ttk.Button(btn_frame, text="← Père", image=self.icon_father, compound="left", command=self.go_father).pack(side="left", padx=5)
        else:
            ttk.Button(btn_frame, text="← Père", command=self.go_father).pack(side="left", padx=5)

        if self.icon_mother:
            ttk.Button(btn_frame, text="Mère →", image=self.icon_mother, compound="right", command=self.go_mother).pack(side="left", padx=5)
        else:
            ttk.Button(btn_frame, text="Mère →", command=self.go_mother).pack(side="left", padx=5)

        # --- Treeview ---
        colonnes = ("Role", "Mariage","Sexe","Nom", "Id", "Naissance", "Décès", "Âge")
        self.tree = ttk.Treeview(self, columns=colonnes, show="headings")
        self.tree.heading("Role", text="Rôle")
        self.tree.heading("Mariage", text="Mariage")
        self.tree.heading("Sexe", text="Sexe")
        self.tree.heading("Nom", text="Nom Complet")
        self.tree.heading("Id", text="Numero")
        self.tree.heading("Naissance", text= "Naissance")
        self.tree.heading("Décès", text="Décès")
        self.tree.heading("Âge", text= "Âge")
        self.tree.column("Role", width=100, anchor="w", stretch=False)
        self.tree.column("Mariage", width=40, anchor="w", stretch=False)
        self.tree.column("Sexe", width=40, anchor="w", stretch=False)
        self.tree.column("Nom",width=150, anchor="w", stretch=False)
        self.tree.column("Id", width=40, anchor="w",stretch=False)
        self.tree.column("Naissance", width=80, anchor="center", stretch=False)
        self.tree.column("Décès",width=80, anchor="w", stretch=False)
        self.tree.column("Âge",width=80, anchor="center", stretch=False)
        self.tree.pack(fill="both", expand=True)

        # tag style pour placeholders
        self.tree.tag_configure('placeholder', foreground='blue')

        # double-clic pour ajouter un individu si ligne placeholder
        self.tree.bind("<Double-1>", self.on_double_click)

    @property
    def current_person_id(self) -> Optional[int]:
        """Getter : renvoie l'ID de l'individu affiché"""
        return self._current_person_id

    @current_person_id.setter
    def current_person_id(self, value: Optional[int]) -> None:
        """Setter : met à jour l'ID de l'individu affiché"""
        if not isinstance(value, int) and value is not None:
            raise ValueError("L'ID doit être un entier ou None")
        self._current_person_id = value

    def afficher_famille(self, person_id: int) -> None:
        self.current_person_id = person_id
        self.father_id = None
        self.mother_id = None
        self.spouse_ids = []
        self.children_ids = []
        # print (f"dans afficher_famille current id = {self.current_person_id} et passer {person_id}")

        # ouverture locale de connexion pour lecture (compatible avec l'existant)
        conn = sqlite3.connect(self.db.path)
        cursor = conn.cursor()
        if self.db.nombre_individus == 0:
            conn.close()
            return
        self.tree.delete(*self.tree.get_children())

        # Individu
        cursor.execute("SELECT id, first_name, last_name, birth_date, death_date, gender FROM persons WHERE id=?;", (person_id,))
        person = cursor.fetchone()
        if not person:
            conn.close()
            return
        pid, fn, ln, birth, death, gender = person
        age: Optional[int] = calcul_age(birth, death)
        birth_fmt = format_date(birth)
        death_fmt = format_date(death)

        self.tree.insert("", "end", values=("Individu", "1", f"{gender}", f"{fn} {ln}", f"#{pid}", birth_fmt or "", death_fmt or "", age or ""))

        # Conjoints
        cursor.execute("SELECT id, father_id, mother_id FROM families WHERE father_id=? OR mother_id=?;", (pid, pid))
        families_as_parent = cursor.fetchall()
        spouse_names: List[str] = []
        for fam_id, father_id, mother_id in families_as_parent:
            if father_id == pid and mother_id:
                self.spouse_ids.append(mother_id)
            elif mother_id == pid and father_id:
                self.spouse_ids.append(father_id)

        for sid in self.spouse_ids:
            cursor.execute("SELECT id, first_name, last_name, birth_date, death_date, gender FROM persons WHERE id=?", (sid,))
            spouse = cursor.fetchone()
            if spouse:
                sid, fn, ln, birth, death, gender = spouse
                age = calcul_age(birth, death)
                birth_fmt = format_date(birth)
                death_fmt = format_date(death)
                spouse_names.append(f"{fn} {ln}")
                self.tree.insert("", "end", values=("Époux/Épouse", "1", f"{gender}", f"{fn} {ln}", f"#{sid}", birth_fmt or "", death_fmt or "", age or ""))
                self.tree.insert("", "end", values=("", "", "", "", "", "", "", ""))

        # si aucun conjoint, afficher placeholder
        if not self.spouse_ids:
            self.tree.insert("", "end", values=("Ajouter Conjoint", "", "", "Ajouter le conjoint", "", "", "", ""), tags=('placeholder',))

        self.combo_spouse["values"] = spouse_names
        self.combo_spouse.set(spouse_names[0] if spouse_names else "")

        # Parents
        cursor.execute("SELECT family_id FROM family_children WHERE child_id=?", (pid,))
        fam_child = cursor.fetchone()
        if fam_child:
            fam_id = fam_child[0]
            cursor.execute("SELECT father_id, mother_id FROM families WHERE id=?", (fam_id,))
            parents = cursor.fetchone()
            if parents:
                father_id, mother_id = parents
                if father_id:
                    self.father_id = father_id
                    cursor.execute("SELECT id, first_name, last_name, birth_date, death_date, gender FROM persons WHERE id=?", (father_id,))
                    father = cursor.fetchone()
                    if father:
                        pidf, fnf, lnf, birth, death, gender = father
                        age = calcul_age(birth, death)
                        birth_fmt = format_date(birth)
                        death_fmt = format_date(death)
                        self.tree.insert("", "end", values=("Père", "1", f"{gender}", f"{fnf} {lnf}", f"#{pidf}", birth_fmt or "", death_fmt or "", age or ""))
                else:
                    # placeholder père manquant (mais famille existe)
                    self.tree.insert("", "end", values=("Père", "", "", "Ajouter le père", "", "", "", ""), tags=('placeholder',))
                if mother_id:
                    self.mother_id = mother_id
                    cursor.execute("SELECT id, first_name, last_name, birth_date, death_date, gender FROM persons WHERE id=?", (mother_id,))
                    mother = cursor.fetchone()
                    if mother:
                        pidm, fnm, lnm, birth, death, gender = mother
                        age = calcul_age(birth, death)
                        birth_fmt = format_date(birth)
                        death_fmt = format_date(death)
                        self.tree.insert("", "end", values=("Mère", "1", f"{gender}", f"{fnm} {lnm}", f"#{pidm}", birth_fmt or "", death_fmt or "", age or ""))
                else:
                    # placeholder mère manquante
                    self.tree.insert("", "end", values=("Mère", "", "", "Ajouter la mère", "", "", "", ""), tags=('placeholder',))
                self.tree.insert("", "end", values=("", "", "", "", "", "", "", ""))
        else:
            # pas de famille connue -> proposer d'ajouter père/mère
            self.tree.insert("", "end", values=("Père", "", "", "Ajouter le père", "", "", "", ""), tags=('placeholder',))
            self.tree.insert("", "end", values=("Mère", "", "", "Ajouter la mère", "", "", "", ""), tags=('placeholder',))
            self.tree.insert("", "end", values=("", "", "", "", "", "", "", ""))

        # Enfants
        child_names: List[str] = []
        for fam_id, father_id, mother_id in families_as_parent:
            cursor.execute("SELECT child_id FROM family_children WHERE family_id=?", (fam_id,))
            enfants = cursor.fetchall()
            for (child_id,) in enfants:
                self.children_ids.append(child_id)
                cursor.execute("SELECT id, first_name, last_name, birth_date, death_date, gender FROM persons WHERE id=?", (child_id,))
                child = cursor.fetchone()
                if child:
                    pidc, fnc, lnc, birth, death, gender = child
                    age = calcul_age(birth, death)
                    birth_fmt = format_date(birth)
                    death_fmt = format_date(death)
                    child_names.append(f"{fnc} {lnc}")
                    self.tree.insert("", "end", values=("Enfant", "1", f"{gender}", f"{fnc} {lnc}", f"#{pidc}", birth_fmt or "", death_fmt or "", age or ""))

        # placeholder Ajouter un enfant toujours à la fin
        self.tree.insert("", "end", values=("Ajouter Enfant", "", "", "Ajouter un Enfant", "", "", "", ""), tags=('placeholder',))

        self.combo_children["values"] = child_names
        self.combo_children.set(child_names[0] if child_names else "")

        conn.close()

    # --- Navigation ---
    def go_father(self) -> None:
        if self.father_id:
            self.afficher_famille(self.father_id)

    def go_mother(self) -> None:
        if self.mother_id:
            self.afficher_famille(self.mother_id)

    def go_spouse(self, event=None) -> None:
        idx = self.combo_spouse.current()
        if idx >= 0 and idx < len(self.spouse_ids):
            self.afficher_famille(self.spouse_ids[idx])

    def go_children(self, event=None) -> None:
        idx = self.combo_children.current()
        if idx >= 0 and idx < len(self.children_ids):
            self.afficher_famille(self.children_ids[idx])

    def get_current_person_id(self) -> Optional[int]:
        # Renvoie l'ID de l'individu principal actuellement affiché
        return self.current_person_id

    # --- Double-clic / ajout ---
    def on_double_click(self, event: tk.Event) -> None:
        """Gère le double-clic sur une ligne placeholder."""
        sel = self.tree.selection()
        if not sel:
            return
        item = sel[0]
        vals = self.tree.item(item, "values")
        role = vals[0]  # ex: "Ajouter Conjoint", "Père", "Ajouter Enfant"
        name_field = vals[3]
        print(f"Double-clic sur rôle='{role}', name_field='{name_field}', vals[4] = '{vals[4]}'")
        # On n'ouvre la fenêtre d'ajout que sur les placeholders (tag)
        tags = self.tree.item(item, "tags")
        if 'placeholder' not in tags:
            return

        if role == "Ajouter Conjoint":
            target = "conjoint"
        elif role == "Ajouter Enfant":
            target = "enfant"
        elif role == "Père":
            target = "pere"
        elif role == "Mère":
            target = "mere"
        else:
            # si label exact "Père" ou "Mère" avec name "Ajouter ..." on gère aussi
            if "père" in (str(name_field).lower()):
                target = "pere"
            elif "mère" in (str(name_field).lower()):
                target = "mere"
            else:
                return

        self._open_add_person_dialog(target)

    def _open_add_person_dialog(self, target: str) -> None:
        """Ouvre une Toplevel pour saisir prénom/nom/genre/naissance puis crée la personne et la relation."""
        # dlg = tk.Toplevel(self)
        dlg = FenetreEditionIndividu(self , self.db, )
        """ 
        dlg.title("Ajouter une personne")
        dlg.grab_set()

        ttk.Label(dlg, text="Prénom:").grid(row=0, column=0, sticky="e")
        ent_first = ttk.Entry(dlg)
        ent_first.grid(row=0, column=1, pady=2, padx=4)

        ttk.Label(dlg, text="Nom:").grid(row=1, column=0, sticky="e")
        ent_last = ttk.Entry(dlg)
        ent_last.grid(row=1, column=1, pady=2, padx=4)

        ttk.Label(dlg, text="Genre (M/F/U):").grid(row=2, column=0, sticky="e")
        cmb_gender = ttk.Combobox(dlg, values=["M", "F", "U"], width=5, state="readonly")
        cmb_gender.set("U")
        cmb_gender.grid(row=2, column=1, pady=2, padx=4, sticky="w")

        ttk.Label(dlg, text="Date naissance (YYYY-MM-DD):").grid(row=3, column=0, sticky="e")
        ent_birth = ttk.Entry(dlg)
        ent_birth.grid(row=3, column=1, pady=2, padx=4)
        """
        def do_cancel() -> None:
            dlg.destroy()

        def do_save() -> None:
            first = ent_first.get().strip() or "?"
            last = ent_last.get().strip() or "?"
            gender = cmb_gender.get() or "U"
            birth_raw = ent_birth.get().strip() or None

            # Normaliser la date avant sauvegarde
            from tkinter import messagebox
            birth_dt = normalize_to_date(birth_raw)
            if birth_raw and birth_dt is None:
                messagebox.showerror("Date invalide", "Format de date invalide. Utilisez par ex. YYYY-MM-DD ou DD/MM/YYYY.")
                return

            # Stocker en ISO (YYYY-MM-DD) si connu, sinon None
            birth_for_db = birth_dt.isoformat() if birth_dt else None

            new_id = self._insert_person(first, last, gender, birth_for_db)
            if new_id:
                # créer relation selon le target
                if target == "conjoint":
                    self._create_family_for_spouse(new_id)
                elif target == "enfant":
                    self._add_child_to_family(new_id)
                elif target == "pere":
                    self._create_parent_and_link(new_id, role='father')
                elif target == "mere":
                    self._create_parent_and_link(new_id, role='mother')

                dlg.destroy()
                # rafraîchir affichage si on a un id courant valide
                if self.current_person_id is not None:
                    self.afficher_famille(self.current_person_id)

        btn_frame = ttk.Frame(dlg)
        btn_frame.grid(row=4, column=0, columnspan=2, pady=6)
        ttk.Button(btn_frame, text="Annuler", command=do_cancel).pack(side="left", padx=4)
        ttk.Button(btn_frame, text="Enregistrer", command=do_save).pack(side="left", padx=4)

    def _insert_person(self, first_name: str, last_name: str, gender: str = "U", birth_date: Optional[str] = None) -> Optional[int]:
        """Insère une personne dans la table persons et retourne son id."""
        try:
            # utilisation de la méthode DB centralisée
            new_id = self.db.add_person(first_name, last_name, gender, birth_date)
            return new_id
        except Exception as e:
            print(f"Erreur insertion personne via DB: {e}")
            return None

    def _create_family_for_spouse(self, spouse_id: int) -> Optional[int]:
        """Crée une nouvelle famille liant la personne courante et le conjoint."""
        try:
            fam_id = self.db.create_family_for_spouse(self.current_person_id, spouse_id)
            return fam_id
        except Exception as e:
            print(f"Erreur création famille (conjoint) via DB: {e}")
            return None

    def _create_parent_and_link(self, parent_id: int, role: str = 'father') -> Optional[int]:
        """Crée une famille avec parent_id et relie la personne courante comme enfant."""
        try:
            fam_id = self.db.create_parent_and_link(parent_id, self.current_person_id, role=role)
            return fam_id
        except Exception as e:
            print(f"Erreur création parent/link via DB: {e}")
            return None

    def _add_child_to_family(self, child_id: int) -> Optional[int]:
        """Ajoute un enfant à une famille existante si possible, sinon crée une famille et lie l'enfant."""
        try:
            fam_id = self.db.add_child_to_parent(self.current_person_id, child_id)
            return fam_id
        except Exception as e:
            print(f"Erreur ajout enfant via DB: {e}")
            return None
