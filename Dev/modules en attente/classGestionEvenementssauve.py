import tkinter as tk
from tkinter import ttk, messagebox

class GestionEvenements:
    """Classe pour gérer les événements d'une personne"""
    
    def __init__(self, parent, db, person_id):
        self.db = db
        self.person_id = person_id
        self.parent = parent

        # Assurer que le parent utilise grid et peut s'étendre
        try:
            parent.grid_rowconfigure(0, weight=1)
            parent.grid_rowconfigure(15, weight=1)
            parent.grid_rowconfigure(20, weight=1)
            parent.grid_columnconfigure(0, weight=1)
        except Exception:
            pass
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(15, weight=1)
        self.grid_rowconfigure(20, weight=1)
        # Frame principal pour les événements (avec grid)
        events_frame = ttk.LabelFrame(parent, text="📅 Événements", padding=10)
        events_frame.grid(row=20, column=0, sticky='nsew', padx=10, pady=10)

        # Grille interne : colonne 0 = Treeview (extensible), colonne 1 = boutons (fixe)
        events_frame.grid_rowconfigure(0, weight=1)
        events_frame.grid_columnconfigure(0, weight=1)
        events_frame.grid_columnconfigure(1, weight=0)

        # Frame pour le Treeview et scrollbar
        tree_frame = ttk.Frame(events_frame)
        tree_frame.grid(row=0, column=0, sticky='nsew', padx=(0, 8))

        # Configuration du tree_frame
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)

        # Treeview
        self.tree = ttk.Treeview(tree_frame,
                                 columns=("Type", "Code", "Description", "Date"),
                                 show="headings",
                                 height=10)

        self.tree.heading("Type", text="Type")
        self.tree.heading("Code", text="Code")
        self.tree.heading("Description", text="Description")
        self.tree.heading("Date", text="Date")

        self.tree.column("Type", width=60, anchor='center')
        self.tree.column("Code", width=80)
        self.tree.column("Description", width=200)
        self.tree.column("Date", width=120)

        # Placer Treeview et scrollbar côte à côte dans tree_frame
        self.tree.grid(row=0, column=0, sticky='nsew')
        scrollbar = ttk.Scrollbar(tree_frame, orient='vertical', command=self.tree.yview)
        scrollbar.grid(row=0, column=1, sticky='ns')
        self.tree.configure(yscrollcommand=scrollbar.set)

        # Frame pour les boutons (colonne fixe à droite)
        buttons_frame = ttk.Frame(events_frame)
        buttons_frame.grid(row=0, column=1, sticky='ne')

        # Boutons d'action (organisés en grille verticale)
        btn_add = ttk.Button(buttons_frame, text="➕ Ajouter", command=self.ajouter_evenement, width=12)
        btn_add.grid(row=0, column=0, pady=5, padx=2)

        btn_edit = ttk.Button(buttons_frame, text="✏️ Modifier", command=self.modifier_evenement, width=12)
        btn_edit.grid(row=1, column=0, pady=5, padx=2)

        btn_delete = ttk.Button(buttons_frame, text="🗑️ Supprimer", command=self.supprimer_evenement, width=12)
        btn_delete.grid(row=2, column=0, pady=5, padx=2)

        ttk.Separator(buttons_frame, orient='horizontal').grid(row=3, column=0, sticky='ew', pady=10)

        btn_up = ttk.Button(buttons_frame, text="⬆️ Monter", command=self.monter_evenement, width=12)
        btn_up.grid(row=4, column=0, pady=5, padx=2)

        btn_down = ttk.Button(buttons_frame, text="⬇️ Descendre", command=self.descendre_evenement, width=12)
        btn_down.grid(row=5, column=0, pady=5, padx=2)

        # Légende en bas (sur toute la largeur)
        legend_frame = ttk.Frame(events_frame)
        legend_frame.grid(row=1, column=0, columnspan=2, sticky='ew', pady=(10, 0))
        legend_frame.grid_columnconfigure(0, weight=1)

        tk.Label(legend_frame, text="👤 = Individuel  |  👫 = Couple",
                 font=('Arial', 9), fg='gray').grid(row=0, column=0, sticky='w')

        # Charger les événements existants
        self.charger_evenements(self)
    
    def charger_evenements(self):
        """Charge les événements de la personne depuis la base de données"""
        self.tree.delete(*self.tree.get_children())
        event_base = self.db.get_events_for_person(self.person_id)
        print("on a passer le get-event")
        # Requête pour récupérer les événements de la personne
        query = """
            SELECT ie.id, ie.is_couple, ie.event_code, ie.description, 
                   ie.date, ie.event_order
            FROM events ie
            JOIN gedcom_events e ON ie.event_code = e.code
            WHERE ie.person_id = ?
            ORDER BY ie.event_order ASC
        """
        
        try:
            events = self.db.execute_query(query, (self.person_id,))
            
            for event in events:
                event_id, is_couple, code, description, date, order = event
                type_emoji = "👫" if is_couple else "👤"
                
                # Insérer dans le treeview avec l'ID en tant que tags pour le retrouver
                self.tree.insert("", "end", 
                               values=(type_emoji, code, description, date or ""),
                               tags=(event_id,))
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors du chargement des événements : {e}")
    
    def ajouter_evenement(self):
        """Ouvre une fenêtre pour ajouter un nouvel événement"""
        # Fenêtre de dialogue
        dialog = tk.Toplevel(self.parent)
        dialog.title("Ajouter un événement")
        dialog.geometry("500x350")
        dialog.transient(self.parent)
        dialog.grab_set()
        
        # Charger les événements disponibles depuis gedcom_events
        query = "SELECT code, description FROM gedcom_events ORDER BY code"
        available_events = self.db.execute_query_list(query)
        #  print(available_events)
        if not available_events:
            messagebox.showwarning("Attention", "Aucun événement disponible dans la base de données")
            dialog.destroy()
            return
        
        # Frame principal
        main_frame = tk.Frame(dialog, padx=20, pady=20)
        main_frame.pack(fill='both', expand=True)
        
        # Sélection de l'événement
        tk.Label(main_frame, text="Type d'événement :", font=('Arial', 10, 'bold')).pack(anchor='w')
        
        event_frame = tk.Frame(main_frame)
        event_frame.pack(fill='x', pady=(5, 15))
        
        event_var = tk.StringVar()
        event_combo = ttk.Combobox(event_frame, textvariable=event_var, 
                                   state='readonly', width=40)
        
        # Format : "CODE - Description"
        event_options = [f"{code} - {desc}" for code, desc in available_events]
        event_combo['values'] = event_options
        event_combo.pack(fill='x')
        
        if event_options:
            event_combo.current(0)
        
        # Type (individuel/couple)
        tk.Label(main_frame, text="Type :", font=('Arial', 10, 'bold')).pack(anchor='w', pady=(10, 5))
        
        type_var = tk.BooleanVar(value=False)  # False = individuel, True = couple
        
        type_frame = tk.Frame(main_frame)
        type_frame.pack(fill='x', pady=(0, 15))
        
        tk.Radiobutton(type_frame, text="👤 Événement individuel", 
                      variable=type_var, value=False, 
                      font=('Arial', 10)).pack(anchor='w')
        tk.Radiobutton(type_frame, text="👫 Événement de couple", 
                      variable=type_var, value=True, 
                      font=('Arial', 10)).pack(anchor='w')
        
        # Date (optionnel)
        tk.Label(main_frame, text="Date (optionnel) :", font=('Arial', 10, 'bold')).pack(anchor='w', pady=(10, 5))
        
        date_entry = tk.Entry(main_frame, font=('Arial', 10))
        date_entry.pack(fill='x', pady=(0, 15))
        
        tk.Label(main_frame, text="Format : JJ/MM/AAAA", 
                font=('Arial', 8), fg='gray').pack(anchor='w')
        
        # Boutons
        btn_frame = tk.Frame(main_frame)
        btn_frame.pack(fill='x', pady=(20, 0))
        
        def valider():
            selected = event_var.get()
            if not selected:
                messagebox.showwarning("Attention", "Veuillez sélectionner un événement")
                return
            
            # Extraire le code (avant le " - ")
            event_code = selected.split(" - ")[0]
            
            # Trouver la description complète
            event_desc = next((desc for code, desc in available_events if code == event_code), "")
            
            is_couple = type_var.get()
            event_date = date_entry.get().strip()
            
            # Déterminer l'ordre (dernier + 1)
            max_order = 0
            if self.tree.get_children():
                # Récupérer l'ordre max actuel
                query_max = """
                    SELECT COALESCE(MAX(event_order), 0) 
                    FROM events 
                    WHERE person_id = ?
                """
                result = self.db.execute_query_list(query_max, (self.person_id,))
                max_order = result[0][0] if result else 0
            
            new_order = max_order + 1
            
            # Insérer dans la base de données
            insert_query = """
                INSERT INTO events 
                (person_id, event_code, is_couple, date, event_order, type)
                VALUES (?, ?, ?, ?, ?,?)
            """
            
            try:
                self.db.execute_update(insert_query, 
                                      (self.person_id, event_code, is_couple, 
                                       event_date if event_date else None, new_order,"gedcom"))
                
                # Recharger le treeview
                GestionEvenements.charger_evenements()
                
                dialog.destroy()
                messagebox.showinfo("Succès", "Événement ajouté avec succès")
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur lors de l'ajout : {e}")
        
        ttk.Button(btn_frame, text="✅ Valider", command=valider).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="❌ Annuler", command=dialog.destroy).pack(side='left', padx=5)
    
    def modifier_evenement(self):
        """Modifie l'événement sélectionné"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Attention", "Veuillez sélectionner un événement à modifier")
            return
        
        # Récupérer l'ID de l'événement
        event_id = self.tree.item(selection[0])['tags'][0]
        
        # Récupérer les données actuelles
        query = """
            SELECT event_code, is_couple, event_date 
            FROM individual_events 
            WHERE id = ?
        """
        result = self.db.execute_query(query, (event_id,))
        
        if not result:
            messagebox.showerror("Erreur", "Événement introuvable")
            return
        
        current_code, current_is_couple, current_date = result[0]
        
        # Fenêtre de dialogue
        dialog = tk.Toplevel(self.parent)
        dialog.title("Modifier un événement")
        dialog.geometry("500x350")
        dialog.transient(self.parent)
        dialog.grab_set()
        
        # Charger les événements disponibles depuis gedcom_events
        query = "SELECT code, description FROM gedcom_events ORDER BY code"
        available_events = self.db.execute_query(query)
        
        # Frame principal
        main_frame = tk.Frame(dialog, padx=20, pady=20)
        main_frame.pack(fill='both', expand=True)
        
        # Sélection de l'événement
        tk.Label(main_frame, text="Type d'événement :", font=('Arial', 10, 'bold')).pack(anchor='w')
        
        event_frame = tk.Frame(main_frame)
        event_frame.pack(fill='x', pady=(5, 15))
        
        event_var = tk.StringVar()
        event_combo = ttk.Combobox(event_frame, textvariable=event_var, 
                                   state='readonly', width=40)
        
        # Format : "CODE - Description"
        event_options = [f"{code} - {desc}" for code, desc in available_events]
        event_combo['values'] = event_options
        event_combo.pack(fill='x')
        
        # Sélectionner l'événement actuel
        current_index = next((i for i, (code, desc) in enumerate(available_events) 
                             if code == current_code), 0)
        event_combo.current(current_index)
        
        # Type (individuel/couple)
        tk.Label(main_frame, text="Type :", font=('Arial', 10, 'bold')).pack(anchor='w', pady=(10, 5))
        
        type_var = tk.BooleanVar(value=current_is_couple)
        
        type_frame = tk.Frame(main_frame)
        type_frame.pack(fill='x', pady=(0, 15))
        
        tk.Radiobutton(type_frame, text="👤 Événement individuel", 
                      variable=type_var, value=False, 
                      font=('Arial', 10)).pack(anchor='w')
        tk.Radiobutton(type_frame, text="👫 Événement de couple", 
                      variable=type_var, value=True, 
                      font=('Arial', 10)).pack(anchor='w')
        
        # Date
        tk.Label(main_frame, text="Date (optionnel) :", font=('Arial', 10, 'bold')).pack(anchor='w', pady=(10, 5))
        
        date_entry = tk.Entry(main_frame, font=('Arial', 10))
        date_entry.pack(fill='x', pady=(0, 15))
        date_entry.insert(0, current_date or "")
        
        tk.Label(main_frame, text="Format : JJ/MM/AAAA", 
                font=('Arial', 8), fg='gray').pack(anchor='w')
        
        # Boutons
        btn_frame = tk.Frame(main_frame)
        btn_frame.pack(fill='x', pady=(20, 0))
        
        def valider():
            selected = event_var.get()
            if not selected:
                messagebox.showwarning("Attention", "Veuillez sélectionner un événement")
                return
            
            # Extraire le code
            event_code = selected.split(" - ")[0]
            is_couple = type_var.get()
            event_date = date_entry.get().strip()
            
            # Mettre à jour dans la base de données
            update_query = """
                UPDATE individual_events 
                SET event_code = ?, is_couple = ?, event_date = ?
                WHERE id = ?
            """
            
            try:
                self.db.execute_update(update_query, 
                                      (event_code, is_couple, 
                                       event_date if event_date else None, event_id))
                
                # Recharger le treeview
                self.charger_evenements()
                
                dialog.destroy()
                messagebox.showinfo("Succès", "Événement modifié avec succès")
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur lors de la modification : {e}")
        
        ttk.Button(btn_frame, text="✅ Valider", command=valider).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="❌ Annuler", command=dialog.destroy).pack(side='left', padx=5)
    
    def supprimer_evenement(self):
        """Supprime l'événement sélectionné"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Attention", "Veuillez sélectionner un événement à supprimer")
            return
        
        if not messagebox.askyesno("Confirmation", 
                                   "Êtes-vous sûr de vouloir supprimer cet événement ?"):
            return
        
        # Récupérer l'ID de l'événement
        event_id = self.tree.item(selection[0])['tags'][0]
        
        try:
            # Supprimer de la base de données
            delete_query = "DELETE FROM individual_events WHERE id = ?"
            self.db.execute_update(delete_query, (event_id,))
            
            # Réorganiser les ordres
            self.reorganiser_ordres()
            
            # Recharger
            self.charger_evenements()
            
            messagebox.showinfo("Succès", "Événement supprimé avec succès")
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de la suppression : {e}")
    
    def monter_evenement(self):
        """Monte l'événement sélectionné d'une position"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Attention", "Veuillez sélectionner un événement à monter")
            return
        
        item = selection[0]
        index = self.tree.index(item)
        
        # Ne peut pas monter le premier élément
        if index == 0:
            return
        
        # Échanger avec l'élément précédent
        self.tree.move(item, self.tree.parent(item), index - 1)
        
        # Sauvegarder le nouvel ordre
        self.sauvegarder_ordre()
    
    def descendre_evenement(self):
        """Descend l'événement sélectionné d'une position"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Attention", "Veuillez sélectionner un événement à descendre")
            return
        
        item = selection[0]
        index = self.tree.index(item)
        
        # Ne peut pas descendre le dernier élément
        if index >= len(self.tree.get_children()) - 1:
            return
        
        # Échanger avec l'élément suivant
        self.tree.move(item, self.tree.parent(item), index + 1)
        
        # Sauvegarder le nouvel ordre
        self.sauvegarder_ordre()
    
    def sauvegarder_ordre(self):
        """Sauvegarde l'ordre actuel des événements dans la base de données"""
        try:
            for order, item in enumerate(self.tree.get_children(), start=1):
                event_id = self.tree.item(item)['tags'][0]
                
                update_query = """
                    UPDATE individual_events 
                    SET event_order = ? 
                    WHERE id = ?
                """
                self.db.execute_update(update_query, (order, event_id))
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de la sauvegarde de l'ordre : {e}")
    
    def reorganiser_ordres(self):
        """Réorganise les ordres après une suppression pour éviter les trous"""
        query = """
            SELECT id FROM individual_events 
            WHERE person_id = ? 
            ORDER BY event_order ASC
        """
        
        try:
            events = self.db.execute_query(query, (self.person_id,))
            
            for order, (event_id,) in enumerate(events, start=1):
                update_query = """
                    UPDATE individual_events 
                    SET event_order = ? 
                    WHERE id = ?
                """
                self.db.execute_update(update_query, (order, event_id))
        except Exception as e:
            print(f"Erreur lors de la réorganisation : {e}")


# ===== EXEMPLE D'UTILISATION =====
if __name__ == "__main__":
    # Test avec une base de données factice
    
    class FakeDB:
        """Classe de base de données factice pour tester"""
        def execute_query(self, query, params=()):
            # Simuler des résultats
            if "gedcom_events" in query:
                return [
                    ("BIRT", "Naissance"),
                    ("DEAT", "Décès"),
                    ("MARR", "Mariage"),
                    ("DIV", "Divorce"),
                    ("GRAD", "Diplôme"),
                ]
            elif "SELECT ie.id" in query:
                # Événements existants
                return [
                    (1, False, "BIRT", "Naissance", "01/01/1980", 1),
                    (2, True, "MARR", "Mariage", "15/06/2005", 2),
                ]
            return []
        
        def execute_update(self, query, params=()):
            print(f"UPDATE: {query} avec {params}")
            return True
    
    root = tk.Tk()
    root.title("Test Gestion Événements")
    root.geometry("900x600")
    
    fake_db = FakeDB()
    
    gestion = GestionEvenements(root, fake_db, person_id=1)
    
    root.mainloop()
