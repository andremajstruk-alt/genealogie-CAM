import tkinter as tk
from tkinter import ttk, messagebox
from typing import Optional, Callable
from Dev.modules.modulelangues import langues_disponibles, charger_langue

def _build_dialog(parent: Optional[tk.Misc]) -> Callable[[], None]:
    """Retourne une fonction qui affiche la boîte de dialogue de choix de langue."""
    def _show() -> None:
        top = tk.Toplevel(parent) if parent else tk.Toplevel()
        top.title("Choix de la langue")
        top.transient(parent)
        top.grab_set()

        langs = langues_disponibles()
        if not langs:
            messagebox.showwarning("Langues", "Aucune langue disponible dans le dossier 'locals'.", parent=top)
            top.destroy()
            return

        frm = ttk.Frame(top, padding=8)
        frm.pack(fill="both", expand=True)

        ttk.Label(frm, text="Langue :").grid(row=0, column=0, sticky="w", padx=4, pady=4)
        sel = tk.StringVar(value=langs[0])
        combo = ttk.Combobox(frm, values=langs, textvariable=sel, state="readonly", width=20)
        combo.grid(row=0, column=1, sticky="w", padx=4, pady=4)
        combo.set(langs[0])

        def on_ok() -> None:
            lang = sel.get()
            try:
                charger_langue(lang)
                messagebox.showinfo("Langue", f"Langue définie sur : {lang}", parent=top)
            except Exception as e:
                messagebox.showerror("Erreur", f"Impossible de charger la langue {lang} :\n{e}", parent=top)
            finally:
                top.destroy()

        def on_cancel() -> None:
            top.destroy()

        btn_frame = ttk.Frame(frm)
        btn_frame.grid(row=1, column=0, columnspan=2, pady=(8,0))
        ttk.Button(btn_frame, text="Annuler", command=on_cancel).pack(side="left", padx=6)
        ttk.Button(btn_frame, text="OK", command=on_ok).pack(side="left", padx=6)

        # focus
        combo.focus_set()
        top.wait_window(top)

    return _show

def changer_langue(parent: Optional[tk.Misc] = None) -> Callable[[], None]:
    """
    Retourne une callback affichant la boîte de dialogue de choix de langue.
    Usage recommandé dans le menu :
      options_menu.add_command(label="Choix Langue", command=changer_langue(self))
    Dans votre code actuel, vous appelez déjà `changer_langue()` au moment de créer le menu :
      options_menu.add_command(..., command=changer_langue())
    ce qui fonctionne aussi (la fonction appelée retourne la callback).
    """
    return _build_dialog(parent)