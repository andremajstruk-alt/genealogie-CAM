import tkinter as tk
from tkinter import ttk

# -------------------------
# Onglet Groupe Familial
# -------------------------
class GroupeFamilial(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.current_person_id = None
        ttk.Label(self, text="Onglet Groupe Familial").pack()

    def afficher_famille(self, person_id):
        self.current_person_id = person_id
        print(f"[GroupeFamilial] Affichage famille pour {person_id}")

    @property
    def person_id(self):
        return self.current_person_id


# -------------------------
# Onglet Descendants
# -------------------------
class OngletDescendants(ttk.Frame):
    def __init__(self, parent, frame_fam: GroupeFamilial):
        super().__init__(parent)
        self.frame_fam = frame_fam
        self.label = ttk.Label(self, text="Arbre des descendants ici")
        self.label.pack()

    def afficher_arbre(self):
        pid = self.frame_fam.person_id
        if pid:
            self.label.config(text=f"Arbre des descendants pour {pid}")
            print(f"[Descendants] Affichage arbre descendants pour {pid}")
        else:
            self.label.config(text="Aucun individu sélectionné")


# -------------------------
# Onglet Ascendants
# -------------------------
class OngletAscendants(ttk.Frame):
    def __init__(self, parent, frame_fam: GroupeFamilial):
        super().__init__(parent)
        self.frame_fam = frame_fam
        self.label = ttk.Label(self, text="Arbre des ascendants ici")
        self.label.pack()

    def afficher_arbre(self):
        pid = self.frame_fam.person_id
        if pid:
            self.label.config(text=f"Arbre des ascendants pour {pid}")
            print(f"[Ascendants] Affichage arbre ascendants pour {pid}")
        else:
            self.label.config(text="Aucun individu sélectionné")


# -------------------------
# Onglet Chronique
# -------------------------
class OngletChronique(ttk.Frame):
    def __init__(self, parent, frame_fam: GroupeFamilial):
        super().__init__(parent)
        self.frame_fam = frame_fam
        self.label = ttk.Label(self, text="Chronique de l’individu ici")
        self.label.pack()

    def afficher_chronique(self):
        pid = self.frame_fam.person_id
        if pid:
            self.label.config(text=f"Chronique de l’individu {pid}")
            print(f"[Chronique] Affichage chronique pour {pid}")
        else:
            self.label.config(text="Aucun individu sélectionné")


# -------------------------
# Fenêtre principale
# -------------------------
root = tk.Tk()
root.title("Test Notebook complet")
root.geometry("600x400")

notebook = ttk.Notebook(root)
notebook.pack(fill="both", expand=True)

# Onglet Groupe Familial
frame_fam = GroupeFamilial(notebook)
notebook.add(frame_fam, text="Groupe familial")
frame_fam.afficher_famille(person_id=55)  # charge un individu

# Onglet Descendants
frame_desc = OngletDescendants(notebook, frame_fam)
notebook.add(frame_desc, text="Descendants")

# Onglet Ascendants
frame_asc = OngletAscendants(notebook, frame_fam)
notebook.add(frame_asc, text="Ascendants")

# Onglet Chronique
frame_chron = OngletChronique(notebook, frame_fam)
notebook.add(frame_chron, text="Chronique")


# -------------------------
# Gestion automatique des affichages selon l'onglet
# -------------------------
def on_tab_change(event):
    notebook = event.widget
    tab_id = notebook.select()
    tab_text = notebook.tab(tab_id, "text")

    if tab_text == "Descendants":
        frame_desc.afficher_arbre()
    elif tab_text == "Ascendants":
        frame_asc.afficher_arbre()
    elif tab_text == "Chronique":
        frame_chron.afficher_chronique()

notebook.bind("<<NotebookTabChanged>>", on_tab_change)

root.mainloop()

