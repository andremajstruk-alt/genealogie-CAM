# ====================
# Variables globales
# ====================
current_person_id = None  # individu affiché dans l'onglet Famille


# ====================
# Mise à jour affichage Famille
# ====================
def refresh_family_view():
    for w in frame_family.winfo_children():
        w.destroy()

    if not current_person_id:
        tk.Label(frame_family, text="Aucun individu sélectionné").pack(pady=20)
        return

    person = get_person(current_person_id)
    if not person:
        tk.Label(frame_family, text="Individu introuvable").pack(pady=20)
        return

    pid, firstname, lastname, birthdate = person
    tk.Label(frame_family, text=f"{firstname} {lastname}", font=("Arial", 12, "bold")).pack(pady=5)
    tk.Label(frame_family, text=f"Naissance : {birthdate or 'inconnue'}").pack()

    # Recherche famille où il est père ou mère
    cur.execute("SELECT id FROM families WHERE father_id=? OR mother_id=?", (pid, pid))
    fam = cur.fetchone()
    if fam:
        fid = fam[0]
        father_id, mother_id, children = get_family(fid)

        # Père
        if father_id and father_id != pid:
            f = get_person(father_id)
            if f:
                tk.Label(frame_family, text=f"Père : {f[1]} {f[2]} ({f[3] or 'date inconnue'})").pack(anchor="w")

        # Mère
        if mother_id and mother_id != pid:
            m = get_person(mother_id)
            if m:
                tk.Label(frame_family, text=f"Mère : {m[1]} {m[2]} ({m[3] or 'date inconnue'})").pack(anchor="w")

        # Enfants
        if children:
            tk.Label(frame_family, text="Enfants :", font=("Arial", 10, "bold")).pack(anchor="w", pady=5)
            child_ids = [c.strip() for c in children.split(",") if c.strip()]
            for cid in child_ids:
                child = get_person(cid)
                if child:
                    tk.Label(frame_family, text=f" - {child[1]} {child[2]} ({child[3] or 'date inconnue'})").pack(anchor="w")


# ====================
# Fenêtre Recherche
# ====================
def search_person_window():
    win = tk.Toplevel(root)
    win.title("Recherche individu")

    tk.Label(win, text="Nom ou prénom :").grid(row=0, column=0, padx=5, pady=5)
    entry_search = tk.Entry(win)
    entry_search.grid(row=0, column=1, padx=5, pady=5)

    listbox = tk.Listbox(win, width=40, height=10)
    listbox.grid(row=1, column=0, columnspan=2, padx=5, pady=5)

    def do_search():
        listbox.delete(0, tk.END)
        q = "%" + entry_search.get() + "%"
        cur.execute("SELECT id, firstname, lastname, birthdate FROM persons WHERE firstname LIKE ? OR lastname LIKE ?", (q, q))
        results = cur.fetchall()
        for r in results:
            listbox.insert(tk.END, f"{r[0]} - {r[1]} {r[2]} ({r[3] or 'inconnue'})")

    def select_person():
        global current_person_id
        sel = listbox.get(tk.ACTIVE)
        if sel:
            current_person_id = int(sel.split(" - ")[0])
            refresh_family_view()
            win.destroy()

    tk.Button(win, text="Rechercher", command=do_search).grid(row=2, column=0, pady=5)
    tk.Button(win, text="Sélectionner", command=select_person).grid(row=2, column=1, pady=5)
