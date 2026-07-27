import tkinter as tk
from tkinter import ttk
from Dev.locals.templates import load_templates, render_event
from Dev.locals.template1 import render_cft_chronicle
from Dev.modules.module2fctdate import get_weekday
from Dev.modules.ClassPerson  import * 
from Dev.modules.classFamily import *

class OngletChronique(ttk.Frame):
    def __init__(self, parent, db, person_id, lang="fr"):
        super().__init__(parent)
        self.db = db
        self.person_id = person_id
        self.lang = lang
        self.templates = load_templates(lang)

        self.text = tk.Text(self, wrap="word")
        self.text.pack(fill="both", expand=True)
        indiv = self.db.get_person(self.person_id)
        self.afficher_chronique(indiv)

    def afficher_chronique_old(self):
        # on efface ce qu'il y a déjà'
        self.text.delete("1.0", "end")
        # récupère la personne principale
        person = self.db.get_person(self.person_id)
        father_id = self.db.get_father(self.person_id)
        father = self.db.get_person(father_id)
        mother_id = self.db.get_mother(self.person_id)
        mother = self.db.get_person(mother_id)

        # 1 : naissance
        print(f"dans chronique on fait la chronique de {person.first_name}")
        # jour = weekday(person["birth_date"])
        data_birth = {
            "first_name": person.first_name,
            "last_name": person.last_name,
            "weekday": get_weekday(person.birth_date,"fr",False),
            "date": person.birth_date,
            "place": person.birth_place
        }
        
        phrase_birth = render_event(
            self.templates, "birth", data_birth, gender=person.gender)

       #  self.text.insert("end", phrase_birth + "\n\n")
        data_nais = {
            "%NP": person.first_name,
            "%NN": person.last_name,
            "%WD": get_weekday(person.birth_date,"fr",False),
            "%D": person.birth_date
            }
        phrase_nais = render_cft_chronicle(phrase_birth,data_nais)
        self.text.insert("end", phrase_nais + "\n")
        # 2 : intro parents
        intro = render_event(self.templates, "parents_intro",
                             {"%NP": person.first_name,
                              "NN": person.last_name})
        print(intro , type(intro))
        self.text.insert("end", str(intro) + "\n")
        intro1 = render_event(self.templates, "parents_intro1",
                             {"%NP": person.first_name,
                              "NN": person.last_name})
        print(intro1 , type(intro1))
        self.text.insert("end", str(intro1) + "\n")

        # 3 : père
        if father:
            data_father = {
                "first_name": father.first_name,
                "last_name": father.last_name,
                "date": father.birth_date,
                "place": father.birth_place
            }
            self.text.insert("end",
                             render_event(self.templates, "father", data_father) + "\n")

        # 4 : mère
        if mother:
            data_mother = {
                "first_name": mother.first_name,
                "last_name": mother.last_name,
                "date": mother.birth_date,
                "place": mother.birth_place
            }
            self.text.insert("end",render_event(self.templates, "mother", data_mother) + "\n")
    def afficher_chronique(self,Person):
        self.text.delete("1.0", "end")
    
        #conn = sqlite3.connect(self.db_path)
        #person = Person.from_db(conn, self.current_person_id)
    
        # === EN-TÊTE ===
        data_individu = Person.chronique_individu(self)
        self.afficher_entete(data_individu)
    
        # === PARENTS ===
        data_pere = Person.chronique_pere(self)
        data_mere = Person.chronique_mere(self)
        self.afficher_parents(data_pere, data_mere)
    
        # === ENFANTS ===
        data_enfants = Person.chronique_enfants(self)
        self.afficher_enfants(data_enfants)
    
        # === ÉVÉNEMENTS ===
        events = self.get_events_from_individu_window()  # À créer
        self.afficher_events(person, events)
    
        conn.close()

    def afficher_entete(self, data):
        """Affiche l'en-tête : NOM Prénom"""
        nom = f"{data['last_name'].upper()} {data['first_name']}"
        self.text.insert("end", f"\n{'='*50}\n")
        self.text.insert("end", f"{nom}\n")
        self.text.insert("end", f"{'='*50}\n")

    def afficher_parents(self, data_pere, data_mere):
        """Affiche père et mère"""
        if data_pere or data_mere:
            self.text.insert("end", "LES PARENTS SONT :\n")
        
            if data_pere:
                self.afficher_parent("Père", data_pere)
        
            if data_mere:
                self.afficher_parent("Mère", data_mere)
        
            self.text.insert("end", "\n")

    def afficher_parent(self, role, data):
        """Affiche un seul parent"""
        texte = f"{role} : {data['first_name']} {data['last_name']}\n"
    
        if data['birth_date'] or data['birth_place']:
            texte += f"       Né(e) le {data['birth_date']} à {data['birth_place']}\n"
    
        if data['death_date'] or data['death_place']:
            texte += f"       Décédé(e) le {data['death_date']} à {data['death_place']}\n"
    
        texte += "\n"
        self.text.insert("end", texte)

    def afficher_enfants(self, data_enfants):
        """Affiche tous les enfants"""
        if data_enfants:
            self.text.insert("end", f"A EU LES ENFANTS SUIVANTS :\n")
        
            for enfant_id, data in data_enfants.items():
                self.afficher_parent("• Enfant", data)

    def afficher_events(self, person, events):
        """Affiche les événements"""
        if events:
            self.text.insert("end", f"{'='*50}\n")
            self.text.insert("end", f"ÉVÉNEMENTS DE {person.last_name.upper()} {person.first_name}\n")
            self.text.insert("end", f"{'='*50}\n\n")
        
            for event in events:
                texte_event = self.render_event(event)
                self.text.insert("end", f"• {texte_event}\n")                        

