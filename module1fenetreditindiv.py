class FenetreEditIndividu(tk.Toplevel):
     def __init__(self, parent, db: DB):
        super().__init__(parent)  # initialise le Toplevel
        self.db = db

        self.title("Edition Nouvel Individu")
        self.geometry("900x600")

        # ------------------------
        # 1. Menu principal
        # ------------------------
        notebook = ttk.Notebook(self)
        self.frame_event = GroupeFamilial(notebook, self.db)
        notebook.add(self.frame_event, text="Evenements")


        menubar = tk.Menu(self)
        self.config(menu=menubar)

        fichier_menu = tk.Menu(menubar, tearoff=0)
        fichier_menu.add_command(label="Nouveau")
        fichier_menu.add_command(label="Ouvrir")
        fichier_menu.add_command(label="import GEDCOM", command=lambda: ouvrir_gedcom(db.path))
        fichier_menu.add_separator()
        def quitter_appli(self, parent):
            print("fct quitter_appli")
            largeur = self.winfo_width()
            hauteur = self.winfo_height()

            # récupérer base active et id courant (par ex. via ton objet DB et frame_fam)
            base_active = self.db.path
            person_id = self.frame_fam.current_person_id

            sauvegarder_profil(base_active, str(person_id), largeur, hauteur)
            sauvegarder_config("last_id",person_id)
            self.destroy()
            parent.destroy()
        fichier_menu.add_command(label="Quitter", command=lambda: quitter_appli(self,parent))
        menubar.add_cascade(label="Fichier", menu=fichier_menu)

        personnes_menu = tk.Menu(menubar, tearoff=0)
        personnes_menu.add_command(label="Ajouter une personne", command=lambda: FenetreRecherche(root))
        menubar.add_cascade(label="Personnes", menu=personnes_menu)

        outils_menu = tk.Menu(menubar, tearoff=0)
        outils_menu.add_command(label="Options")
        menubar.add_cascade(label="Outils", menu=outils_menu)

        editeurs_menu = tk.Menu(menubar, tearoff=0)
        editeurs_menu.add_command(label="Éditeur texte")
        menubar.add_cascade(label="Éditeurs", menu=editeurs_menu)

        options_menu = tk.Menu(menubar, tearoff=0)
        options_menu.add_command(label="Préférences")
        menubar.add_cascade(label="Options", menu=options_menu)

        aide_menu = tk.Menu(menubar, tearoff=0)
        aide_menu.add_command(label="À propos")
        menubar.add_cascade(label="Aide", menu=aide_menu)

    # ------------------------
    # 3. Toolbar deplacé
    # ------------------------
        def ouvrir_recherche():
            print("ouvrir_recherche")
            FenetreRecherche(self, frame_fam, db)

        toolbar = tk.Frame(self, bd=1, relief=tk.RAISED)
        boutons = ["Nouveau", "Sauver", "Visualiser", "Recherche", "Conjoint", "Père", "Mère", "Enfant", "Doc", "Aide"]

        bouton_refs = {}
        for nom in boutons:
            btn = tk.Button(toolbar, text=nom, relief=tk.FLAT)
            btn.pack(side=tk.LEFT, padx=2, pady=2)
            bouton_refs[nom] = btn

        # ➜ Associer la commande après coup
        bouton_refs["Recherche"].config(command=ouvrir_recherche)

        toolbar.pack(side=tk.TOP, fill=tk.X)


        # ------------------------
        # 2. Onglets principaux
        # ------------------------

        s = ttk.Style()
        s.theme_use('default')
        s.configure('TNotebook.Tab', background="green3")
        s.map("TNotebook", background= [("selected", "green3")])

        # notebook = ttk.Notebook(self)
        s.configure('notebook', background='yellow3')
        # notebook.style(background="yellow3")
        notebook.pack(fill="both", expand=True)

        self.dernier_id = charger_config("last_id")
        if self.dernier_id == None:
            person_id = 55
        else:
            person_id = self.dernier_id

       #  frame_fam = GroupeFamilial(notebook,db)
        # notebook.add(frame_fam, text="Groupe familial")
        self.frame_fam.afficher_famille(person_id)

        ## frame_anc = ttk.Frame(notebook)
        ind_current = self.frame_fam.current_person_id 
        print(ind_current)
        frame_anc = OngletAscendants(notebook, db)
        notebook.add(frame_anc, text="Ancêtres")
        frame_anc.afficher_arbre(self.frame_fam.current_person_id)
        # frame_asc = OngletAscendants(notebook, db)
        # notebook.add(frame_asc, text="Ascendants")

        ####frame_desc = ttk.Frame(notebook)
        frame_desc = OngletDescendants(notebook,db)
        notebook.add(frame_desc, text="Descendants")
        ## frame_enf = OngletDescendants(notebook,db)

        frame_chron = ttk.Frame(notebook)
        notebook.add(frame_chron, text="Chronique")

        tk.Text(frame_chron, height=10).pack(fill="both", expand=True)
# ------------------------
# 4. Barre de statut
# ------------------------
        status = tk.Label(self, text=f"Base : {db.path} | Nombre d'individu : {db.nombre_individus}", bd=1, relief=tk.SUNKEN, anchor=tk.W)
        status.pack(side=tk.BOTTOM, fill=tk.X)
            # status = tk.Label(root, text="Base de données : demo | Nb personnes : 3",
            #                  bd=1, relief=tk.SUNKEN, anchor=tk.W)
            # status.pack(side=tk.BOTTOM, fill=tk.X)
        # -------------------------
        # Gestion automatique des affichages selon l'onglet
        # -------------------------
        def on_tab_change(event):
            notebook = event.widget
            tab_id = notebook.select()
            tab_text = notebook.tab(tab_id, "text")

            if tab_text == "Descendants":
                frame_desc.afficher_arbre(self.frame_fam.current_person_id)
            elif tab_text == "Ancêtres":
                frame_anc.afficher_arbre(self.frame_fam.current_person_id)
            elif tab_text == "Chronique":
                frame_chron.afficher_chronique(self.frame_fam.current_person_id)

        notebook.bind("<<NotebookTabChanged>>", on_tab_change)
        self.mainloop()
