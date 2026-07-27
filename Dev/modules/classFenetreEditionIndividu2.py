from pickle import GET
import tkinter as tk
print("DEBUG: tk.TclError =", getattr(tk, "TclError", None))
print("DEBUG: type(tk.TclError) =", type(getattr(tk, "TclError", None)))
print("DEBUG: issubclass(tk.TclError, BaseException) =",
      isinstance(getattr(tk, "TclError", None), type) and issubclass(tk.TclError, BaseException))

from tkinter import ttk
from modules.module2fctdate import calcul_age  # en haut du fichier, avec les autres imports

from Dev.modules.classGestionEvenements import GestionEvenements
from Dev.modules.classOngletRelations import OngletRelations

# Module-level cache pour l'élément de style et les images
_VBA20_registered = False
_VBA20_unchecked = None
_VBA20_checked = None

def create_checkbox_style(root):
    """
    Crée (une seule fois) un élément ttk personnalisé 'VBA20.indicator' avec deux images
    (unchecked / checked). Renvoie les deux PhotoImage pour les stocker et éviter
    leur destruction par le garbage collector.
    """
    global _VBA20_registered, _VBA20_unchecked, _VBA20_checked

    style = ttk.Style(root)

    # Si l'élément existe déjà, réutiliser les images si elles ont été créées
    try:
        if "VBA20.indicator" in style.element_names():
            if _VBA20_unchecked is not None and _VBA20_checked is not None:
                return _VBA20_unchecked, _VBA20_checked
            # sinon on continue et recrée les images locales (élément déjà déclaré)
    except Exception:
        # Ne pas échouer sur une interrogation non supportée ; on essayera de créer l'élément ensuite.
        pass

    # --- Images 20x20 (créées avec master=root pour assurer liaison au bon Tk) ---
    unchecked = tk.PhotoImage(master=root, width=20, height=20)
    unchecked.put(("white",), to=(1, 1, 19, 19))

    for i in range(20):
        unchecked.put(("black",), to=(i, 0))       # haut
        unchecked.put(("black",), to=(i, 19))      # bas
        unchecked.put(("black",), to=(0, i))       # gauche
        unchecked.put(("black",), to=(19, i))      # droite

    # Case cochée : copier la case vide puis dessiner une coche
    checked = tk.PhotoImage(master=root, width=20, height=20)
    checked.tk.call(checked, "copy", unchecked)

    # Coche simple
    for x, y in [(5, 10), (6, 11), (7, 12), (8, 13), (9, 12), (10, 11), (11, 10), (12,9), (13,8),
                 (8, 14), (9, 13), (10, 12), (11, 11), (12,10), (13,9)]:
        checked.put(("red",), to=(x, y))

    # Tenter de créer l'élément ; si déjà présent on ignore l'erreur
    try:
        style.element_create(
            "VBA20.indicator",        # nom interne
            "image", unchecked,
            ("selected", checked)
        )
    except tk.TclError:
        # Duplicate element ou autre erreur Tcl : on ignore car l'élément peut déjà exister
        pass

    # Définition du layout du Checkbutton (écrase/pose le layout quel que soit l'état)
    try:
        style.layout(
            "VBA20.TCheckbutton",
            [
                ("Checkbutton.padding", {
                    "children": [
                        ("VBA20.indicator", {"side": "left"}),
                        ("Checkbutton.label", {"side": "left", "expand": 1})
                    ]
                })
            ]
        )
    except Exception:
        # Si layout n'est pas possible pour une raison quelconque, on ne lève pas l'exception ici.
        pass

    # Mémoriser pour réutilisation et éviter GC
    _VBA20_registered = True
    _VBA20_unchecked = unchecked
    _VBA20_checked = checked

    return unchecked, checked


