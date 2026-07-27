import tkinter as tk
from tkinter import ttk


class FenetreEditionIndividu(tk.Toplevel):                #tk.Toplevel
    def __init__(self, parent, db, person_id=None):
        """
        parent: fenêtre parent
        db: instance de la base de données
        person_id: si None = nouvelle personne, sinon édition
        """
        print("on entre dans edit individu sauve/individu")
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
        
        # Créer le notebook
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Créer les onglets
        self.onglet_general = self.creer_onglet_general()
        self.onglet_notes = self.creer_onglet_notes()
        self.onglet_sources = self.creer_onglet_sources()
        self.onglet_media = self.creer_onglet_media()
        
        self.notebook.add(self.onglet_general, text="Général")
        self.notebook.add(self.onglet_notes, text="Notes")
        self.notebook.add(self.onglet_sources, text="Sources")
        self.notebook.add(self.onglet_media, text="Médias")
        
        # Boutons de validation
        self.creer_boutons_action()
        
        # Charger les données si édition
        if self.person:
            self.charger_donnees()
    
    def creer_onglet_general(self):
        frame = ttk.Frame(self.notebook)
        
        # Section Identité
        # Section Dates importantes
        # Section Famille
        
        return frame
    
    def creer_onglet_notes(self):
        frame = ttk.Frame(self.notebook)
        
        # Zone de texte
        self.notes_text = tk.Text(frame, wrap='word', height=20)
        self.notes_text.pack(fill='both', expand=True, padx=10, pady=10)
        
        return frame
    
    def creer_onglet_sources(self):
        frame = ttk.Frame(self.notebook)
        
        # Liste des sources + boutons ajouter/modifier/supprimer
        
        return frame
    
    def creer_onglet_media(self):
        frame = ttk.Frame(self.notebook)
        
        # Galerie de miniatures
        
        return frame
    
    def creer_boutons_action(self):
        frame_btn = tk.Frame(self)
        frame_btn.pack(side='bottom', fill='x', pady=10)
        
        tk.Button(frame_btn, text="Enregistrer", command=self.enregistrer).pack(side='right', padx=5)
        tk.Button(frame_btn, text="Annuler", command=self.destroy).pack(side='right', padx=5)
    
    def charger_donnees(self):
        """Remplit les champs avec les données existantes"""
        pass
    
    def enregistrer(self):
        """Sauvegarde les modifications"""
        pass
