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
class TreeWindow:
    def __init__(self, parent, database_connection, person_id, tree_type):
        self.parent = parent
        self.conn = database_connection
        self.cursor = self.conn.cursor()
        self.person_id = person_id
        self.tree_type = tree_type
        
        # Variables pour le dessin
        self.box_width = 140
        self.box_height = 70
        self.h_spacing = 60
        self.v_spacing = 100
        self.couple_spacing = 20  # Espacement entre époux
        self.persons_data = {}
        self.person_positions = {}  # Stocker les positions de chaque personne
        self.marriages_data = {}   # Stocker les données de mariage
        
        # Créer la fenêtre
        self.window = tk.Toplevel(parent)
        self.window.title(f"Arbre Généalogique - {tree_type.capitalize()}")
        self.window.geometry("1400x900")
        
        # Frame principal avec scrollbars
        self.create_scrollable_canvas()
        
        # Charger les données et dessiner l'arbre
        self.load_person_data()
        self.load_marriages_data()
        
    def create_scrollable_canvas(self):
        """Crée un canvas avec barres de défilement"""
        # Frame principal
        main_frame = ttk.Frame(self.window)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Barre d'outils
        toolbar = ttk.Frame(main_frame)
        toolbar.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Button(toolbar, text="Centrer", command=self.center_view).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="Zoom +", command=self.zoom_in).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="Zoom -", command=self.zoom_out).pack(side=tk.LEFT, padx=5)
        
        # Canvas avec frame
        canvas_frame = ttk.Frame(main_frame)
        canvas_frame.pack(fill=tk.BOTH, expand=True)
        
        # Canvas
        self.canvas = tk.Canvas(canvas_frame, bg='white')
        
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(canvas_frame, orient=tk.VERTICAL, command=self.canvas.yview)
        h_scrollbar = ttk.Scrollbar(canvas_frame, orient=tk.HORIZONTAL, command=self.canvas.xview)
        
        self.canvas.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Placement
        self.canvas.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        v_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        h_scrollbar.grid(row=1, column=0, sticky=(tk.W, tk.E))
        
        canvas_frame.columnconfigure(0, weight=1)
        canvas_frame.rowconfigure(0, weight=1)
        
        # Binds pour interaction
        self.canvas.bind("<MouseWheel>", self._on_mousewheel)
        self.canvas.bind("<Button-4>", self._on_mousewheel)
        self.canvas.bind("<Button-5>", self._on_mousewheel)
        self.canvas.bind("<Button-1>", self._on_canvas_click)
        
        # Variables pour zoom
        self.zoom_level = 1.0
        
    def _on_mousewheel(self, event):
        """Gestion du scroll avec la molette"""
        if hasattr(event, 'delta'):
            self.canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        else:
            if event.num == 4:
                self.canvas.yview_scroll(-1, "units")
            elif event.num == 5:
                self.canvas.yview_scroll(1, "units")
    
    def _on_canvas_click(self, event):
        """Gestion des clics sur le canvas"""
        # Convertir les coordonnées du canvas
        canvas_x = self.canvas.canvasx(event.x)
        canvas_y = self.canvas.canvasy(event.y)
        
        # Trouver l'objet cliqué
        clicked_item = self.canvas.find_closest(canvas_x, canvas_y)[0]
        
        # Vérifier si c'est une boîte de personne
        tags = self.canvas.gettags(clicked_item)
        for tag in tags:
            if tag.startswith("person_"):
                person_id = int(tag.split("_")[1])
                if person_id in self.persons_data:
                    self.show_person_details(self.persons_data[person_id])
                break
    
    def zoom_in(self):
        """Zoom avant"""
        self.zoom_level *= 1.2
        self.redraw_tree()
    
    def zoom_out(self):
        """Zoom arrière"""
        self.zoom_level /= 1.2
        self.redraw_tree()
    
    def center_view(self):
        """Centre la vue sur la personne racine"""
        if self.person_id in self.person_positions:
            x, y = self.person_positions[self.person_id]
            # Calculer le centre du canvas
            canvas_width = self.canvas.winfo_width()
            canvas_height = self.canvas.winfo_height()
            
            # Déplacer la vue
            self.canvas.xview_moveto((x - canvas_width/2) / self.canvas.bbox("all")[2])
            self.canvas.yview_moveto((y - canvas_height/2) / self.canvas.bbox("all")[3])
    
    def load_marriages_data(self):
        """Charge les données de mariage"""
        self.cursor.execute('''
            SELECT epoux_id, epouse_id, date_mariage, lieu_mariage, notes
            FROM mariages
        ''')
        
        for row in self.cursor.fetchall():
            epoux_id, epouse_id = row[0], row[1]
            marriage_key = tuple(sorted([epoux_id, epouse_id]))
            
            self.marriages_data[marriage_key] = {
                'epoux_id': epoux_id,
                'epouse_id': epouse_id,
                'date_mariage': row[2],
                'lieu_mariage': row[3],
                'notes': row[4]
            }
    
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
        if generation > 5 or person_id in self.persons_data:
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
                'type': 'ancestor' if generation > 0 else 'root',
                'enfants': []
            }
            
            # Charger les parents récursivement
            if person_data[6]:  # Père
                self.load_ancestors(person_data[6], generation + 1)
            if person_data[7]:  # Mère
                self.load_ancestors(person_data[7], generation + 1)
    
    def load_descendants(self, person_id, generation=0):
        """Charge récursivement les descendants d'une personne"""
        if generation > 4:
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
                    'generation': -generation,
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
        """Dessine l'arbre des ancêtres avec connexions familiales"""
        if not self.persons_data:
            return
        
        self.canvas.delete("all")
        self.person_positions = {}
        
        # Organiser par générations
        generations = {}
        for person_id, data in self.persons_data.items():
            gen = data['generation']
            if gen not in generations:
                generations[gen] = []
            generations[gen].append((person_id, data))
        
        # Calculer les positions
        canvas_width = 1400
        start_y = 100
        
        for gen in sorted(generations.keys()):
            y = start_y + gen * (self.box_height + self.v_spacing)
            persons_in_gen = generations[gen]
            
            # Grouper les couples
            couples, singles = self.group_couples_in_generation(persons_in_gen)
            
            # Calculer l'espacement horizontal
            total_elements = len(couples) + len(singles)
            if total_elements > 0:
                element_width = (self.box_width * 2 + self.couple_spacing) if couples else self.box_width
                total_width = total_elements * (element_width + self.h_spacing) - self.h_spacing
                start_x = max(50, (canvas_width - total_width) // 2)
                
                current_x = start_x
                
                # Dessiner les couples
                for couple in couples:
                    if len(couple) == 2:
                        # Déterminer qui est l'homme et qui est la femme
                        person1_id, person1_data = couple[0]
                        person2_id, person2_data = couple[1]
                        
                        if person1_data['sexe'] == 'M':
                            homme_id, homme_data = person1_id, person1_data
                            femme_id, femme_data = person2_id, person2_data
                        else:
                            homme_id, homme_data = person2_id, person2_data
                            femme_id, femme_data = person1_id, person1_data
                        
                        # Dessiner l'homme à gauche, la femme à droite
                        homme_x = current_x
                        femme_x = current_x + self.box_width + self.couple_spacing
                        
                        self.draw_person_box(homme_x, y, homme_data)
                        self.draw_person_box(femme_x, y, femme_data)
                        
                        self.person_positions[homme_id] = (homme_x, y)
                        self.person_positions[femme_id] = (femme_x, y)
                        
                        # Ligne de mariage
                        self.draw_marriage_line(homme_x, femme_x, y, homme_id, femme_id)
                        
                        current_x += self.box_width * 2 + self.couple_spacing + self.h_spacing
                
                # Dessiner les personnes seules
                for person_id, person_data in singles:
                    self.draw_person_box(current_x, y, person_data)
                    self.person_positions[person_id] = (current_x, y)
                    current_x += self.box_width + self.h_spacing
        
        # Dessiner les lignes parent-enfant après avoir positionné tout le monde
        self.draw_parent_child_lines()
        
        # Mettre à jour la région de scroll
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
    
    def group_couples_in_generation(self, persons_in_gen):
        """Groupe les couples dans une génération"""
        couples = []
        singles = []
        processed = set()
        
        for person_id, person_data in persons_in_gen:
            if person_id in processed:
                continue
                
            # Chercher le conjoint dans la même génération
            conjoint_id = self.find_spouse_in_generation(person_id, persons_in_gen)
            
            if conjoint_id and conjoint_id not in processed:
                # Trouver les données du conjoint
                conjoint_data = None
                for pid, pdata in persons_in_gen:
                    if pid == conjoint_id:
                        conjoint_data = pdata
                        break
                
                if conjoint_data:
                    couples.append([(person_id, person_data), (conjoint_id, conjoint_data)])
                    processed.add(person_id)
                    processed.add(conjoint_id)
                else:
                    singles.append((person_id, person_data))
                    processed.add(person_id)
            else:
                singles.append((person_id, person_data))
                processed.add(person_id)
        
        return couples, singles
    
    def find_spouse_in_generation(self, person_id, persons_in_gen):
        """Trouve le conjoint d'une personne dans la même génération"""
        person_ids_in_gen = [pid for pid, _ in persons_in_gen]
        
        for marriage_key, marriage_data in self.marriages_data.items():
            if person_id in marriage_key:
                spouse_id = marriage_key[0] if marriage_key[1] == person_id else marriage_key[1]
                if spouse_id in person_ids_in_gen:
                    return spouse_id
        return None
    
    def draw_marriage_line(self, x1, x2, y, person1_id, person2_id):
        """Dessine une ligne de mariage entre deux époux"""
        # Ligne horizontale entre les deux boîtes
        line_y = y + self.box_height // 2
        marriage_x = x1 + self.box_width
        marriage_x2 = x2
        
        # Ligne de mariage
        self.canvas.create_line(
            marriage_x, line_y, marriage_x2, line_y,
            fill='red', width=3, tags="marriage_line"
        )
        
        # Point central pour les enfants (si nécessaire)
        center_x = (marriage_x + marriage_x2) // 2
        
        # Petit symbole de mariage (cœur ou anneau)
        self.canvas.create_oval(
            center_x - 3, line_y - 3, center_x + 3, line_y + 3,
            fill='red', outline='darkred', tags="marriage_symbol"
        )
        
        # Info-bulle avec date de mariage
        marriage_key = tuple(sorted([person1_id, person2_id]))
        if marriage_key in self.marriages_data:
            marriage_info = self.marriages_data[marriage_key]
            if marriage_info['date_mariage']:
                # Texte de la date de mariage
                self.canvas.create_text(
                    center_x, line_y - 15,
                    text=marriage_info['date_mariage'][:4] if len(marriage_info['date_mariage']) >= 4 else marriage_info['date_mariage'],
                    font=('Arial', 7), fill='red',
                    tags="marriage_date"
                )
    
    def draw_parent_child_lines(self):
        """Dessine les lignes entre parents et enfants"""
        for person_id, person_data in self.persons_data.items():
            pere_id = person_data.get('pere_id')
            mere_id = person_data.get('mere_id')
            
            if (pere_id and pere_id in self.person_positions and 
                mere_id and mere_id in self.person_positions):
                
                # Position de l'enfant
                if person_id in self.person_positions:
                    child_x, child_y = self.person_positions[person_id]
                    child_center_x = child_x + self.box_width // 2
                    
                    # Position des parents
                    pere_x, pere_y = self.person_positions[pere_id]
                    mere_x, mere_y = self.person_positions[mere_id]
                    
                    # Point milieu entre les parents (ligne de mariage)
                    parent_center_x = (pere_x + self.box_width + mere_x) // 2
                    parent_bottom_y = pere_y + self.box_height
                    
                    # Ligne verticale des parents vers l'enfant
                    mid_y = parent_bottom_y + (child_y - parent_bottom_y) // 2
                    
                    # Ligne verticale depuis la ligne de mariage
                    self.canvas.create_line(
                        parent_center_x, parent_bottom_y,
                        parent_center_x, mid_y,
                        fill='blue', width=2, tags="family_line"
                    )
                    
                    # Ligne horizontale vers l'enfant
                    self.canvas.create_line(
                        parent_center_x, mid_y,
                        child_center_x, mid_y,
                        fill='blue', width=2, tags="family_line"
                    )
                    
                    # Ligne verticale vers l'enfant
                    self.canvas.create_line(
                        child_center_x, mid_y,
                        child_center_x, child_y,
                        fill='blue', width=2, tags="family_line"
                    )
    
    def draw_descendant_tree(self):
        """Dessine l'arbre des descendants"""
        if not self.persons_data:
            return
            
        self.canvas.delete("all")
        self.person_positions = {}
        
        # Trouver la personne racine
        root_person = None
        for person_id, data in self.persons_data.items():
            if data['generation'] == 0:
                root_person = (person_id, data)
                break
                
        if not root_person:
            return
            
        # Dessiner l'arbre récursivement
        start_x = 700
        start_y = 50
        self.draw_descendant_recursive(root_person[0], root_person[1], start_x, start_y, 0)
        
        # Dessiner les lignes familiales
        self.draw_descendant_family_lines()
        
        # Mettre à jour la région de scroll
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
    
    def draw_descendant_recursive(self, person_id, data, x, y, level):
        """Dessine récursivement les descendants avec leur conjoint"""
        # Vérifier s'il y a un conjoint
        spouse_id = None
        spouse_data = None
        
        for marriage_key, marriage_info in self.marriages_data.items():
            if person_id in marriage_key:
                spouse_id = marriage_key[0] if marriage_key[1] == person_id else marriage_key[1]
                if spouse_id in self.persons_data:
                    spouse_data = self.persons_data[spouse_id]
                    break
        
        if spouse_data:
            # Dessiner le couple
            if data['sexe'] == 'M':
                homme_x, femme_x = x, x + self.box_width + self.couple_spacing
                self.draw_person_box(homme_x, y, data)
                self.draw_person_box(femme_x, y, spouse_data)
                self.person_positions[person_id] = (homme_x, y)
                self.person_positions[spouse_id] = (femme_x, y)
                center_x = homme_x + self.box_width + self.couple_spacing // 2
            else:
                femme_x, homme_x = x, x + self.box_width + self.couple_spacing
                self.draw_person_box(femme_x, y, data)
                self.draw_person_box(homme_x, y, spouse_data)
                self.person_positions[person_id] = (femme_x, y)
                self.person_positions[spouse_id] = (homme_x, y)
                center_x = femme_x + self.box_width + self.couple_spacing // 2
            
            # Ligne de mariage
            self.draw_marriage_line(min(homme_x if data['sexe'] == 'M' else femme_x, 
                                      femme_x if data['sexe'] == 'M' else homme_x), 
                                  max(homme_x if data['sexe'] == 'M' else femme_x, 
                                      femme_x if data['sexe'] == 'M' else homme_x), 
                                  y, person_id, spouse_id)
        else:
            # Dessiner la personne seule
            self.draw_person_box(x, y, data)
            self.person_positions[person_id] = (x, y)
            center_x = x + self.box_width // 2
        
        # Dessiner les enfants
        enfants = data.get('enfants', [])
        if enfants:
            child_y = y + self.box_height + self.v_spacing
            
            # Calculer l'espacement des enfants
            total_children_width = len(enfants) * self.box_width + (len(enfants) - 1) * self.h_spacing
            start_child_x = center_x - total_children_width // 2
            
            for i, enfant_id in enumerate(enfants):
                if enfant_id in self.persons_data:
                    child_x = start_child_x + i * (self.box_width + self.h_spacing)
                    enfant_data = self.persons_data[enfant_id]
                    
                    # Dessiner l'enfant récursivement
                    self.draw_descendant_recursive(enfant_id, enfant_data, child_x, child_y, level + 1)
    
    def draw_descendant_family_lines(self):
        """Dessine les lignes familiales pour l'arbre des descendants"""
        # Cette méthode sera similaire à draw_parent_child_lines mais adaptée pour les descendants
        pass
    
    def draw_complete_tree(self):
        """Dessine l'arbre complet (ancêtres + descendants)"""
        # Pour cette version, on affiche l'arbre des ancêtres
        self.draw_ancestor_tree()
    
    def redraw_tree(self):
        """Redessine l'arbre avec le niveau de zoom actuel"""
        # Sauvegarder les positions relatives
        old_positions = self.person_positions.copy()
        
        # Redessiner selon le type d'arbre
        if self.tree_type == "ascendant":
            self.draw_ancestor_tree()
        elif self.tree_type == "descendant":
            self.draw_descendant_tree()
        else:
            self.draw_complete_tree()
    
    def draw_person_box(self, x, y, person_data):
        """Dessine une boîte pour une personne"""
        # Appliquer le zoom
        x *= self.zoom_level
        y *= self.zoom_level
        box_width = self.box_width * self.zoom_level
        box_height = self.box_height * self.zoom_level
        
        # Couleur selon le sexe
        if person_data['sexe'] == 'M':
            fill_color = '#E6F3FF'  # Bleu clair
            border_color = '#4A90E2'
        elif person_data['sexe'] == 'F':
            fill_color = '#FFE6F0'  # Rose clair
            border_color = '#E24A90'
        else:
            fill_color = '#F0F0F0'  # Gris
            border_color = '#808080'
        
        # Dessiner le rectangle
        rect = self.canvas.create_rectangle(
            x, y, x + box_width, y + box_height,
            fill=fill_color, outline=border_color, width=2,
            tags=f"person_{person_data['id']}"
        )
        
        # Nom et prénom
        nom_complet = f"{person_data['prenom']} {person_data['nom']}"
        if len(nom_complet) > 18:
            nom_complet = nom_complet[:18] + "..."
            
        self.canvas.create_text(
            x + box_width // 2, y + 15 * self.zoom_level,
            text=nom_complet, font=('Arial', max(8, int(9 * self.zoom_level)), 'bold'),
            anchor='center', tags=f"person_{person_data['id']}"
        )
        
        # Dates
        date_text = ""
        if person_data['date_naissance']:
            date_text = f"°{person_data['date_naissance'][:4]}" if len(person_data['date_naissance']) >= 4 else f"°{person_data['date_naissance']}"
        if person_data['date_deces']:
            date_deces = f"† {person_data['date_deces'][:4]}" if len(person_data['date_deces']) >= 4 else f"† {person_data['date_deces']}"
            date_text += f" {date_deces}" if date_text else date_deces
            
        if date_text:
            self.canvas.create_text(
                x + box_width // 2, y + 35 * self.zoom_level,
                text=date_text, font=('Arial', max(6, int(8 * self.zoom_level))),
                anchor='center', tags=f"person_{person_data['id']}"
            )
        
        # ID (pour debug, plus petit)
        self.canvas.create_text(
            x + box_width // 2, y + 55 * self.zoom_level,
            text=f"ID:{person_data['id']}", font=('Arial', max(5, int(7 * self.zoom_level))),
            anchor='center', fill='gray', tags=f"person_{person_data['id']}"
        )
    
    def show_person_details(self, person_data):
        """Affiche les détails d'une personne dans une popup"""
        details = f"""Détails de {person_data['prenom']} {person_data['nom']}

ID: {person_data['id']}
Sexe: {'Masculin' if person_data['sexe'] == 'M' else 'Féminin' if person_data['sexe'] == 'F' else 'Non spécifié'}
Date de naissance: {person_data['date_naissance'] or 'Non renseignée'}
Date de décès: {person_data['date_deces'] or 'Non renseignée'}
Génération: {person_data['generation']}"""
        
        # Ajouter les informations de mariage
        for marriage_key, marriage_info in self.marriages_data.items():
            if person_data['id'] in marriage_key:
                spouse_id = marriage_key[0] if marriage_key[1] == person_data['id'] else marriage_key[1]
                if spouse_id in self.persons_data:
                    spouse = self.persons_data[spouse_id]
                    details += f"\n\nMarié(e) avec: {spouse['prenom']} {spouse['nom']}"
                    if marriage_info['date_mariage']:
                        details += f"\nDate de mariage: {marriage_info['date_mariage']}"
                    if marriage_info['lieu_mariage']:
                        details += f"\nLieu de mariage: {marriage_info['lieu_mariage']}"
        
        messagebox.showinfo("Détails", details)
    
    def show(self):
        """Affiche la fenêtre"""
        self.window.transient(self.parent)
        self.window.grab_set()