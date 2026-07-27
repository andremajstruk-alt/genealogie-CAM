print(f"Erreur lors de la mise à jour des liens familiaux: {e}")


class TreeWindow:
    def __init__(self, parent, database_connection, person_id, tree_type):
        self.parent = parent
        self.conn = database_connection
        self.cursor = self.conn.cursor()
        self.person_id = person_id
        self.tree_type = tree_type
        
        # Variables pour le dessin
        self.box_width = 120
        self.box_height = 60
        self.h_spacing = 40
        self.v_spacing = 80
        self.persons_data = {}
        
        # Créer la fenêtre
        self.window = tk.Toplevel(parent)
        self.window.title(f"Arbre Généalogique - {tree_type.capitalize()}")
        self.window.geometry("1200x800")
        
        # Frame principal avec scrollbars
        self.create_scrollable_canvas()
        
        # Charger les données et dessiner l'arbre
        self.load_person_data()
        
    def create_scrollable_canvas(self):
        """Crée un canvas avec barres de défilement"""
        # Frame principal
        main_frame = ttk.Frame(self.window)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Canvas
        self.canvas = tk.Canvas(main_frame, bg='white')
        
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(main_frame, orient=tk.VERTICAL, command=self.canvas.yview)
        h_scrollbar = ttk.Scrollbar(main_frame, orient=tk.HORIZONTAL, command=self.canvas.xview)
        
        self.canvas.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Placement
        self.canvas.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        v_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        h_scrollbar.grid(row=1, column=0, sticky=(tk.W, tk.E))
        
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(0, weight=1)
        
        # Bind pour le scroll avec la molette
        self.canvas.bind("<MouseWheel>", self._on_mousewheel)
        self.canvas.bind("<Button-4>", self._on_mousewheel)
        self.canvas.bind("<Button-5>", self._on_mousewheel)
        
    def _on_mousewheel(self, event):
        """Gestion du scroll avec la molette"""
        self.canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
    def load_person_data(self):
        """Charge les données des personnes selon le type d'arbre"""
        if self.tree_type == "ascendant":
            self.load_ancestors(self.person_id)
            self.draw_ancestor_tree()
        elif self.tree_type == "descendant":
            self.load_descendants(self.person_id)
            self.draw_descendant_tree()
        else:  # complet
            self.load_ancestors(self.person_id)
            self.load_descendants(self.person_id)
            self.draw_complete_tree()
    
    def load_ancestors(self, person_id, generation=0):
        """Charge récursivement les ancêtres d'une personne"""
        if generation > 5:  # Limiter à 5 générations
            return
            
        self.cursor.execute('''
            SELECT id, nom, prenom, sexe, date_naissance, date_deces, pere_id, mere_id
            FROM personnes WHERE id = ?
        ''', (person_id,))
        
        person_data = self.cursor.fetchone()
        if person_data:
            self.persons_data[person_id] = {
                'id': person_data[0],
                'nom': person_data[1],
                'prenom': person_data[2],
                'sexe': person_data[3],
                'date_naissance': person_data[4],
                'date_deces': person_data[5],
                'pere_id': person_data[6],
                'mere_id': person_data[7],
                'generation': generation,
                'type': 'ancestor' if generation > 0 else 'root'
            }
            
            # Charger les parents récursivement
            if person_data[6]:  # Père
                self.load_ancestors(person_data[6], generation + 1)
            if person_data[7]:  # Mère
                self.load_ancestors(person_data[7], generation + 1)
    
    def load_descendants(self, person_id, generation=0):
        """Charge récursivement les descendants d'une personne"""
        if generation > 4:  # Limiter à 4 générations
            return
            
        # Charger la personne si pas déjà chargée
        if person_id not in self.persons_data:
            self.cursor.execute('''
                SELECT id, nom, prenom, sexe, date_naissance, date_deces, pere_id, mere_id
                FROM personnes WHERE id = ?
            ''', (person_id,))
            
            person_data = self.cursor.fetchone()
            if person_data:
                self.persons_data[person_id] = {
                    'id': person_data[0],
                    'nom': person_data[1],
                    'prenom': person_data[2],
                    'sexe': person_data[3],
                    'date_naissance': person_data[4],
                    'date_deces': person_data[5],
                    'pere_id': person_data[6],
                    'mere_id': person_data[7],
                    'generation': -generation,  # Négatif pour les descendants
                    'type': 'descendant' if generation > 0 else 'root',
                    'enfants': []
                }
        
        # Charger les enfants
        self.cursor.execute('''
            SELECT id FROM personnes WHERE pere_id = ? OR mere_id = ?
        ''', (person_id, person_id))
        
        enfants = self.cursor.fetchall()
        if person_id in self.persons_data:
            self.persons_data[person_id]['enfants'] = [e[0] for e in enfants]
            
        # Charger récursivement les enfants
        for enfant in enfants:
            self.load_descendants(enfant[0], generation + 1)
    
    def draw_ancestor_tree(self):
        """Dessine l'arbre des ancêtres"""
        if not self.persons_data:
            return
            
        # Organiser par générations
        generations = {}
        for person_id, data in self.persons_data.items():
            gen = data['generation']
            if gen not in generations:
                generations[gen] = []
            generations[gen].append((person_id, data))
        
        # Dessiner génération par génération
        start_x = 600
        start_y = 100
        
        for gen in sorted(generations.keys()):
            y = start_y + gen * (self.box_height + self.v_spacing)
            persons_in_gen = generations[gen]
            
            # Calculer l'espacement horizontal
            total_width = len(persons_in_gen) * (self.box_width + self.h_spacing)
            start_x_gen = max(50, (1200 - total_width) // 2)
            
            for i, (person_id, data) in enumerate(persons_in_gen):
                x = start_x_gen + i * (self.box_width + self.h_spacing)
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
from datetime import datetime
import os
import re

class GenealogyApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("CFT Généalogie - Version Python")
        self.root.geometry("800x600")
        
        # Initialiser la base de données
        self.init_database()
        
        # Créer l'interface
        self.create_menu()
        self.create_main_interface()
        
    def init_database(self):
        """Initialise la base de données SQLite"""
        self.conn = sqlite3.connect('genealogie.db')
        self.cursor = self.conn.cursor()
        
        # Table des personnes
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS personnes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nom TEXT NOT NULL,
                prenom TEXT NOT NULL,
                nom_jeune_fille TEXT,
                sexe TEXT CHECK (sexe IN ('M', 'F')),
                date_naissance TEXT,
                lieu_naissance TEXT,
                date_deces TEXT,
                lieu_deces TEXT,
                profession TEXT,
                notes TEXT,
                pere_id INTEGER,
                mere_id INTEGER,
                date_creation TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (pere_id) REFERENCES personnes (id),
                FOREIGN KEY (mere_id) REFERENCES personnes (id)
            )
        ''')
        
        # Table des mariages
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS mariages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                epoux_id INTEGER NOT NULL,
                epouse_id INTEGER NOT NULL,
                date_mariage TEXT,
                lieu_mariage TEXT,
                date_divorce TEXT,
                notes TEXT,
                FOREIGN KEY (epoux_id) REFERENCES personnes (id),
                FOREIGN KEY (epouse_id) REFERENCES personnes (id)
            )
        ''')
        
        self.conn.commit()
        
    def create_menu(self):
        """Crée la barre de menu"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # Menu Fichier
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Fichier", menu=file_menu)
        file_menu.add_command(label="Nouvelle base", command=self.nouvelle_base)
        file_menu.add_command(label="Ouvrir", command=self.ouvrir_base)
        file_menu.add_separator()
        file_menu.add_command(label="Importer GEDCOM", command=self.importer_gedcom)
        file_menu.add_separator()
        file_menu.add_command(label="Quitter", command=self.root.quit)
        
        # Menu Personnes
        person_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Personnes", menu=person_menu)
        person_menu.add_command(label="Ajouter une personne", command=self.ajouter_personne)
        person_menu.add_command(label="Rechercher", command=self.rechercher_personne)
        
        # Menu Outils
        tools_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Outils", menu=tools_menu)
        tools_menu.add_command(label="Statistiques", command=self.afficher_stats)
        
    def create_main_interface(self):
        """Crée l'interface principale"""
        # Frame principal
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configuration du redimensionnement
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(1, weight=1)
        
        # Titre
        title_label = ttk.Label(main_frame, text="Logiciel de Généalogie CFT", 
                               font=('Arial', 16, 'bold'))
        title_label.grid(row=0, column=0, columnspan=2, pady=(0, 20))
        
        # Frame de gauche - Navigation
        nav_frame = ttk.LabelFrame(main_frame, text="Navigation", padding="10")
        nav_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 10))
        
        # Boutons de navigation
        ttk.Button(nav_frame, text="Ajouter une personne", 
                  command=self.ajouter_personne).pack(fill=tk.X, pady=2)
        ttk.Button(nav_frame, text="Liste des personnes", 
                  command=self.lister_personnes).pack(fill=tk.X, pady=2)
        ttk.Button(nav_frame, text="Rechercher", 
                  command=self.rechercher_personne).pack(fill=tk.X, pady=2)
        ttk.Button(nav_frame, text="Arbre généalogique", 
                  command=self.afficher_arbre).pack(fill=tk.X, pady=2)
        
        # Frame principal - Contenu
        self.content_frame = ttk.LabelFrame(main_frame, text="Contenu", padding="10")
        self.content_frame.grid(row=1, column=1, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.content_frame.columnconfigure(0, weight=1)
        self.content_frame.rowconfigure(0, weight=1)
        
        # Message d'accueil
        welcome_label = ttk.Label(self.content_frame, 
                                 text="Bienvenue dans votre logiciel de généalogie!\n\n"
                                      "Utilisez les boutons de navigation pour commencer.")
        welcome_label.grid(row=0, column=0)
        
    def nouvelle_base(self):
        """Crée une nouvelle base de données"""
        if messagebox.askyesno("Nouvelle base", 
                              "Créer une nouvelle base effacera toutes les données actuelles.\nContinuer ?"):
            self.cursor.execute('DELETE FROM mariages')
            self.cursor.execute('DELETE FROM personnes')
            self.conn.commit()
            messagebox.showinfo("Succès", "Nouvelle base créée avec succès!")
            
    def ouvrir_base(self):
        """Ouvre une base existante (fonctionnalité future)"""
        messagebox.showinfo("Info", "Fonctionnalité à implémenter")
        
    def ajouter_personne(self):
        """Ouvre la fenêtre d'ajout de personne"""
        self.clear_content_frame()
        
        # Titre
        title_label = ttk.Label(self.content_frame, text="Ajouter une nouvelle personne", 
                               font=('Arial', 14, 'bold'))
        title_label.grid(row=0, column=0, columnspan=2, pady=(0, 20))
        
        # Variables pour les champs
        self.vars = {
            'nom': tk.StringVar(),
            'prenom': tk.StringVar(),
            'nom_jeune_fille': tk.StringVar(),
            'sexe': tk.StringVar(),
            'date_naissance': tk.StringVar(),
            'lieu_naissance': tk.StringVar(),
            'date_deces': tk.StringVar(),
            'lieu_deces': tk.StringVar(),
            'profession': tk.StringVar(),
            'notes': tk.StringVar()
        }
        
        # Création des champs
        fields = [
            ('Nom*:', 'nom'),
            ('Prénom*:', 'prenom'),
            ('Nom de jeune fille:', 'nom_jeune_fille'),
            ('Date de naissance (JJ/MM/AAAA):', 'date_naissance'),
            ('Lieu de naissance:', 'lieu_naissance'),
            ('Date de décès (JJ/MM/AAAA):', 'date_deces'),
            ('Lieu de décès:', 'lieu_deces'),
            ('Profession:', 'profession')
        ]
        
        row = 1
        for label_text, var_name in fields:
            ttk.Label(self.content_frame, text=label_text).grid(
                row=row, column=0, sticky=tk.W, pady=2, padx=(0, 10))
            ttk.Entry(self.content_frame, textvariable=self.vars[var_name], 
                     width=30).grid(row=row, column=1, sticky=tk.W, pady=2)
            row += 1
            
        # Sexe avec radiobuttons
        ttk.Label(self.content_frame, text="Sexe*:").grid(
            row=row, column=0, sticky=tk.W, pady=2, padx=(0, 10))
        sexe_frame = ttk.Frame(self.content_frame)
        sexe_frame.grid(row=row, column=1, sticky=tk.W, pady=2)
        ttk.Radiobutton(sexe_frame, text="Masculin", variable=self.vars['sexe'], 
                       value='M').pack(side=tk.LEFT)
        ttk.Radiobutton(sexe_frame, text="Féminin", variable=self.vars['sexe'], 
                       value='F').pack(side=tk.LEFT, padx=(10, 0))
        row += 1
        
        # Notes (texte multiligne)
        ttk.Label(self.content_frame, text="Notes:").grid(
            row=row, column=0, sticky=(tk.W, tk.N), pady=2, padx=(0, 10))
        self.notes_text = tk.Text(self.content_frame, width=40, height=4)
        self.notes_text.grid(row=row, column=1, sticky=tk.W, pady=2)
        row += 1
        
        # Boutons
        button_frame = ttk.Frame(self.content_frame)
        button_frame.grid(row=row, column=0, columnspan=2, pady=20)
        ttk.Button(button_frame, text="Enregistrer", 
                  command=self.enregistrer_personne).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text="Annuler", 
                  command=self.clear_content_frame).pack(side=tk.LEFT)
        
    def enregistrer_personne(self):
        """Enregistre une nouvelle personne dans la base"""
        # Validation des champs obligatoires
        if not self.vars['nom'].get().strip() or not self.vars['prenom'].get().strip():
            messagebox.showerror("Erreur", "Le nom et le prénom sont obligatoires!")
            return
            
        if not self.vars['sexe'].get():
            messagebox.showerror("Erreur", "Veuillez sélectionner le sexe!")
            return
            
        try:
            # Insertion dans la base
            self.cursor.execute('''
                INSERT INTO personnes 
                (nom, prenom, nom_jeune_fille, sexe, date_naissance, lieu_naissance,
                 date_deces, lieu_deces, profession, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                self.vars['nom'].get().strip(),
                self.vars['prenom'].get().strip(),
                self.vars['nom_jeune_fille'].get().strip() or None,
                self.vars['sexe'].get(),
                self.vars['date_naissance'].get().strip() or None,
                self.vars['lieu_naissance'].get().strip() or None,
                self.vars['date_deces'].get().strip() or None,
                self.vars['lieu_deces'].get().strip() or None,
                self.vars['profession'].get().strip() or None,
                self.notes_text.get("1.0", tk.END).strip() or None
            ))
            
            self.conn.commit()
            messagebox.showinfo("Succès", "Personne enregistrée avec succès!")
            self.clear_content_frame()
            
        except sqlite3.Error as e:
            messagebox.showerror("Erreur base de données", f"Erreur: {e}")
            
    def lister_personnes(self):
        """Affiche la liste des personnes"""
        self.clear_content_frame()
        
        # Titre
        title_label = ttk.Label(self.content_frame, text="Liste des personnes", 
                               font=('Arial', 14, 'bold'))
        title_label.pack(pady=(0, 10))
        
        # Treeview pour afficher les personnes
        columns = ('ID', 'Nom', 'Prénom', 'Sexe', 'Naissance', 'Décès')
        tree = ttk.Treeview(self.content_frame, columns=columns, show='headings', height=15)
        
        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=100)
            
        # Scrollbar
        scrollbar = ttk.Scrollbar(self.content_frame, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        
        # Récupération des données
        self.cursor.execute('''
            SELECT id, nom, prenom, sexe, date_naissance, date_deces 
            FROM personnes ORDER BY nom, prenom
        ''')
        
        for row in self.cursor.fetchall():
            tree.insert('', tk.END, values=row)
            
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
    def rechercher_personne(self):
        """Interface de recherche"""
        messagebox.showinfo("Info", "Fonctionnalité de recherche à implémenter")
        
    def afficher_arbre(self):
        """Affiche l'interface de sélection pour l'arbre généalogique"""
        self.clear_content_frame()
        
        # Titre
        title_label = ttk.Label(self.content_frame, text="Arbre Généalogique", 
                               font=('Arial', 14, 'bold'))
        title_label.pack(pady=(0, 20))
        
        # Frame de sélection de personne
        selection_frame = ttk.LabelFrame(self.content_frame, text="Sélectionner une personne", padding="10")
        selection_frame.pack(fill=tk.X, pady=(0, 20))
        
        # Liste des personnes
        ttk.Label(selection_frame, text="Choisir la personne centrale:").pack(anchor=tk.W)
        
        # Combobox pour sélectionner la personne
        self.cursor.execute('SELECT id, nom, prenom FROM personnes ORDER BY nom, prenom')
        personnes = self.cursor.fetchall()
        
        if not personnes:
            ttk.Label(selection_frame, text="Aucune personne dans la base de données.").pack()
            return
            
        person_values = [f"{p[1]} {p[2]} (ID: {p[0]})" for p in personnes]
        self.selected_person_var = tk.StringVar()
        person_combo = ttk.Combobox(selection_frame, textvariable=self.selected_person_var, 
                                   values=person_values, state="readonly", width=50)
        person_combo.pack(pady=5)
        
        # Boutons de type d'arbre
        button_frame = ttk.Frame(selection_frame)
        button_frame.pack(pady=10)
        
        ttk.Button(button_frame, text="Arbre Ascendant (Ancêtres)", 
                  command=lambda: self.generer_arbre("ascendant")).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Arbre Descendant", 
                  command=lambda: self.generer_arbre("descendant")).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Arbre Complet", 
                  command=lambda: self.generer_arbre("complet")).pack(side=tk.LEFT, padx=5)
    
    def generer_arbre(self, type_arbre):
        """Génère l'arbre généalogique selon le type choisi"""
        if not self.selected_person_var.get():
            messagebox.showwarning("Attention", "Veuillez sélectionner une personne!")
            return
            
        # Extraire l'ID de la personne sélectionnée
        selection = self.selected_person_var.get()
        person_id = int(selection.split("ID: ")[1].split(")")[0])
        
        # Ouvrir la fenêtre d'arbre
        tree_window = TreeWindow(self.root, self.conn, person_id, type_arbre)
        tree_window.show()
        
    def afficher_stats(self):
        """Affiche les statistiques"""
        self.cursor.execute('SELECT COUNT(*) FROM personnes')
        nb_personnes = self.cursor.fetchone()[0]
        
        self.cursor.execute('SELECT COUNT(*) FROM personnes WHERE sexe = "M"')
        nb_hommes = self.cursor.fetchone()[0]
        
        self.cursor.execute('SELECT COUNT(*) FROM personnes WHERE sexe = "F"')
        nb_femmes = self.cursor.fetchone()[0]
        
        stats_text = f"""Statistiques de la base de données:

Nombre total de personnes: {nb_personnes}
Hommes: {nb_hommes}
Femmes: {nb_femmes}
"""
        
        messagebox.showinfo("Statistiques", stats_text)
        
    def clear_content_frame(self):
        """Vide le frame de contenu"""
        for widget in self.content_frame.winfo_children():
            widget.destroy()
    
    def importer_gedcom(self):
        """Lance l'import d'un fichier GEDCOM"""
        importer = GedcomImporter(self.conn)
        success = importer.import_gedcom_file()
        
        if success:
            # Actualiser la liste si elle est affichée
            self.lister_personnes()
            
    def run(self):
        """Lance l'application"""
        self.root.mainloop()
        self.conn.close()


class GedcomImporter:
    def __init__(self, database_connection):
        self.conn = database_connection
        self.cursor = self.conn.cursor()
        self.individuals = {}  # Stockage temporaire des individus
        self.families = {}     # Stockage temporaire des familles
        self.id_mapping = {}   # Mapping GEDCOM ID -> DB ID
        
    def import_gedcom_file(self):
        """Interface pour sélectionner et importer un fichier GEDCOM"""
        file_path = filedialog.askopenfilename(
            title="Sélectionner un fichier GEDCOM",
            filetypes=[("Fichiers GEDCOM", "*.ged"), ("Tous les fichiers", "*.*")]
        )
        
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as file:
                    content = file.read()
            except UnicodeDecodeError:
                # Essayer avec d'autres encodages courants
                try:
                    with open(file_path, 'r', encoding='latin-1') as file:
                        content = file.read()
                except UnicodeDecodeError:
                    with open(file_path, 'r', encoding='cp1252') as file:
                        content = file.read()
            
            return self.parse_and_import(content, file_path)
        
        return False
    
    def parse_and_import(self, content, file_path):
        """Parse le contenu GEDCOM et l'importe dans la base"""
        try:
            # Étape 1: Parser le fichier GEDCOM
            lines = content.split('\n')
            self.parse_gedcom_lines(lines)
            
            # Étape 2: Importer les individus
            imported_individuals = self.import_individuals()
            
            # Étape 3: Importer les familles et mariages
            imported_families = self.import_families()
            
            # Étape 4: Mettre à jour les liens familiaux
            self.update_family_links()
            
            self.conn.commit()
            
            messagebox.showinfo("Import réussi", 
                f"Import terminé avec succès!\n\n"
                f"Fichier: {os.path.basename(file_path)}\n"
                f"Individus importés: {imported_individuals}\n"
                f"Familles importées: {imported_families}")
            
            return True
            
        except Exception as e:
            self.conn.rollback()
            messagebox.showerror("Erreur d'import", f"Erreur lors de l'import:\n{str(e)}")
            return False
    
    def parse_gedcom_lines(self, lines):
        """Parse les lignes du fichier GEDCOM"""
        current_record = None
        current_id = None
        current_type = None
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            parts = line.split(' ', 2)
            if len(parts) < 2:
                continue
                
            level = parts[0]
            tag = parts[1]
            value = parts[2] if len(parts) > 2 else ""
            
            # Nouveau record de niveau 0
            if level == "0":
                if tag.startswith('@') and tag.endswith('@'):
                    current_id = tag[1:-1]  # Enlever les @
                    current_type = value
                    
                    if current_type == "INDI":
                        self.individuals[current_id] = {
                            'id': current_id,
                            'nom': '',
                            'prenom': '',
                            'nom_jeune_fille': '',
                            'sexe': '',
                            'date_naissance': '',
                            'lieu_naissance': '',
                            'date_deces': '',
                            'lieu_deces': '',
                            'profession': '',
                            'notes': '',
                            'pere_id': None,
                            'mere_id': None
                        }
                        current_record = self.individuals[current_id]
                        
                    elif current_type == "FAM":
                        self.families[current_id] = {
                            'id': current_id,
                            'epoux_id': '',
                            'epouse_id': '',
                            'date_mariage': '',
                            'lieu_mariage': '',
                            'enfants': [],
                            'notes': ''
                        }
                        current_record = self.families[current_id]
                        
                else:
                    current_record = None
                    current_id = None
                    current_type = None
                    
            elif current_record:
                self.parse_record_line(current_record, current_type, level, tag, value)
    
    def parse_record_line(self, record, record_type, level, tag, value):
        """Parse une ligne d'un record individuel ou famille"""
        if record_type == "INDI":
            if tag == "NAME":
                self.parse_name(record, value)
            elif tag == "SEX":
                record['sexe'] = 'M' if value == 'M' else 'F'
            elif tag == "BIRT":
                record['_parsing_birth'] = True
            elif tag == "DEAT":
                record['_parsing_death'] = True
            elif tag == "OCCU":
                record['profession'] = value
            elif tag == "NOTE":
                record['notes'] = value
            elif tag == "DATE":
                if record.get('_parsing_birth'):
                    record['date_naissance'] = self.parse_date(value)
                    record.pop('_parsing_birth', None)
                elif record.get('_parsing_death'):
                    record['date_deces'] = self.parse_date(value)
                    record.pop('_parsing_death', None)
            elif tag == "PLAC":
                if 'date_naissance' in record and record['date_naissance'] and not record['lieu_naissance']:
                    record['lieu_naissance'] = value
                elif 'date_deces' in record and record['date_deces'] and not record['lieu_deces']:
                    record['lieu_deces'] = value
                    
        elif record_type == "FAM":
            if tag == "HUSB" and value.startswith('@') and value.endswith('@'):
                record['epoux_id'] = value[1:-1]
            elif tag == "WIFE" and value.startswith('@') and value.endswith('@'):
                record['epouse_id'] = value[1:-1]
            elif tag == "CHIL" and value.startswith('@') and value.endswith('@'):
                record['enfants'].append(value[1:-1])
            elif tag == "MARR":
                record['_parsing_marriage'] = True
            elif tag == "DATE" and record.get('_parsing_marriage'):
                record['date_mariage'] = self.parse_date(value)
                record.pop('_parsing_marriage', None)
            elif tag == "PLAC" and record.get('date_mariage'):
                record['lieu_mariage'] = value
    
    def parse_name(self, record, name_value):
        """Parse le nom complet GEDCOM (format: Prénom /NOM/Suffixe)"""
        # Pattern pour extraire prénom et nom de famille
        match = re.match(r'([^/]*)/([^/]*)/?(.*)?', name_value)
        if match:
            prenom = match.group(1).strip()
            nom = match.group(2).strip()
            suffixe = match.group(3).strip() if match.group(3) else ""
            
            record['prenom'] = prenom
            record['nom'] = nom
            
            # Si c'est une femme et qu'il y a un suffixe, c'est peut-être le nom de jeune fille
            if record.get('sexe') == 'F' and suffixe:
                record['nom_jeune_fille'] = suffixe
        else:
            # Format simple sans /
            parts = name_value.split()
            if len(parts) >= 2:
                record['prenom'] = parts[0]
                record['nom'] = ' '.join(parts[1:])
            elif len(parts) == 1:
                record['nom'] = parts[0]
    
    def parse_date(self, date_str):
        """Parse une date GEDCOM et la convertit au format JJ/MM/AAAA"""
        if not date_str:
            return ""
            
        # Nettoyer la chaîne
        date_str = date_str.strip()
        
        # Gérer les préfixes comme "ABT", "EST", "BEF", "AFT"
        prefixes = ["ABT", "EST", "BEF", "AFT", "ABOUT", "BEFORE", "AFTER"]
        for prefix in prefixes:
            if date_str.startswith(prefix):
                date_str = date_str[len(prefix):].strip()
                break
        
        # Dictionnaire des mois en anglais/français
        months = {
            'JAN': '01', 'FEB': '02', 'MAR': '03', 'APR': '04', 'MAY': '05', 'JUN': '06',
            'JUL': '07', 'AUG': '08', 'SEP': '09', 'OCT': '10', 'NOV': '11', 'DEC': '12',
            'JANV': '01', 'FEVR': '02', 'MARS': '03', 'AVRL': '04', 'MAI': '05', 'JUIN': '06',
            'JUIL': '07', 'AOUT': '08', 'SEPT': '09', 'OCTO': '11', 'NOVE': '11', 'DECE': '12'
        }
        
        # Pattern pour format "DD MMM YYYY"
        parts = date_str.split()
        if len(parts) == 3:
            day, month_str, year = parts
            month_upper = month_str.upper()
            if month_upper in months and day.isdigit() and year.isdigit():
                return f"{day.zfill(2)}/{months[month_upper]}/{year}"
        
        # Pattern pour format "MMM YYYY"
        if len(parts) == 2:
            month_str, year = parts
            month_upper = month_str.upper()
            if month_upper in months and year.isdigit():
                return f"01/{months[month_upper]}/{year}"
        
        # Pattern pour année seule
        if len(parts) == 1 and parts[0].isdigit() and len(parts[0]) == 4:
            return f"01/01/{parts[0]}"
        
        # Si aucun pattern ne correspond, retourner la date originale
        return date_str
    
    def import_individuals(self):
        """Importe les individus dans la base de données"""
        count = 0
        for gedcom_id, person in self.individuals.items():
            try:
                self.cursor.execute('''
                    INSERT INTO personnes 
                    (nom, prenom, nom_jeune_fille, sexe, date_naissance, lieu_naissance,
                     date_deces, lieu_deces, profession, notes)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    person['nom'] or 'Inconnu',
                    person['prenom'] or 'Inconnu',
                    person['nom_jeune_fille'] or None,
                    person['sexe'] or None,
                    person['date_naissance'] or None,
                    person['lieu_naissance'] or None,
                    person['date_deces'] or None,
                    person['lieu_deces'] or None,
                    person['profession'] or None,
                    person['notes'] or None
                ))
                
                # Récupérer l'ID généré par SQLite
                db_id = self.cursor.lastrowid
                self.id_mapping[gedcom_id] = db_id
                count += 1
                
            except sqlite3.Error as e:
                print(f"Erreur lors de l'insertion de {gedcom_id}: {e}")
                
        return count
    
    def import_families(self):
        """Importe les familles (mariages) dans la base de données"""
        count = 0
        for family_id, family in self.families.items():
            try:
                epoux_db_id = self.id_mapping.get(family['epoux_id'])
                epouse_db_id = self.id_mapping.get(family['epouse_id'])
                
                if epoux_db_id and epouse_db_id:
                    self.cursor.execute('''
                        INSERT INTO mariages 
                        (epoux_id, epouse_id, date_mariage, lieu_mariage, notes)
                        VALUES (?, ?, ?, ?, ?)
                    ''', (
                        epoux_db_id,
                        epouse_db_id,
                        family['date_mariage'] or None,
                        family['lieu_mariage'] or None,
                        family['notes'] or None
                    ))
                    count += 1
                    
            except sqlite3.Error as e:
                print(f"Erreur lors de l'insertion de la famille {family_id}: {e}")
                
        return count
    
    def update_family_links(self):
        """Met à jour les liens parent-enfant"""
        for family_id, family in self.families.items():
            epoux_db_id = self.id_mapping.get(family['epoux_id'])
            epouse_db_id = self.id_mapping.get(family['epouse_id'])
            
            # Pour chaque enfant de cette famille
            for child_gedcom_id in family['enfants']:
                child_db_id = self.id_mapping.get(child_gedcom_id)
                
                if child_db_id:
                    try:
                        self.cursor.execute('''
                            UPDATE personnes 
                            SET pere_id = ?, mere_id = ?
                            WHERE id = ?
                        ''', (epoux_db_id, epouse_db_id, child_db_id))
                        
                    except sqlite3.Error as e:
                        print(f"Erreur lors de la mise à jour des liens familiaux: {e}")


if __name__ == "__main__":
    app = GenealogyApp()
    app.run()
