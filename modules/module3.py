import tkinter as tk
from tkinter import ttk
import sqlite3

DB_NAME = "genealogie.db"

class GroupeFamilial(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.current_person_id = 1  # au départ
        self.labels = {}
        self.afficher_famille(self.current_person_id)

    def afficher_famille(self, person_id):
        # nettoyer l'ancien affichage
        for widget in self.winfo_children():
            widget.destroy()

        self.current_person_id = person_id

        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()

        # Personne principale
        c.execute("SELECT id, last_name, first_name FROM Person WHERE id=?", (person_id,))
        person = c.fetchone()
        if not person:
            tk.Label(self, text="Personne introuvable").pack()
            return

        tk.Label(self, text=f"Personne : {person[0]} - {person[1]} {person[2]}").pack()
        
        # Bouton "centrer sur cette personne"
        tk.Button(self, text="Recharger", command=lambda pid=person[0]: self.afficher_famille(pid)).pack()

        # Famille (époux/épouse + enfants)
        c.execute("SELECT id, father_id, mother_id, children FROM families WHERE father_id=? OR mother_id=?", (person_id, person_id))
        famille = c.fetchone()
        if famille:
            # Époux/épouse
            if famille[1] == person_id:  # c'est le père
                c.execute("SELECT id, last_name, first_name FROM Person WHERE id=?", (famille[2],))
                spouse = c.fetchone()
                role = "Épouse"
            else:
                c.execute("SELECT id, last_name, first_name FROM Person WHERE id=?", (famille[1],))
                spouse = c.fetchone()
                role = "Époux"

            if spouse:
                tk.Label(self, text=f"{role} : {spouse[0]} - {spouse[1]} {spouse[2]}").pack()
                tk.Button(self, text=f"Voir {role}", command=lambda pid=spouse[0]: self.afficher_famille(pid)).pack()

            # Enfants
            enfants_ids = famille[3].split(",") if famille[3] else []
            tk.Label(self, text="Enfants :").pack()
            for eid in enfants_ids:
                eid = eid.strip()
                if eid:
                    c.execute("SELECT id, last_name, first_name FROM Person WHERE id=?", (eid,))
                    enfant = c.fetchone()
                    if enfant:
                        tk.Label(self, text=f"{enfant[0]} - {enfant[1]} {enfant[2]}").pack()
                        tk.Button(self, text="Voir cet enfant", command=lambda pid=enfant[0]: self.afficher_famille(pid)).pack()

        # Parents
        c.execute("SELECT id, father_id, mother_id FROM families WHERE children LIKE ?", (f"%{person_id}%",))
        famille_parents = c.fetchone()
        if famille_parents:
            if famille_parents[1]:
                c.execute("SELECT id, last_name, first_name FROM Person WHERE id=?", (famille_parents[1],))
                pere = c.fetchone()
                if pere:
                    tk.Label(self, text=f"Père : {pere[0]} - {pere[1]} {pere[2]}").pack()
                    tk.Button(self, text="Voir le père", command=lambda pid=pere[0]: self.afficher_famille(pid)).pack()

            if famille_parents[2]:
                c.execute("SELECT id, last_name, first_name FROM Person WHERE id=?", (famille_parents[2],))
                mere = c.fetchone()
                if mere:
                    tk.Label(self, text=f"Mère : {mere[0]} - {mere[1]} {mere[2]}").pack()
                    tk.Button(self, text="Voir la mère", command=lambda pid=mere[0]: self.afficher_famille(pid)).pack()

        conn.close()
if __name__ == "__main__":
    afficher_famille(self, 1)