class FenetreEditionIndividu(tk.Toplevel):
    def __init__(self, parent, db, person_id=None):
        """
        parent: fenêtre parent
        db: instance de la base de données
        person_id: si None = nouvelle personne, sinon édition
        """
        print("on entre dans edit individu dev/individu2")
        # Chemin du module pour vérifier quel fichier est chargé
        try:
            print("__file__:", __file__)
        except NameError:
            print("__file__ not defined")

        try:
            super().__init__(parent)
            print("super().__init__ OK")

            self.db = db
            self.person_id = person_id
            self.person = None
            self.parent = parent
            print("attrs initialisés :", "person_id=", person_id)

            if person_id:
                # Mode édition
                self.person = db.get_person(person_id)
                self.title(f"Édition - {self.person.full_name}")
                inscription = self.person.full_name
                print("mode édition, titre défini")
            else:
                # Mode création
                self.title("Nouvelle personne")
                inscription = "Nouvelle personne"   
                print("mode création, titre défini")

            self.geometry("750x650")
            print("geometry définie")

            # Créer style du Checkbutton (création unique)
            self.img_unchecked, self.img_checked = create_checkbox_style(self)


            # === CONFIGURATION GRID PRINCIPALE ===
            self.grid_rowconfigure(0,weight=0)      # toolbar
            self.grid_rowconfigure(1, weight=0)    # Label inscription
            self.grid_rowconfigure(5, weight=1)    # Notebook extensible
            self.grid_rowconfigure(9, weight=0)    # Espace avant boutons

            self.grid_rowconfigure(10, weight=0)    # Boutons fixes
            self.grid_columnconfigure(0, weight=1)
            self.grid_columnconfigure(1, weight=0)  
            print("grid principale configurée")
            
            # === Toolbar (à développer) ===
            self.toolbar = tk.Frame(self, height=40, bg='#E3EAE9')
            self.toolbar.grid(row=0, column=0, sticky='ew')
            self.creer_toolbar_indiv()
            print("toolbar créée et griddée") 
            
            # ---- CONTENEUR DU NOTEBOOK + LABEL ----
            top_bar = ttk.Frame(self)
            # top_bar.pack(fill="x", pady=(5,0))
            top_bar.grid(row=1, column=0, sticky="w")

            #notebook = ttk.Notebook(top_bar)
            # notebook.grid(row=0, column=0, sticky="w")

            # >>> Label aligné à droite de la barre des onglets <<<
            self.label_nom = ttk.Label(top_bar, text=inscription,font=('Arial', 10, 'bold'))
            self.label_nom.grid(row=0, column=1, sticky="nw")            #, padx=10)

            # Permet au label de se coller à droite
            top_bar.columnconfigure(0, weight=100)
            top_bar.columnconfigure(1, weight=0)

            #label inscription
            #self.label_nom=tk.Label(self, text=inscription,font=('Arial', 10, 'bold'))
            #self.label_nom.grid(row=1, column=1, sticky='w')

            # === NOTEBOOK ===
            self.notebook = ttk.Notebook(top_bar)
            print("notebook créé :", self.notebook)
            self.notebook.grid(row=0, column=0, sticky="w")     # , padx=10, pady=(10, 5))
            print("notebook griddé")

            # Créer les onglets
            print("➡ appel creer_onglet_general() - callable:",
                  callable(getattr(self, 'creer_onglet_general', None)))
            self.onglet_general = self.creer_onglet_general()
            print("🔍 Onglet général créé :", self.onglet_general)
            print("🔍 Type :", type(self.onglet_general))
            self.onglet_notes = self.creer_onglet_notes()
            self.onglet_sources = self.creer_onglet_sources()
            self.onglet_media = self.creer_onglet_media()
            self.onglet_relations = OngletRelations(self.notebook, self.db,person_id=self.person_id)

            self.notebook.add(self.onglet_general, text="Général")
            self.notebook.add(self.onglet_notes, text="Notes")
            self.notebook.add(self.onglet_sources, text="Sources")
            self.notebook.add(self.onglet_media, text="Médias")
            
            self.notebook.add(self.onglet_relations, text="Relations")

            # Forcer la sélection et le rendu de l'onglet "Général" (diagnostic)
            # self.notebook.select(self.onglet_general)
            # try:
            #    self.onglet_general.update_idletasks()
            # except Exception as e:
            #    print("update_idletasks() a levé :", e)
           # self.fram_event = GestionEvenements(self.onglet_general, self.db, self.person_id)  #; self.onglet_general.add(self.fram_event, text="Événements")
           #  print("🔍 Type :", type(self.fram_event))

            # === BOUTONS DE VALIDATION ===
            self.creer_boutons_action()
            print("boutons créés")

            # Charger les données si édition
            if self.person:
               # self.charger_donnees()
                print("données chargées (édition)")
        except Exception as exc:
            import traceback
            print("❌ Exception dans FenetreEditionIndividu.__init__ :")
            traceback.print_exc()
            # Ne pas laisser l'exception silencieuse ; retourne pour permettre inspection
            return
    
    def creer_toolbar_indiv(self):
        """Crée la barre d'outils"""
        toolbar = tk.Frame(self, bd=1, relief=tk.RAISED)
        toolbar.grid(row=0, column=0, sticky='ew')

        # Configuration : tous les boutons alignés à gauche
        boutons = [
            "🔙 Sortir", "➕ Ajouter", "✏️ Editer", "🗑️ Supp",
            "Copier", "Coller", "⬆️ Haut", "⬇️ Bas", "Classer"
        ]

        self.bouton_refs = {}
        for i, nom in enumerate(boutons):
            btn = tk.Button(toolbar, text=nom, relief=tk.FLAT, width=8, bg='#E3EAE9')
            btn.grid(row=0, column=i, padx=1, pady=1)
            self.bouton_refs[nom] = btn

        # Associer la commande Sortir
        self.bouton_refs["🔙 Sortir"].config(command=lambda: self.enregistrer())

        # COMMANDES DES ÉVÉNEMENTS : on appelle des wrappers qui appellent
        # les méthodes de l'instance GestionEvenements (self.fram_event)
        # Ces wrappers gèrent le cas où self.fram_event n'existe pas encore.
        self.bouton_refs["➕ Ajouter"].config(command=self._toolbar_ajouter)
        self.bouton_refs["✏️ Editer"].config(command=self._toolbar_editer)
        self.bouton_refs["🗑️ Supp"].config(command=self._toolbar_supprimer)
        self.bouton_refs["⬆️ Haut"].config(command=self._toolbar_monter)
        self.bouton_refs["⬇️ Bas"].config(command=self._toolbar_descendre)

    # ---------- Wrappers pour appeler les méthodes de GestionEvenements ----------
    def _toolbar_ajouter(self) -> None:
        """Wrapper -> fram_event.ajouter_evenement()"""
        try:
            if getattr(self, "fram_event", None):
                self.fram_event.ajouter_evenement()
            else:
                from tkinter import messagebox
                messagebox.showwarning("Attention", "Onglet Événements non initialisé.", parent=self)
        except Exception as e:
            from tkinter import messagebox
            messagebox.showerror("Erreur", f"Erreur lors de l'ouverture du dialogue d'ajout :\n{e}", parent=self)

    def _toolbar_editer(self) -> None:
        """Wrapper -> fram_event.modifier_evenement()"""
        try:
            if getattr(self, "fram_event", None):
                self.fram_event.modifier_evenement()
            else:
                from tkinter import messagebox
                messagebox.showwarning("Attention", "Onglet Événements non initialisé.", parent=self)
        except Exception as e:
            from tkinter import messagebox
            messagebox.showerror("Erreur", f"Erreur lors de la modification :\n{e}", parent=self)

    def _toolbar_supprimer(self) -> None:
        """Wrapper -> fram_event.supprimer_evenement()"""
        try:
            if getattr(self, "fram_event", None):
                self.fram_event.supprimer_evenement()
            else:
                from tkinter import messagebox
                messagebox.showwarning("Attention", "Onglet Événements non initialisé.", parent=self)
        except Exception as e:
            from tkinter import messagebox
            messagebox.showerror("Erreur", f"Erreur lors de la suppression :\n{e}", parent=self)

    def _toolbar_monter(self) -> None:
        """Wrapper -> fram_event.monter_evenement()"""
        try:
            if getattr(self, "fram_event", None):
                self.fram_event.monter_evenement()
            else:
                from tkinter import messagebox
                messagebox.showwarning("Attention", "Onglet Événements non initialisé.", parent=self)
        except Exception as e:
            from tkinter import messagebox
            messagebox.showerror("Erreur", f"Erreur lors du déplacement vers le haut :\n{e}", parent=self)

    def _toolbar_descendre(self) -> None:
        """Wrapper -> fram_event.descendre_evenement()"""
        try:
            if getattr(self, "fram_event", None):
                self.fram_event.descendre_evenement()
            else:
                from tkinter import messagebox
                messagebox.showwarning("Attention", "Onglet Événements non initialisé.", parent=self)
        except Exception as e:
            from tkinter import messagebox
            messagebox.showerror("Erreur", f"Erreur lors du déplacement vers le bas :\n{e}", parent=self)
    
    def creer_onglet_general(self):
        """Onglet Général avec formulaire complet"""
        print("↪ entrer creer_onglet_general()")
        frame = ttk.Frame(self.notebook, padding=10)
                
        # Configuration des colonnes
        frame.grid_rowconfigure(0, weight=0) # frame identité
        frame.grid_rowconfigure(1, weight=1) # treeview evenement
        frame.grid_rowconfigure(2, weight=0) # note bas
        frame.columnconfigure(0, weight=0)  # Labels (taille fixe)
        frame.columnconfigure(1, weight=1)  # Champs (extensibles)
        
        row = 0
        
        # =============================
        # SECTION IDENTITÉ
        # =============================
        frameid = ttk.LabelFrame(frame, text="informations")
        frameid.grid(row=0, column=0, columnspan=2, sticky='ew', pady=(0, 10))
        tk.Label(frameid, text="Genre :").grid(
            row=0           , column=0, sticky='e', padx=(0, 10), pady=5
        )
        frame_genre = tk.Frame(frameid)
        frame_genre.grid(row=0, column=1, sticky='w', pady=5)
        
        # Valeur initiale sûre pour le genre (gère None / format inattendu)
        _initial_gender = ""
        if self.person:
            _initial_gender = (getattr(self.person, "gender", "") or "").upper()
        if _initial_gender not in ("M", "F", "U"):
            _initial_gender = "M"  # ou "U" si vous préférez 'Inconnu' par défaut

        self.genre_var = tk.StringVar(value=_initial_gender)

        # --- Style ttk pour les Radiobuttons (look moderne) ---
        style = ttk.Style(self)
        style_name = "Genre.TRadiobutton"
        # configuration de base (padding, police si souhaité)
        style.configure(style_name, padding=(6, 4))
        # mapping : essayer d'appliquer une couleur de fond quand l'état est 'selected'
        # Note : le support exact dépend du thème Tcl/Tk ; on garde aussi la mise en relief via le frame.
        style.map(style_name,
                  background=[("selected", "lightblue")],
                  foreground=[("selected", "black")])

        # Création de petits cadres contenant les Radiobuttons ttk pour l'effet de relief
        self._genre_frames: dict[str, tk.Frame] = {}

        def _make_option(parent, text, value, col):
            frm = tk.Frame(parent, bd=1, relief="groove", padx=2, pady=2)
            frm.grid(row=0, column=col, padx=(0, 6))
            rb = ttk.Radiobutton(frm, text=text, variable=self.genre_var, value=value, style=style_name)
            rb.pack(fill="both", expand=True)
            self._genre_frames[value] = frm
            return rb

        _ = _make_option(frame_genre, "Homme", "M", 2)
        _ = _make_option(frame_genre, "Femme", "F", 3)
        _ = _make_option(frame_genre, "Inconnu", "U", 4)

        # couleur / relief par défaut sauvegardés pour restaurer l'état non sélectionné
        self._genre_default_bg = next(iter(self._genre_frames.values())).cget("bg")
        self._genre_default_relief = next(iter(self._genre_frames.values())).cget("relief")

        # Callback qui met en évidence le cadre du choix : bg + relief
        def _update_genre_highlight(*_):
            sel = self.genre_var.get()
            for val, frm in self._genre_frames.items():
                if val == sel:
                    frm.config(bg="lightblue", relief="groove", bd=2)
                    # tenter aussi de propager la couleur au child ttk (selon thème)
                    for child in frm.winfo_children():
                        try:
                            child.configure(background="lightblue")
                        except Exception:
                            pass
                else:
                    frm.config(bg=self._genre_default_bg, relief=self._genre_default_relief, bd=1)
                    for child in frm.winfo_children():
                        try:
                            child.configure(background=self._genre_default_bg)
                        except Exception:
                            pass

        # lier la trace (compatibilité)
        try:
            self.genre_var.trace_add("write", _update_genre_highlight)
        except Exception:
            self.genre_var.trace("w", _update_genre_highlight)

        # initialiser l'état visuel
        _update_genre_highlight()
        
        # === Calcul de l'état 'En Vie' selon la règle :
        # en_vie = True  iff (death_date is None) and (age is None or age < 110)
        _initial_en_vie = True
        if self.person:
            death = getattr(self.person, "death_date", None)
            birth = getattr(self.person, "birth_date", None)
            if death:
                _initial_en_vie = False
            else:
                try:
                    age = calcul_age(birth, None)  # calcul_age accepte birth, death
                    # si calcul_age renvoie None, on considère personne potentiellement en vie
                    if age is not None and age >= 110:
                        _initial_en_vie = False
                    else:
                        _initial_en_vie = True
                except Exception:
                    # défaut sûr si erreur dans calcul_age
                    _initial_en_vie = True

        self.en_vie = tk.BooleanVar(value=_initial_en_vie)

        chk_envie = ttk.Checkbutton(
            frameid,
            text="  En Vie",
            variable=self.en_vie,
            style="VBA20.TCheckbutton"
        )
        chk_envie.grid(row=0, column=5, padx=(20, 5), pady=5, sticky="w")
        

       # tk.Label(
       #     frame, 
       #     text="IDENTITÉ", 
       #     font=('Arial', 10, 'bold')
       # ).grid(row=1, column=0, sticky='w', pady=(0, 10))
       # row += 1
        
        # Nom
        tk.Label(frameid, text="Nom * :").grid(
            row=2, column=0, sticky='e', padx=(0, 10), pady=5
        )
        initial_nom = getattr(self.person, "last_name", "") or ""
        self.entry_nom_var = tk.StringVar(value=initial_nom)
        self.entry_nom = tk.Entry(frameid, width=20, textvariable=self.entry_nom_var)
        self.entry_nom.grid(row=2, column=1, sticky='ew', pady=5)
        row += 1
        
        # Prénom
        tk.Label(frameid, text="Prénom * :").grid(
            row=3, column=0, sticky='e', padx=(0, 10), pady=5
        )
        initial_prenom = getattr(self.person, "first_name", "") or ""
        self.entry_prenom_var = tk.StringVar(value=initial_prenom)  
        self.entry_prenom = tk.Entry(frameid, width=20, textvariable=self.entry_prenom_var)
        self.entry_prenom.grid(row=3, column=1, sticky='ew', pady=5)
        row += 1
        
        # Surnom
        tk.Label(frameid, text="Surnom :").grid(
            row=4, column=0, sticky='e', padx=(0, 10), pady=5
        )
        self.entry_surnom = tk.Entry(frameid, width=40)
        self.entry_surnom.grid(row=4, column=1, sticky='ew', pady=5)
        row += 1
        
        tree_frame = ttk.LabelFrame(frame, text="Evenements")
        tree_frame.grid(row=2, column=0, sticky='nsew', padx=5, pady=5)
        self.fram_event = GestionEvenements(tree_frame, self.db, self.person_id)  # ; self.tree_frame.add(self.fram_event, text="Événements")
        """
        tk.Label(tree_frame, text="Genre :").grid(
            row=0           , column=0, sticky='e', padx=(0, 10), pady=5
        )
       
        # Configuration du tree_frame
        tree_frame.grid_rowconfigure(0, weight=0)
        tree_frame.grid_columnconfigure(0, weight=1)

        # Définir les colonnes
        colonnes = ("Event", "I/C", "Prive", "Sûr", "C1", "C2", "Date", "Info")

        # TreeView
        self.tree = ttk.Treeview(tree_frame, columns=colonnes, show="headings")
        self.tree.grid(row=0, column=0, sticky='nsew')

        # Headers
        self.tree.heading("Event", text="Event")
        self.tree.heading("I/C", text="")
        self.tree.heading("Prive", text="")
        self.tree.heading("Sûr", text="Sûr")
        self.tree.heading("C1", text="")
        self.tree.heading("C2", text="")
        self.tree.heading("Date", text="Date")
        self.tree.heading("Info", text="Informations Diverses")

        # Largeurs des colonnes
        self.tree.column("Event", width=60, anchor="w", stretch=False)
        self.tree.column("I/C", width=30, anchor="w", stretch=False)
        self.tree.column("Prive", width=30, anchor="w", stretch=False)
        self.tree.column("Sûr", width=30, anchor="w", stretch=False)
        self.tree.column("C1", width=30, anchor="w", stretch=False)
        self.tree.column("C2", width=30, anchor="center", stretch=False)
        self.tree.column("Date", width=100, anchor="w", stretch=False)
        self.tree.column("Info", width=200, anchor="center", stretch=False)

        # Scrollbar verticale
        vsb = ttk.Scrollbar(tree_frame, orient='vertical', command=self.tree.yview)
        vsb.grid(row=0, column=1, sticky='ns')
        self.tree.configure(yscrollcommand=vsb.set)

        # Scrollbar horizontale
        hsb = ttk.Scrollbar(tree_frame, orient='horizontal', command=self.tree.xview)
        hsb.grid(row=1, column=0, sticky='ew')
        self.tree.configure(xscrollcommand=hsb.set)
        
        """

        # Note en bas
        tk.Label(
            frameid, 
            text="* Champs obligatoires",
            font=('Arial', 8, 'italic'),
            foreground='gray'
        ).grid(row=5, column=0, columnspan=2, sticky='w', pady=(20, 0))
        
        # Label de test visible pour confirmer le rendu
       # tk.Label(frame, text="TEST ONGLET GÉNÉRAL", background='yellow').grid(
        #    row=4, column=0, columnspan=2, sticky='ew', pady=(10, 0)
       #  )
        
        print("↪ sortir creer_onglet_general()")
        return frame
    
    def creer_onglet_notes(self):
        """Onglet Notes avec zone de texte"""
        frame = ttk.Frame(self.notebook, padding=10)
        
        # Configuration grid
        frame.grid_rowconfigure(0, weight=1)
        frame.grid_columnconfigure(0, weight=1)
        
        # Zone de texte avec scrollbar
        text_frame = tk.Frame(frame)
        text_frame.grid(row=0, column=0, sticky='nsew')
        
        # Scrollbar verticale
        scrollbar = tk.Scrollbar(text_frame)
        scrollbar.grid(row=0, column=1, sticky='ns')

        # Widget Text
        self.notes_text = tk.Text(
            text_frame, 
            wrap='word', 
            yscrollcommand=scrollbar.set,
            font=('Arial', 10)
        )
        self.notes_text.grid(row=0, column=0, sticky='nsew')
        scrollbar.config(command=self.notes_text.yview)
        
        # Configuration du text_frame
        text_frame.grid_rowconfigure(0, weight=1)
        text_frame.grid_columnconfigure(0, weight=1)
        
        return frame
    
    def creer_onglet_sources(self):
        """Onglet Sources"""
        frame = ttk.Frame(self.notebook, padding=10)
        
        # Configuration grid
        frame.grid_rowconfigure(0, weight=1)  # Liste extensible
        frame.grid_rowconfigure(1, weight=0)  # Boutons fixes
        frame.grid_columnconfigure(0, weight=1)
        
        # Liste des sources (à développer)
        tk.Label(
            frame, 
            text="Liste des sources (à développer)",
            font=('Arial', 10)
        ).grid(row=0, column=0, pady=20)
        
        # Boutons d'action
        btn_frame = tk.Frame(frame)
        btn_frame.grid(row=1, column=0, sticky='ew', pady=(10, 0))
        
        tk.Button(btn_frame, text="Ajouter").grid(row=0, column=0, padx=5)
        tk.Button(btn_frame, text="Modifier").grid(row=0, column=1, padx=5)
        tk.Button(btn_frame, text="Supprimer").grid(row=0, column=2, padx=5)
        
        return frame
    
    def creer_onglet_media(self):
        """Onglet Médias"""
        frame = ttk.Frame(self.notebook, padding=10)
        
        # Configuration grid
        frame.grid_rowconfigure(0, weight=1)
        frame.grid_columnconfigure(0, weight=1)
        
        # Galerie (à développer)
        tk.Label(
            frame, 
            text="Galerie de médias (à développer)",
            font=('Arial', 10)
        ).grid(row=0, column=0)
        
        return frame
    
    def creer_boutons_action(self):
        """Barre de boutons en bas"""
        frame_btn = tk.Frame(self)
        frame_btn.grid(row=6, column=0, sticky='ew', padx=10, pady=(5, 10))
        
        # Configuration : boutons à droite
        frame_btn.grid_columnconfigure(0, weight=1)  # Espace extensible à gauche
        
        tk.Button(
            frame_btn, 
            text="Annuler", 
            command=self.destroy,
            width=10
        ).grid(row=0, column=1, padx=5)
        
        tk.Button(
            frame_btn, 
            text="Enregistrer", 
            command=self.enregistrer,
            width=10
        ).grid(row=0, column=2, padx=5)
    
    def charger_donnees(self):
        """Remplit les champs avec les données existantes"""
        if not self.person:
            return
        
        # Remplir les champs
        self.entry_nom.insert(0, self.person.last_name or '')
        self.entry_prenom.insert(0, self.person.first_name or '')
        self.genre_var.set(self.person.gender or 'M')
        """
        if self.person.birth_date:
            self.entry_birth_date.insert(0, self.person.birth_date)
        if self.person.birth_place:
            self.entry_birth_place.insert(0, self.person.birth_place)
        
        if self.person.death_date:
            self.entry_death_date.insert(0, self.person.death_date)
        if self.person.death_place:
            self.entry_death_place.insert(0, self.person.death_place)
        
        if self.person.occupation:
            self.entry_occupation.insert(0, self.person.occupation)
        
        if self.person.note:
            self.notes_text.insert('1.0', self.person.note)
            """
        
        print(f"✅ Données chargées pour {self.person.full_name}")
    
    def enregistrer(self):
        """Sauvegarde les modifications"""
        # Récupérer les valeurs
        nom = self.entry_nom.get().strip()
        prenom = self.entry_prenom.get().strip()
        genre = self.genre_var.get()  # ← récupération du genre
        
        # Validation
        if not nom and not prenom:
            from tkinter import messagebox
            messagebox.showwarning(
                "Champs obligatoires",
                "Veuillez saisir au moins un nom ou un prénom."
            )
            return
        
        # Créer le dictionnaire de données
        raw = {
            'last_name': nom,
            'first_name': prenom,
            'gender': genre,     # ← ajout dans le dictionnaire
        }
        """
            'birth_date': self.entry_birth_date.get().strip() or None,
            'birth_place': self.entry_birth_place.get().strip() or None,
            'death_date': self.entry_death_date.get().strip() or None,
            'death_place': self.entry_death_place.get().strip() or None,
            'occupation': self.entry_occupation.get().strip() or None,
            'note': self.notes_text.get('1.0', 'end-1c').strip() or None
        }
            """
        # enlève les clés dont la valeur est None
        data = {k: v for k, v in raw.items() if v is not None}
        
        # Sauvegarder dans la DB
        if self.person_id:
            # Mise à jour
            print(f"💾 Mise à jour personne {self.person_id}")
            self.db.update_person(self.person_id, **data)
        else:
            # Création
            print(f"💾 Création nouvelle personne")
            new_id = new_id = self.db.add_person(
                first_name = data.get('first_name'),
                last_name  = data.get('last_name'),
                gender     = data.get('gender','U')  
                )
            
            
            # self.person_id = new_id
            self.person_id = new_id  # ← stocker l'ID sur self AVANT destroy
        print(f"✅ Enregistré : {data}")
        self.destroy()
