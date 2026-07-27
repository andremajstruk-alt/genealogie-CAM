import tkinter as tk
from tkinter import messagebox

def ouvrir_saisie():
    # Création d'une nouvelle petite fenêtre
    saisie_win = tk.Toplevel(root)
    saisie_win.title("Nouvelle saisie")

    tk.Label(saisie_win, text="Nom :").grid(row=0, column=0)
    entry_nom = tk.Entry(saisie_win)
    entry_nom.grid(row=0, column=1)

    tk.Label(saisie_win, text="Prénom :").grid(row=1, column=0)
    entry_prenom = tk.Entry(saisie_win)
    entry_prenom.grid(row=1, column=1)

    def enregistrer():
        nom = entry_nom.get()
        prenom = entry_prenom.get()
        if nom and prenom:
            messagebox.showinfo("OK", f"Personne ajoutée : {prenom} {nom}")
            saisie_win.destroy()  # ferme la fenêtre après saisie
        else:
            messagebox.showwarning("Erreur", "Nom et prénom obligatoires")

    btn_save = tk.Button(saisie_win, text="Enregistrer", command=enregistrer)
    btn_save.grid(row=2, column=0, columnspan=2, pady=5)

# --- Fenêtre principale (recherche) ---
root = tk.Tk()
root.title("Recherche")

# Ici tu aurais déjà ton affichage des résultats
tk.Label(root, text="Résultats de recherche...").pack(pady=20)

# Ajout du bouton "Saisie"
btn_saisie = tk.Button(root, text="Nouvelle saisie", command=ouvrir_saisie)
btn_saisie.pack(pady=10)

root.mainloop()
