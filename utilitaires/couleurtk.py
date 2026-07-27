import tkinter as tk
from tkinter import colorchooser

root = tk.Tk()

def choisir_couleur():
    couleur = colorchooser.askcolor(title="Choisir une couleur")
    print(f"Couleur sélectionnée : {couleur[1]}")  # Format hex

tk.Button(root, text="Choisir une couleur", command=choisir_couleur).pack(pady=20)

root.mainloop()
