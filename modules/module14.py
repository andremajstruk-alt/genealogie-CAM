Parfait 😄 voici une version adaptée de ta méthode rechercher() dans FenetreRecherche,
avec la colonne Âge calculée automatiquement selon la naissance et la date de décès :

    from datetime import datetime

class FenetreRecherche(tk.Toplevel):
    def __init__(self, parent, groupe_familial, db_name=DB_NAME):
        super().__init__(parent)
        self.title("Recherche d'une personne")
        self.geometry("500x300")
        self.groupe_familial = groupe_familial
        self.db_name = db_name
        self.parent = parent

        # Zone recherche
        frame_search = ttk.Frame(self)
        frame_search.pack(padx=10, pady=10, fill="x")

        ttk.Label(frame_search, text="ID :").grid(row=0, column=0, sticky="w")
        self.entry_id = ttk.Entry(frame_search, width=10)
        self.entry_id.grid(row=0, column=1, padx=5)

        ttk.Label(frame_search, text="Nom ou prénom :").grid(row=0, column=2, sticky="w")
        self.entry_name = ttk.Entry(frame_search, width=25)
        self.entry_name.grid(row=0, column=3, padx=5)

        ttk.Button(frame_search, text="Rechercher", command=self.rechercher).grid(row=0, column=4, padx=5)

        # Résultats
        colonnes = ("ID", "Nom complet", "Naissance", "Décès", "Âge")
        self.tree = ttk.Treeview(self, columns=colonnes, show="headings")
        for col in colonnes:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=120)
        self.tree.pack(fill="both", expand=True, padx=10, pady=10)

        # Double-clic sur une ligne = ouvrir famille
        self.tree.bind("<Double-1>", self.selectionner_personne)

    def calculer_age(self, birth, death=None):
        """Calcule l'âge à partir de birth et éventuellement death"""
        if not birth:
            return ""
        if isinstance(birth, str):
            try:
                birth = datetime.strptime(birth, "%Y-%m-%d").date()
            except ValueError:
                return ""
        if death:
            if isinstance(death, str):
                try:
                    death = datetime.strptime(death, "%Y-%m-%d").date()
                except ValueError:
                    death = None
            ref_date = death or datetime.today().date()
        else:
            ref_date = datetime.today().date()
        age = ref_date.year - birth.year - ((ref_date.month, ref_date.day) < (birth.month, birth.day))
        return age

    def rechercher(self):
        """Recherche par ID ou nom"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        self.tree.delete(*self.tree.get_children())

        try:
            if self.entry_id.get():
                cursor.execute("""
                    SELECT id, first_name, last_name, birth_date, death_date 
                    FROM persons WHERE id=?;
                """, (self.entry_id.get(),))
                resultats = cursor.fetchall()
            else:
                nom = "%" + self.entry_name.get() + "%"
                cursor.execute("""
                    SELECT id, first_name, last_name, birth_date, death_date 
                    FROM persons 
                    WHERE first_name LIKE ? OR last_name LIKE ?
                    ORDER BY last_name, first_name;
                """, (nom, nom))
                resultats = cursor.fetchall()

            for row in resultats:
                pid, fn, ln, birth, death = row
                age = self.calculer_age(birth, death)
                self.tree.insert("", "end", values=(pid, f"{fn} {ln}", birth or "", death or "", age))

            if not resultats:
                messagebox.showinfo("Résultat", "Aucune personne trouvée.")
        finally:
            conn.close()

    def selectionner_personne(self, event):
        selected = self.tree.selection()
        if not selected:
            return
        item = self.tree.item(selected[0])
        pid = item["values"][0]

        self.groupe_familial.afficher_famille(pid)
        self.destroy()
