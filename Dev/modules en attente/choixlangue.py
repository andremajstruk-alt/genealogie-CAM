from modules import langues
import tkinter as tk
from tkinter import ttk

root = tk.Tk()

# récupérer la liste des langues dispo
liste_langues = langues.langues_disponibles()

# exemple : un menu déroulant
langue_var = tk.StringVar(value=langues.langue_courante())

def changer_langue(event=None):
    nouvelles_langue = langue_var.get()
    langues.charger_langue(nouvelles_langue)
    print("Langue actuelle :", langues.langue_courante())

combo_langues = ttk.Combobox(root, textvariable=langue_var, values=liste_langues, state="readonly")
combo_langues.pack(pady=10)
combo_langues.bind("<<ComboboxSelected>>", changer_langue)

root.mainloop()
