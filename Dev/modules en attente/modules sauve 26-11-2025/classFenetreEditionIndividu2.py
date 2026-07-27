import tkinter as tk
from tkinter import ttk

class FenetreEditionIndividu(tk.Toplevel):
    def __init__(self, parent, db, person_id=None):
        """
        parent: fenêtre parent
        db: instance de la base de données
        person_id: si None = nouvelle personne, sinon édition
        """
        print("on entre dans edit individu sauve/individu2")
        super().__init__(parent)
        self.db = db
        self.person_id = person_id
        self.person = None
        
        if person_id:
            # Mode édition
            self.person = db.get_person(person_id)
            self.title(f"Édition - {self.person.full_name}")
        else:
            # Mode création
            self.title("Nouvelle personne")
        
        self.geometry("800x600")
        
        # === CONFIGURATION GRID PRINCIPALE ===
        self.grid_rowconfigure(0, weight=1)    # Notebook extensible
        self.grid_rowconfigure(1, weight=0)    # Boutons fixes
        self.grid_columnconfigure(0, weight=1)
        
        # === NOTEBOOK ===
        self.notebook = ttk.Notebook(self)
        self.notebook.grid(row=0, column=0, sticky='nsew', padx=10, pady=(10, 5))
        
        # Créer les onglets
        self.onglet_general = self.creer_onglet_general()
        self.onglet_notes = self.creer_onglet_notes()
        self.onglet_sources = self.creer_onglet_sources()
        self.onglet_media = self.creer_onglet_media()
        
        self.notebook.add(self.onglet_general, text="Général")
        self.notebook.add(self.onglet_notes, text="Notes")
        self.notebook.add(self.onglet_sources, text="Sources")
        self.notebook.add(self.onglet_media, text="Médias")
        
        # === BOUTONS DE VALIDATION ===
        self.creer_boutons_action()
        
        # Charger les données si édition
        if self.person:
            self.charger_donnees()
    
    def creer_onglet_general(self):
        """Onglet Général avec formulaire complet"""
        frame = ttk.Frame(self.notebook, padding=10)
        
        # Configuration des colonnes
        frame.columnconfigure(0, weight=0)  # Labels (taille fixe)
        frame.columnconfigure(1, weight=1)  # Champs (extensibles)
        
        row = 0
        
        # =============================
        # SECTION IDENTITÉ
        # =============================
        tk.Label(
            frame, 
            text="IDENTITÉ", 
            font=('Arial', 10, 'bold')
        ).grid(row=row, column=0, columnspan=2, sticky='w', pady=(0, 10))
        row += 1
        
        # Nom
        tk.Label(frame, text="Nom * :").grid(
            row=row, column=0, sticky='e', padx=(0, 10), pady=5
        )
        self.entry_nom = tk.Entry(frame, width=40)
        self.entry_nom.grid(row=row, column=1, sticky='ew', pady=5)
        row += 1
        
        # Prénom
        tk.Label(frame, text="Prénom * :").grid(
            row=row, column=0, sticky='e', padx=(0, 10), pady=5
        )
        self.entry_prenom = tk.Entry(frame, width=40)
        self.entry_prenom.grid(row=row, column=1, sticky='ew', pady=5)
        row += 1
        
        # Surnom
        tk.Label(frame, text="Surnom :").grid(
            row=row, column=0, sticky='e', padx=(0, 10), pady=5
        )
        self.entry_surnom = tk.Entry(frame, width=40)
        self.entry_surnom.grid(row=row, column=1, sticky='ew', pady=5)
        row += 1
        
        # Genre
        tk.Label(frame, text="Genre :").grid(
            row=row, column=0, sticky='e', padx=(0, 10), pady=5
        )
        frame_genre = tk.Frame(frame)
        frame_genre.grid(row=row, column=1, sticky='w', pady=5)
        
        self.genre_var = tk.StringVar(value='M')
        tk.Radiobutton(
            frame_genre, 
            text="Masculin", 
            variable=self.genre_var, 
            value='M'
        ).grid(row=0, column=0, padx=(0, 10))
        tk.Radiobutton(
            frame_genre, 
            text="Féminin", 
            variable=self.genre_var, 
            value='F'
        ).grid(row=0, column=1)
        row += 1
        
        # =============================
        # SECTION NAISSANCE
        # =============================
        tk.Label(
            frame, 
            text="NAISSANCE", 
            font=('Arial', 10, 'bold')
        ).grid(row=row, column=0, columnspan=2, sticky='w', pady=(20, 10))
        row += 1
        
        # Date de naissance
        tk.Label(frame, text="Date :").grid(
            row=row, column=0, sticky='e', padx=(0, 10), pady=5
        )
        self.entry_birth_date = tk.Entry(frame, width=20)
        self.entry_birth_date.grid(row=row, column=1, sticky='w', pady=5)
        row += 1
        
        # Lieu de naissance
        tk.Label(frame, text="Lieu :").grid(
            row=row, column=0, sticky='e', padx=(0, 10), pady=5
        )
        self.entry_birth_place = tk.Entry(frame)
        self.entry_birth_place.grid(row=row, column=1, sticky='ew', pady=5)
        row += 1
        
        # =============================
        # SECTION DÉCÈS
        # =============================
        tk.Label(
            frame, 
            text="DÉCÈS", 
            font=('Arial', 10, 'bold')
        ).grid(row=row, column=0, columnspan=2, sticky='w', pady=(20, 10))
        row += 1
        
        # Date de décès
        tk.Label(frame, text="Date :").grid(
            row=row, column=0, sticky='e', padx=(0, 10), pady=5
        )
        self.entry_death_date = tk.Entry(frame, width=20)
        self.entry_death_date.grid(row=row, column=1, sticky='w', pady=5)
        row += 1
        
        # Lieu de décès
        tk.Label(frame, text="Lieu :").grid(
            row=row, column=0, sticky='e', padx=(0, 10), pady=5
        )
        self.entry_death_place = tk.Entry(frame)
        self.entry_death_place.grid(row=row, column=1, sticky='ew', pady=5)
        row += 1
        
        # =============================
        # SECTION PROFESSION
        # =============================
        tk.Label(
            frame, 
            text="PROFESSION", 
            font=('Arial', 10, 'bold')
        ).grid(row=row, column=0, columnspan=2, sticky='w', pady=(20, 10))
        row += 1
        
        # Profession
        tk.Label(frame, text="Métier :").grid(
            row=row, column=0, sticky='e', padx=(0, 10), pady=5
        )
        self.entry_occupation = tk.Entry(frame)
        self.entry_occupation.grid(row=row, column=1, sticky='ew', pady=5)
        row += 1
        
        # Note en bas
        tk.Label(
            frame, 
            text="* Champs obligatoires",
            font=('Arial', 8, 'italic'),
            foreground='gray'
        ).grid(row=row, column=0, columnspan=2, sticky='w', pady=(20, 0))
        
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
        frame_btn.grid(row=1, column=0, sticky='ew', padx=10, pady=(5, 10))
        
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
        
        print(f"✅ Données chargées pour {self.person.full_name}")
    
    def enregistrer(self):
        """Sauvegarde les modifications"""
        # Récupérer les valeurs
        nom = self.entry_nom.get().strip()
        prenom = self.entry_prenom.get().strip()
        
        # Validation
        if not nom and not prenom:
            from tkinter import messagebox
            messagebox.showwarning(
                "Champs obligatoires",
                "Veuillez saisir au moins un nom ou un prénom."
            )
            return
        
        # Créer le dictionnaire de données
        data = {
            'last_name': nom,
            'first_name': prenom,
            'gender': self.genre_var.get(),
            'birth_date': self.entry_birth_date.get().strip() or None,
            'birth_place': self.entry_birth_place.get().strip() or None,
            'death_date': self.entry_death_date.get().strip() or None,
            'death_place': self.entry_death_place.get().strip() or None,
            'occupation': self.entry_occupation.get().strip() or None,
            'note': self.notes_text.get('1.0', 'end-1c').strip() or None
        }
        
        # Sauvegarder dans la DB
        if self.person_id:
            # Mise à jour
            print(f"💾 Mise à jour personne {self.person_id}")
            # self.db.update_person(self.person_id, data)
        else:
            # Création
            print(f"💾 Création nouvelle personne")
            # new_id = self.db.insert_person(data)
            # self.person_id = new_id
        
        print(f"✅ Enregistré : {data}")
        self.destroy()
