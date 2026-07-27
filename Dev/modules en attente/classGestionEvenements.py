import tkinter as tk
from tkinter import ttk, messagebox
# (exécuter dans l'environnement où vos modules sont importables)
import inspect
from .classFenetreEditionEvenement import FenetreEditionEvenement

class GestionEvenements(ttk.Frame):
    """Widget Frame pour gérer les événements d'une personne"""

    def __init__(self, parent, db, person_id):
        """
        parent: conteneur (ex: Notebook ou Frame)
        db: instance de la base de données
        person_id: id de la personne dont on gère les événements
        """
        # initialiser la Frame parent
        super().__init__(parent)
        self.db = db
        self.person_id = person_id
        self.parent = parent  # conteneur passé par l'appelant

        # Permettre à l'appelant de placer la frame ; par défaut on ne la positionne pas ici.
        # L'appelant doit faire parent.add(widget, text=...) ou widget.grid()/pack() selon le layout.

        # Configurer le conteneur parent pour qu'il accepte l'extension (tentative sûre)
        try:
            parent.grid_rowconfigure(0, weight=1)
            parent.grid_rowconfigure(15, weight=1)
            parent.grid_rowconfigure(20, weight=1)
            parent.grid_columnconfigure(0, weight=1)
        except Exception:
            pass

        # Configurer la grid de cette frame
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(15, weight=1)
        self.grid_rowconfigure(20, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # Petite aide visuelle
        tk.Label(parent, text="👤 = Individuel  |  👫 = Couple",
                 font=('Arial', 9), fg='gray').grid(row=15, column=0, sticky='w')

        # --- Création du treeview (dans cette frame) ---
        tree_frame = ttk.Frame(parent)
        tree_frame.grid(row=2, column=0, sticky='nsew', padx=5, pady=5)

        # Configuration du tree_frame
        tree_frame.grid_rowconfigure(0, weight=1)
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

        # Charger les événements existants
        self.charger_evenements()

    def charger_evenements(self):
        """Charge les événements de la personne depuis la base de données"""
        # Effacer ancien contenu
        try:
            self.tree.delete(*self.tree.get_children())
        except Exception:
            print("Aucun événement à supprimer ou erreur lors de la suppression des événements existants.")
            pass

        query = """
            SELECT ie.id, ie.is_couple, ie.event_code, e.description, 
                   ie.date, ie.event_order
            FROM events ie
            JOIN gedcom_events e ON ie.event_code = e.code
            WHERE ie.person_id = ?
            ORDER BY ie.event_order ASC
        """

        try:
            # Suppose DB expose execute_query_list(query, params)
            events = self.db.execute_query_list(query, (self.person_id,))
            for event in events:
                event_id, is_couple, code, description, date, order = event
                type_emoji = "👫" if is_couple else "👤"
                # Insérer dans le treeview avec l'ID en tant que tag
                self.tree.insert("", "end",
                                 values=(code, type_emoji, " ", " ", " ", " ", date, description or ""),
                                 tags=(str(event_id),))
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors du chargement des événements : {e}", parent=self)

    def ajouter_evenement_old(self):
        """Ouvre une fenêtre pour ajouter un nouvel événement"""
        dialog = tk.Toplevel(self)
        dialog.title("Ajouter un événement")
        dialog.geometry("500x350")
        dialog.transient(self)
        dialog.grab_set()

        query = "SELECT code, description FROM gedcom_events ORDER BY code"
        available_events = self.db.execute_query_list(query)
        if not available_events:
            messagebox.showwarning("Attention", "Aucun événement disponible dans la base de données", parent=dialog)
            dialog.destroy()
            return

        main_frame = tk.Frame(dialog, padx=20, pady=20)
        main_frame.pack(fill='both', expand=True)

        tk.Label(main_frame, text="Type d'événement :", font=('Arial', 10, 'bold')).pack(anchor='w')

        event_frame = tk.Frame(main_frame)
        event_frame.pack(fill='x', pady=(5, 15))

        event_var = tk.StringVar()
        event_combo = ttk.Combobox(event_frame, textvariable=event_var, state='readonly', width=40)
        event_options = [f"{code} - {desc}" for code, desc in available_events]
        event_combo['values'] = event_options
        event_combo.pack(fill='x')
        if event_options:
            event_combo.current(0)

        tk.Label(main_frame, text="Type :", font=('Arial', 10, 'bold')).pack(anchor='w', pady=(10, 5))
        type_var = tk.BooleanVar(value=False)
        type_frame = tk.Frame(main_frame)
        type_frame.pack(fill='x', pady=(0, 15))
        tk.Radiobutton(type_frame, text="👤 Événement individuel", variable=type_var, value=False, font=('Arial', 10)).pack(anchor='w')
        tk.Radiobutton(type_frame, text="👫 Événement de couple", variable=type_var, value=True, font=('Arial', 10)).pack(anchor='w')

        tk.Label(main_frame, text="Date (optionnel) :", font=('Arial', 10, 'bold')).pack(anchor='w', pady=(10, 5))
        date_entry = tk.Entry(main_frame, font=('Arial', 10))
        date_entry.pack(fill='x', pady=(0, 15))
        tk.Label(main_frame, text="Format : JJ/MM/AAAA", font=('Arial', 8), fg='gray').pack(anchor='w')

        btn_frame = tk.Frame(main_frame)
        btn_frame.pack(fill='x', pady=(20, 0))

        def valider():
            selected = event_var.get()
            if not selected:
                messagebox.showwarning("Attention", "Veuillez sélectionner un événement", parent=dialog)
                return
            event_code = selected.split(" - ")[0]
            event_desc = next((desc for code, desc in available_events if code == event_code), "")
            is_couple = type_var.get()
            date = date_entry.get().strip()

            max_order = 0
            try:
                if self.tree.get_children():
                    query_max = """
                        SELECT COALESCE(MAX(event_order), 0) 
                        FROM events 
                        WHERE person_id = ?
                    """
                    result = self.db.execute_query_list(query_max, (self.person_id,))
                    max_order = result[0][0] if result else 0
            except Exception:
                max_order = 0

            new_order = max_order + 1

            insert_query = """
                INSERT INTO events 
                (person_id, event_code, is_couple, date, event_order, type)
                VALUES (?, ?, ?, ?, ?, ?)
            """

            try:
                self.db.execute_update(insert_query,
                                      (self.person_id, event_code, is_couple,
                                       date if date else None, new_order, "gedcom"))
                # Recharger le treeview
                GestionEvenements.charger_evenements(self)
                dialog.destroy()
                messagebox.showinfo("Succès", "Événement ajouté avec succès", parent=self)
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur lors de l'ajout : {e}", parent=dialog)

        ttk.Button(btn_frame, text="✅ Valider", command=valider).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="❌ Annuler", command=dialog.destroy).pack(side='left', padx=5)

    def ajouter_evenement(self):
        # 1. Choisir le code GEDCOM (dialog simplifié ou combo)
        query = "SELECT code, description FROM gedcom_events ORDER BY code"
        available_events = self.db.execute_query_list(query)
        if not available_events:
            messagebox.showwarning("Attention", "Aucun événement disponible.", parent=self)
            return
 
        # Mini-dialog de sélection du code
        code = self._choisir_code_event(available_events)
        if not code:
            return
 
        # 2. Calculer le prochain ordre
        res = self.db.execute_query_list(
            "SELECT COALESCE(MAX(event_order),0) FROM events WHERE person_id=?",
            (self.person_id,))
        new_order = (res[0][0] if res else 0) + 1
 
        # 3. Insérer la ligne de base
        insert_q = """
            INSERT INTO events (person_id, event_code, is_couple, event_order, type)
            VALUES (?, ?, 0, ?, 'gedcom')
        """
        new_event_id = self.db.execute_update(insert_q, (self.person_id, code, new_order))
        if not new_event_id:
            messagebox.showerror("Erreur", "Impossible de créer l'événement.", parent=self)
            return
 
        # 4. Ouvrir la fenêtre d'édition complète
        person_name = self._get_person_name()
        dlg = FenetreEditionEvenement(
            self, self.db, self.person_id,
            person_name=person_name,
            event_id=new_event_id,
            event_code=code
        )
        self.wait_window(dlg)
        self.charger_evenements()

    def modifier_evenement_old(self):
        """Modifie l'événement sélectionné"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Attention", "Veuillez sélectionner un événement à modifier")
            return

        # Récupérer l'ID de l'événement
        event_id = self.tree.item(selection[0])['tags'][0]

        # Récupérer les données actuelles
        query = """
            SELECT event_code, is_couple, date 
            FROM events 
            WHERE id = ?
        """
        result = self.db.execute_query_list(query, (event_id,))

        if not result:
            messagebox.showerror("Erreur", "Événement introuvable")
            return

        current_code, current_is_couple, current_date = result[0]

        # Fenêtre de dialogue
        dialog = tk.Toplevel(self)
        dialog.title("Modifier un événement")
        dialog.geometry("500x350")
        dialog.transient(self)
        dialog.grab_set()

        # Charger les événements disponibles depuis gedcom_events
        query = "SELECT code, description FROM gedcom_events ORDER BY code"
        available_events = self.db.execute_query_list(query)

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
            date = date_entry.get().strip()
            
            # Mettre à jour dans la base de données
            update_query = """
                UPDATE events 
                SET event_code = ?, is_couple = ?, date = ?
                WHERE id = ?
            """
            
            try:
                self.db.execute_update(update_query, 
                                      (event_code, is_couple, 
                                       date if date else None, event_id))
                
                # Recharger le treeview
                self.charger_evenements()
                
                dialog.destroy()
                messagebox.showinfo("Succès", "Événement modifié avec succès")
            except Exception as e:
                messagebox.showerror("Erreur", f"Erreur lors de la modification : {e}")
        
        ttk.Button(btn_frame, text="✅ Valider", command=valider).pack(side='left', padx=5)
        ttk.Button(btn_frame, text="❌ Annuler", command=dialog.destroy).pack(side='left', padx=5)

    def modifier_evenement(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Attention", "Sélectionnez un événement.", parent=self)
            return
        event_id = self.tree.item(selection[0])['tags'][0]
        person_name = self._get_person_name()
        dlg = FenetreEditionEvenement(
            self, self.db, self.person_id,
            person_name=person_name,
            event_id=int(event_id)
        )
        self.wait_window(dlg)
        self.charger_evenements()
 
    def _get_person_name(self) -> str:
        try:
            rows = self.db.execute_query_list(
                "SELECT first_name, last_name FROM persons WHERE id=?", (self.person_id,))
            if rows:
                return f"{rows[0][0]} {rows[0][1]}"
        except Exception:
            pass
        return ""
 
    def _choisir_code_event(self, available_events) -> str | None:
        # Mini-dialog modal pour choisir le code GEDCOM
        dlg = tk.Toplevel(self)
        dlg.title("Choisir un événement")
        dlg.geometry("400x150")
        dlg.transient(self)
        dlg.grab_set()
        result = [None]
 
        ttk.Label(dlg, text="Type d'événement :").pack(pady=(20, 5))
        opts = [f"{code} - {desc}" for code, desc in available_events]
        var = tk.StringVar()
        combo = ttk.Combobox(dlg, textvariable=var, values=opts, state='readonly', width=40)
        combo.pack(padx=20)
        if opts:
            combo.current(0)
 
        def ok():
            sel = var.get()
            if sel:
                result[0] = sel.split(" - ")[0]
            dlg.destroy()
 
        ttk.Button(dlg, text="OK", command=ok).pack(pady=10)
        dlg.wait_window()
        return result[0]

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
            delete_query = "DELETE FROM events WHERE id = ?"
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
                    UPDATE events 
                    SET event_order = ? 
                    WHERE id = ?
                """
                self.db.execute_update(update_query, (order, event_id))
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de la sauvegarde de l'ordre : {e}")

    def reorganiser_ordres(self):
        """Réorganise les ordres après une suppression pour éviter les trous"""
        query = """
            SELECT id FROM events 
            WHERE person_id = ? 
            ORDER BY event_order ASC
        """
        
        try:
            events = self.db.execute_query_list(query, (self.person_id,))
            
            for order, (event_id,) in enumerate(events, start=1):
                update_query = """
                    UPDATE events 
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
        def execute_query_list(self, query, params=()):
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
