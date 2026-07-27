import tkinter as tk
from tkinter import ttk

# --- Frame Groupe Familial ---
class GroupeFamilial(tk.Frame):
    def __init__(self, master, person_id=None, **kwargs):
        super().__init__(master, **kwargs)
        self.person_id = person_id

        # Labels principaux
        self.lbl_person = tk.Label(self, text="Personne : ")
        self.lbl_spouse = tk.Label(self, text="Épouse : ")
        self.lbl_father = tk.Label(self, text="Père : ")
        self.lbl_mother = tk.Label(self, text="Mère : ")
        self.lbl_children = tk.Label(self, text="Enfants : ")

        # Placement
        self.lbl_person.grid(row=0, column=0, sticky="w", pady=5)
        self.lbl_spouse.grid(row=1, column=0, sticky="w", pady=5)
        self.lbl_father.grid(row=2, column=0, sticky="w", pady=5)
        self.lbl_mother.grid(row=3, column=0, sticky="w", pady=5)
        self.lbl_children.grid(row=4, column=0, sticky="nw", pady=5)

        # Zone enfants
        self.children_frame = tk.Frame(self)
        self.children_frame.grid(row=4, column=1, sticky="w")

        # Boutons navigation
        self.btn_frame = tk.Frame(self)
        self.btn_frame.grid(row=5, column=0, columnspan=2, pady=10)

        self.btn_pere = tk.Button(self.btn_frame, text="Père", command=lambda: self.load_family("pere"))
        self.btn_mere = tk.Button(self.btn_frame, text="Mère", command=lambda: self.load_family("mere"))
        self.btn_epouse = tk.Button(self.btn_frame, text="Épouse", command=lambda: self.load_family("epouse"))
        self.btn_enfant = tk.Button(self.btn_frame, text="Enfant", command=lambda: self.load_family("enfant"))

        self.btn_pere.grid(row=0, column=0, padx=5)
        self.btn_mere.grid(row=0, column=1, padx=5)
        self.btn_epouse.grid(row=0, column=2, padx=5)
        self.btn_enfant.grid(row=0, column=3, padx=5)

        # Chargement initial
        self.load_family(person_id)

    def load_family(self, person_id):
        """ Charge les infos familiales (ici en dur pour test, après ce sera SQLite). """
        # Efface les anciens enfants
        for widget in self.children_frame.winfo_children():
            widget.destroy()

        if person_id is None:
            self.lbl_person.config(text="Personne : Aucune sélection")
            self.lbl_spouse.config(text="Épouse : -")
            self.lbl_father.config(text="Père : -")
            self.lbl_mother.config(text="Mère : -")
            return

        # --- Données factices (à remplacer par SELECT en base)
        self.lbl_person.config(text=f"Personne : [ID {person_id}] Dupont Jean")
        self.lbl_spouse.config(text="Épouse : [ID 2] Martin Jeanne")
        self.lbl_father.config(text="Père : [ID 3] Dupont Pierre")
        self.lbl_mother.config(text="Mère : [ID 4] Durant Marie")

        enfants = [
            (5, "Dupont Paul"),
            (6, "Dupont Sophie"),
            (7, "Dupont Louis")
        ]

        for cid, nom in enfants:
            tk.Label(self.children_frame, text=f"[ID {cid}] {nom}").pack(anchor="w")


# --- Fenêtre principale ---
def main():
    root = tk.Tk()
    root.title("CFT Like")

    notebook = ttk.Notebook(root)
    notebook.pack(fill="both", expand=True)

    # Onglet Recherche
    recherche_frame = tk.Frame(notebook)
    tk.Label(recherche_frame, text="Résultats de recherche...").pack(pady=20)
    notebook.add(recherche_frame, text="Recherche")

    # Onglet Saisie (placeholder pour l’instant)
    saisie_frame = tk.Frame(notebook)
    tk.Label(saisie_frame, text="Formulaire de saisie...").pack(pady=20)
    notebook.add(saisie_frame, text="Saisie")

    # Onglet Groupe Familial
    famille_frame = GroupeFamilial(notebook, person_id=1)  # on affiche la personne ID 1
    notebook.add(famille_frame, text="Groupe familial")

    root.mainloop()


if __name__ == "__main__":
    main()

