import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3

from pydoc import text



from datetime import date
from turtle import heading, width
from typing import Optional, List, Any, TYPE_CHECKING
if TYPE_CHECKING:
    from Dev.modules.classDB3 import DB  # éviter import cyclique
from modules.module2fctdate import normalize_to_date, calcul_age
from .classFenetreEditionIndividu2 import FenetreEditionIndividu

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
        self.db: "DB" = db_name
        self.db_name: Any = db_name

        self._current_person_id: Optional[int] = None
        self.father_id: Optional[int] = None
        self.mother_id: Optional[int] = None
        self.spouse_ids: List[int] = []
        self.children_ids: List[int] = []

        # === CONFIGURATION GRID PRINCIPALE ===
        self.grid_rowconfigure(0, weight=0)  # Barre navigation (fixe)
        self.grid_rowconfigure(1, weight=0)  # statut famille (discret, fixe)
        self.grid_rowconfigure(2, weight=1)  # TreeView (extensible)
        self.grid_columnconfigure(0, weight=1)

        # === BARRE DE NAVIGATION ===
        self.creer_barre_navigation()

        # === TREEVIEW ===
        self.creer_treeview()

    def creer_barre_navigation(self):
        """Crée la barre de navigation avec combos et boutons"""
        frm_nav = ttk.Frame(self)
        frm_nav.grid(row=0, column=0, sticky='ew', pady=5)
        # frm_nav.grid_columnconfigure(2, weight=1)

        # Configuration : espace extensible au milieu
        frm_nav.grid_columnconfigure(2, weight=1)

        # === COMBO CONJOINT ===
        ttk.Label(frm_nav, text="Conjoint(e):").grid(
            row=0, column=0, padx=(5, 5), sticky='w'
        )
        self.combo_spouse = ttk.Combobox(frm_nav, state="readonly", width=30)
        self.combo_spouse.grid(row=0, column=1, padx=5, sticky='w')
        self.combo_spouse.bind("<<ComboboxSelected>>", self.go_spouse)

        # === COMBO ENFANT ===
        ttk.Label(frm_nav, text="Enfant:").grid(
            row=0, column=3, padx=(20, 5), sticky='e'
        )
        self.combo_children = ttk.Combobox(frm_nav, state="readonly", width=30)
        self.combo_children.grid(row=0, column=4, padx=5, sticky='w')
        self.combo_children.bind("<<ComboboxSelected>>", self.go_children)

        # === BOUTONS (à droite) ===
        btn_frame = ttk.Frame(frm_nav)
        btn_frame.grid(row=0, column=5, padx=5, sticky='e')

        # Chargement des icônes
        self.icon_father = _load_icon("Dev/locals/icones/father.ico", (16, 16))
        self.icon_mother = _load_icon("Dev/locals/icones/mother.ico", (16, 16))

        # Bouton Père
        if self.icon_father:
            btn_father = ttk.Button(
                btn_frame,
                text="← Père",
                image=self.icon_father,
                compound="left",
                command=self.go_father
            )
        else:
            btn_father = ttk.Button(btn_frame, text="← Père", command=self.go_father)
        btn_father.grid(row=0, column=0, padx=5)

        # Bouton Mère
        if self.icon_mother:
            btn_mother = ttk.Button(
                btn_frame,
                text="Mère →",
                image=self.icon_mother,
                compound="right",
                command=self.go_mother
            )
        else:
            btn_mother = ttk.Button(btn_frame, text="Mère →", command=self.go_mother)
            btn_mother.grid(row=0, column=1, padx=5)

    	
    	# === STATUT FAMILLE (nouveau) ===

        self.frm_statut = ttk.LabelFrame(self, text="Statut famille")
   	    # NE PAS le grid ici — c'est afficher_famille() qui decide de l'afficher ou non
        self.frm_statut.grid_columnconfigure(1, weight=1)

   	    # Père
        ttk.Label(self.frm_statut, text="Père :", width=6).grid(row=0, column=0, padx=(10, 5), pady=3, sticky='e')
        self.pere_statut_var = tk.StringVar(value="unknown")
        ttk.Radiobutton(self.frm_statut, text="Non renseigné",
                    variable=self.pere_statut_var, value="unknown",
                    command=self._sauvegarder_statut).grid(row=0, column=1, sticky='w')
        ttk.Radiobutton(self.frm_statut, text="Absent délibérément (mère seule)",
                    variable=self.pere_statut_var, value="father_absent",
                    command=self._sauvegarder_statut).grid(row=0, column=2, padx=(10,10), sticky='w')

    	# Mère
        ttk.Label(self.frm_statut, text="Mère :", width=6).grid(row=1, column=0, padx=(10, 5), pady=3,sticky='e')
        self.mere_statut_var = tk.StringVar(value="unknown")
        ttk.Radiobutton(self.frm_statut, text="Non renseignée",
                    variable=self.mere_statut_var, value="unknown",
                    command=self._sauvegarder_statut).grid(row=1, column=1, sticky='w')
        ttk.Radiobutton(self.frm_statut, text="Absente délibérément (père seul)",
                    variable=self.mere_statut_var, value="mother_absent",
                    command=self._sauvegarder_statut).grid(row=1, column=2, padx=(10,10), sticky='w')

    def creer_treeview(self):
        """Crée le TreeView avec scrollbars"""
        # Frame conteneur pour TreeView + scrollbars
        tree_frame = ttk.Frame(self)
        tree_frame.grid(row=2, column=0, sticky='nsew', padx=5, pady=5)

        # Configuration du tree_frame
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)

        # Définir les colonnes
        colonnes = ("Role", "Mariage", "Sexe", "Nom", "Id", "Naissance", "Décès", "Âge")

        # TreeView
        self.tree = ttk.Treeview(tree_frame, columns=colonnes, show="headings")
        self.tree.grid(row=0, column=0, sticky='nsew')

        # Headers
        self.tree.heading("Role", text="Rôle")
        self.tree.heading("Mariage", text="Mariage")
        self.tree.heading("Sexe", text="Sexe")
        self.tree.heading("Nom", text="Nom Complet")
        self.tree.heading("Id", text="Numéro")
        self.tree.heading("Naissance", text="Naissance")
        self.tree.heading("Décès", text="Décès")
        self.tree.heading("Âge", text="Âge")

        # Largeurs des colonnes
        self.tree.column("Role", width=100, anchor="w", stretch=False)
        self.tree.column("Mariage", width=40, anchor="w", stretch=False)
        self.tree.column("Sexe", width=40, anchor="w", stretch=False)
        self.tree.column("Nom", width=150, anchor="w", stretch=False)
        self.tree.column("Id", width=40, anchor="w", stretch=False)
        self.tree.column("Naissance", width=80, anchor="center", stretch=False)
        self.tree.column("Décès", width=80, anchor="w", stretch=False)
        self.tree.column("Âge", width=80, anchor="center", stretch=False)

        # Scrollbar verticale
        vsb = ttk.Scrollbar(tree_frame, orient='vertical', command=self.tree.yview)
        vsb.grid(row=0, column=1, sticky='ns')
        self.tree.configure(yscrollcommand=vsb.set)

        # Scrollbar horizontale
        hsb = ttk.Scrollbar(tree_frame, orient='horizontal', command=self.tree.xview)
        hsb.grid(row=1, column=0, sticky='ew')
        self.tree.configure(xscrollcommand=hsb.set)

        # Tag style pour placeholders
        self.tree.tag_configure('placeholder', foreground='blue')

        # Double-clic pour ajouter un individu
        self.tree.bind("<Double-1>", self.on_double_click)

    # === PROPERTY ===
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

    # === AFFICHAGE ===
    def afficher_famille(self, person_id: int) -> None:
        """Affiche la famille de la personne"""
        self.current_person_id = person_id
        self.father_id = None
        self.mother_id = None
        self.spouse_ids = []
        self.children_ids = []

        conn = sqlite3.connect(self.db.path)
        cursor = conn.cursor()
        
        if self.db.nombre_individus == 0:
            conn.close()
            return
        
        self.tree.delete(*self.tree.get_children())

        # === INDIVIDU PRINCIPAL ===
        cursor.execute(
            "SELECT id, first_name, last_name, birth_date, death_date, gender FROM persons WHERE id=?;",
            (person_id,)
        )
        person = cursor.fetchone()
        if not person:
            conn.close()
            return
        
        pid, fn, ln, birth, death, gender = person
        age: Optional[int] = calcul_age(birth, death)
        birth_fmt = format_date(birth)
        death_fmt = format_date(death)

        self.tree.insert(
            "", "end",
            values=("Individu", "1", f"{gender}", f"{fn} {ln}", f"#{pid}",
                    birth_fmt or "", death_fmt or "", age or "")
        )

        # === CONJOINTS ===
        cursor.execute(
            "SELECT id, father_id, mother_id FROM families WHERE father_id=? OR mother_id=?;",
            (pid, pid)
        )
        families_as_parent = cursor.fetchall()
        spouse_names: List[str] = []
        
        for fam_id, father_id, mother_id in families_as_parent:
            if father_id == pid and mother_id:
                self.spouse_ids.append(mother_id)
            elif mother_id == pid and father_id:
                self.spouse_ids.append(father_id)

        for sid in self.spouse_ids:
            cursor.execute(
                "SELECT id, first_name, last_name, birth_date, death_date, gender FROM persons WHERE id=?",
                (sid,)
            )
            spouse = cursor.fetchone()
            if spouse:
                sid, fn, ln, birth, death, gender = spouse
                age = calcul_age(birth, death)
                birth_fmt = format_date(birth)
                death_fmt = format_date(death)
                spouse_names.append(f"{fn} {ln}")
                self.tree.insert(
                    "", "end",
                    values=("Époux/Épouse", "1", f"{gender}", f"{fn} {ln}", f"#{sid}",
                            birth_fmt or "", death_fmt or "", age or "")
                )
                self.tree.insert("", "end", values=("", "", "", "", "", "", "", ""))

        # Placeholder si aucun conjoint
        if not self.spouse_ids:
            self.tree.insert(
                "", "end",
                values=("Ajouter Conjoint", "", "", "Ajouter le conjoint", "", "", "", ""),
                tags=('placeholder',)
            )
            self.tree.insert("", "end", values=("", "", "", "", "", "", "", ""))
        self.combo_spouse["values"] = spouse_names
        self.combo_spouse.set(spouse_names[0] if spouse_names else "")

        # === PARENTS ===
        cursor.execute("SELECT family_id FROM family_children WHERE child_id=?", (pid,))
        fam_child = cursor.fetchone()

        # --- Lire le statut EN PREMIER ---
        self._family_id_for_statut = None
        statut_famille = "unknown"
        
        if fam_child:
            fam_id = fam_child[0]
            self._family_id_for_statut = fam_id
            cursor.execute("SELECT family_status, father_id, mother_id FROM families WHERE id=?", (fam_id,))
            parents = cursor.fetchone()
            
            if parents:
                statut_famille, father_id, mother_id = parents

                # Charger les radio boutons
                if statut_famille == "father_absent":
                    self.pere_statut_var.set("father_absent")
                    self.mere_statut_var.set("unknown")
                elif statut_famille == "mother_absent":
                    self.mere_statut_var.set("mother_absent")
                    self.pere_statut_var.set("unknown")
                else:
                    self.pere_statut_var.set("unknown")
                    self.mere_statut_var.set("unknown")
                
                # Père
                if father_id:
                    self.father_id = father_id
                    cursor.execute(
                        "SELECT id, first_name, last_name, birth_date, death_date, gender FROM persons WHERE id=?",
                        (father_id,)
                    )
                    father = cursor.fetchone()
                    if father:
                        pidf, fnf, lnf, birth, death, gender = father
                        age = calcul_age(birth, death)
                        self.tree.insert(
                            "", "end",
                            values=("Père", "1", f"{gender}", f"{fnf} {lnf}", f"#{pidf}",
                                    format_date(birth), format_date(death), age or "")
                        )
                else:
                    # Texte selon statut
                    label_pere = "Père absent (mère seule)" if statut_famille == "father_absent" else "Ajouter le père"
                    self.tree.insert("", "end",
                        values=("Père", "", "", label_pere, "", "", "", ""),
                        tags=('placeholder',)
                    )
                
                # Mère
                if mother_id:
                    self.mother_id = mother_id
                    cursor.execute(
                        "SELECT id, first_name, last_name, birth_date, death_date, gender FROM persons WHERE id=?",
                        (mother_id,)
                    )
                    mother = cursor.fetchone()
                    if mother:
                        pidm, fnm, lnm, birth, death, gender = mother
                        age = calcul_age(birth, death)
                        self.tree.insert(
                            "", "end",
                            values=("Mère", "1", f"{gender}", f"{fnm} {lnm}", f"#{pidm}",
                                    format_date(birth), format_date(death), age or "")
                        )
                else:
                    label_mere = "Mère absente (père seul)" if statut_famille == "mother_absent" else "Ajouter la mère"
                    self.tree.insert("", "end",
                        values=("Mère", "", "", label_mere, "", "", "", ""),
                        tags=('placeholder',)
                    )
                
                self.tree.insert("", "end", values=("", "", "", "", "", "", "", ""))
        else:
            # Pas de famille connue
            self.pere_statut_var.set("unknown")
            self.mere_statut_var.set("unknown")
            self.tree.insert(
                "", "end",
                values=("Père", "", "", "Ajouter le père", "", "", "", ""),
                tags=('placeholder',)
            )
            self.tree.insert(
                "", "end",
                values=("Mère", "", "", "Ajouter la mère", "", "", "", ""),
                tags=('placeholder',)
            )
            self.tree.insert("", "end", values=("", "", "", "", "", "", "", ""))
	    # === STATUT FAMILLE ===
        # NOTE : self._family_id_for_statut a déjà été correctement renseigné
        # plus haut (branche `if fam_child:`) s'il existe une famille en base.
        # Ne PAS le réinitialiser ici sous peine de recréer une famille en double
        # à chaque sauvegarde de statut (cf. _sauvegarder_statut).
        pere_manquant  = (self.father_id is None)   # ← dérivé de ce qu'on vient de lire
        mere_manquante = (self.mother_id is None)   # ← idem

        """if fam_child:
            self._family_id_for_statut = fam_id
            result = self.db.execute_query_list(
                "SELECT family_status, father_id, mother_id FROM families WHERE id=?",
                (fam_id,)
            )
            if result:
                statut = result[0][0]
                # Appliquer le statut au bon radio bouton
                if statut == "father_absent":
                    self.pere_statut_var.set("father_absent")
                    self.mere_statut_var.set("unknown")
                elif statut == "mother_absent":
                    self.mere_statut_var.set("mother_absent")
                    self.pere_statut_var.set("unknown")
                else:
                    self.pere_statut_var.set("unknown")
                    self.mere_statut_var.set("unknown")
        else:
            # Pas de famille du tout — les deux sont inconnus
           # pere_manquant  = True
            # mere_manquante = True
            self.pere_statut_var.set("unknown")
            self.mere_statut_var.set("unknown")
            """
        # Afficher le LabelFrame seulement si un parent est manquant
        print (f"Statut famille : père manquant={pere_manquant}")
        print(f"Statut famille : mère manquante={mere_manquante}")
        if pere_manquant or mere_manquante:
            self.frm_statut.grid(row=1, column=0, sticky='ew', padx=5, pady=(0, 3))
            # Activer/désactiver les lignes selon qui manque
            #for child in self.frm_statut.winfo_children():
            #    child.configure(state='normal')
            #if not pere_manquant:
                # Griser la ligne père si le père est connu
             #   for w in self.frm_statut.grid_slaves(row=0):
             #       w.configure(state='disabled')
            #if not mere_manquante:
             #   for w in self.frm_statut.grid_slaves(row=1):
             #       w.configure(state='disabled')
        else:
            # Les deux parents sont connus — masquer le LabelFrame
            self.frm_statut.grid_remove()
        # === ENFANTS ===
        child_names: List[str] = []
        for fam_id, father_id, mother_id in families_as_parent:
            cursor.execute("SELECT child_id FROM family_children WHERE family_id=?", (fam_id,))
            enfants = cursor.fetchall()
            for (child_id,) in enfants:
                self.children_ids.append(child_id)
                cursor.execute(
                    "SELECT id, first_name, last_name, birth_date, death_date, gender FROM persons WHERE id=?",
                    (child_id,)
                )
                child = cursor.fetchone()
                if child:
                    pidc, fnc, lnc, birth, death, gender = child
                    age = calcul_age(birth, death)
                    birth_fmt = format_date(birth)
                    death_fmt = format_date(death)
                    child_names.append(f"{fnc} {lnc}")
                    self.tree.insert(
                        "", "end",
                        values=("Enfant", "1", f"{gender}", f"{fnc} {lnc}", f"#{pidc}",
                                birth_fmt or "", death_fmt or "", age or "")
                    )

        # Placeholder pour ajouter un enfant
        self.tree.insert(
            "", "end",
            values=("Ajouter Enfant", "", "", "Ajouter un Enfant", "", "", "", ""),
            tags=('placeholder',)
        )

        self.combo_children["values"] = child_names
        self.combo_children.set(child_names[0] if child_names else "")

        conn.close()

    # === NAVIGATION ===
    def go_father(self) -> None:
        """Navigue vers le père"""
        if self.father_id:
            self.afficher_famille(self.father_id)

    def go_mother(self) -> None:
        """Navigue vers la mère"""
        if self.mother_id:
            self.afficher_famille(self.mother_id)

    def go_spouse(self, event=None) -> None:
        """Navigue vers le conjoint sélectionné"""
        idx = self.combo_spouse.current()
        if idx >= 0 and idx < len(self.spouse_ids):
            self.afficher_famille(self.spouse_ids[idx])

    def go_children(self, event=None) -> None:
        """Navigue vers l'enfant sélectionné"""
        idx = self.combo_children.current()
        if idx >= 0 and idx < len(self.children_ids):
            self.afficher_famille(self.children_ids[idx])

    def get_current_person_id(self) -> Optional[int]:
        """Renvoie l'ID de l'individu principal actuellement affiché"""
        return self.current_person_id

    # === DOUBLE-CLIC / AJOUT ===
    def on_double_click(self, event: tk.Event) -> None:
        """Gère le double-clic sur une ligne placeholder"""
        sel = self.tree.selection()
        if not sel:
            return
        
        item = sel[0]
        vals = self.tree.item(item, "values")
        role = vals[0]
        name_field = vals[3]
        id_person = vals[4]
        
        print(f"Double-clic sur rôle='{role}', name_field='{name_field}' , id= {id_person}")
        
        # Vérifier si c'est un placeholder
        tags = self.tree.item(item, "tags")
        if 'placeholder' not in tags:
            target = id_person
            self._open_add_person_dialog(target)

        # Déterminer le type d'ajout
        if role == "Ajouter Conjoint":
            target = "conjoint"
        elif role == "Ajouter Enfant":
            target = "enfant"
        elif role == "Père":
            target = "pere"
        elif role == "Mère":
            target = "mere"
        else:
            if "père" in str(name_field).lower():
                target = "pere"
            elif "mère" in str(name_field).lower():
                target = "mere"
            else:
                return

        self._open_add_person_dialog(target)

    def _open_add_person_dialog(self, target: str) -> None:
        """Ouvre la fenêtre d'édition pour ajouter une personne"""
        print (f"Ouverture édition pour ajout de: {target}")    
        if "#" in target:
            person_id = int(target.strip("#"))
            print (f" Ouverture édition pour personne ID:, {person_id}")
            dlg = FenetreEditionIndividu(self, self.db, person_id=person_id)
        else:
            dlg = FenetreEditionIndividu(self, self.db)
        self.wait_window(dlg)  # ← attend que la fenêtre soit fermée
    
    # Récupérer l'ID de la personne créée ou éditée
        new_person_id = getattr(dlg, 'person_id', None)
        if new_person_id:
            print(f"Personne enregistrée avec ID : {new_person_id}")
            if target == "conjoint":
                self._handle_new_spouse(new_person_id)
            if target == "enfant":
                self._add_child_to_family(new_person_id)
            if target == "pere":
                print(f"Création lien père (ID {new_person_id})")
                # Créer une famille avec ce parent et relier la personne courante comme enfant
            if target == "mere":
                print(f"Création lien mère (ID {new_person_id})")
                # Créer une famille avec ce parent et relier la personne courante comme enfant
            self.afficher_famille(self.current_person_id)  # rafraîchir l'affichage
        # faire ce que vous voulez avec l'ID ici

    # === MÉTHODES D'INSERTION (ton code existant) ===
    def _insert_person(self, first_name: str, last_name: str, gender: str = "U", 
                      birth_date: Optional[str] = None) -> Optional[int]:
        """Insère une personne dans la table persons et retourne son id"""
        try:
            new_id = self.db.add_person(first_name, last_name, gender, birth_date)
            return new_id
        except Exception as e:
            print(f"Erreur insertion personne via DB: {e}")
            return None

    def _create_family_for_spouse(self, spouse_id: int) -> Optional[int]:
        """Crée une nouvelle famille liant la personne courante et le conjoint"""
        try:
            fam_id = self.db.create_family_for_spouse(self.current_person_id, spouse_id)
            return fam_id
        except Exception as e:
            print(f"Erreur création famille (conjoint) via DB: {e}")
            return None

    def _create_parent_and_link(self, parent_id: int, role: str = 'father') -> Optional[int]:
        """Crée une famille avec parent_id et relie la personne courante comme enfant"""
        try:
            fam_id = self.db.create_parent_and_link(parent_id, self.current_person_id, role=role)
            return fam_id
        except Exception as e:
            print(f"Erreur création parent/link via DB: {e}")
            return None

    def _add_child_to_family(self, child_id: int) -> Optional[int]:
        """Ajoute un enfant à une famille existante"""
        try:
            fam_id = self.db.add_child_to_parent(self.current_person_id, child_id)
            return fam_id
        except Exception as e:
            print(f"Erreur ajout enfant via DB: {e}")
            return None
    def _sauvegarder_statut(self):
        """Sauvegarde le statut famille quand l'utilisateur change un radio bouton"""
        # if not self._family_id_for_statut:
        #     return

        pere_absent  = self.pere_statut_var.get() == "father_absent"
        mere_absente = self.mere_statut_var.get() == "mother_absent"

        if pere_absent:
            statut = "father_absent"
        elif mere_absente:
            statut = "mother_absent"
        else:
            statut = "unknown"
        # Créer la famille si elle n'existe pas encore
        if not self._family_id_for_statut:
            fam_id = self.db.create_family(
                father_id=self.father_id,
                mother_id=self.mother_id,
                family_status=statut
            )
            if fam_id and self.current_person_id:
                self.db.execute_update(
                    "INSERT OR IGNORE INTO family_children (family_id, child_id) VALUES (?, ?)",
                    (fam_id, self.current_person_id)
                )
                self._family_id_for_statut = fam_id
        else:
            self.db.set_family_status(self._family_id_for_statut, statut)

        # Mettre à jour visuellement le placeholder dans le treeview
        for item in self.tree.get_children():
            vals = list(self.tree.item(item, "values"))
            if vals[0] == "Père" and pere_absent:
                vals[3] = "Père absent (mère seule)"
                self.tree.item(item, values=vals)
            elif vals[0] == "Mère" and mere_absente:
                vals[3] = "Mère absente (père seul)"
                self.tree.item(item, values=vals)