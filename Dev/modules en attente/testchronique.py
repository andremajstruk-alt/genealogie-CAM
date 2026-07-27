import tkinter as tk
from onglet_chronique import OngletChronique  # ton fichier précédent
from fakedb import FakeDB                    # le faux DB ci-dessus

root = tk.Tk()
root.title("Test Chronique")

db = FakeDB()
# On crée l’onglet chronique avec la personne 1
onglet = OngletChronique(root, db, person_id=1, lang="fr")
onglet.pack(fill="both", expand=True)

root.mainloop()

