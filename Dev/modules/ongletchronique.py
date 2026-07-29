"""
ongletchronique.py — Onglet "Chronique" : récit en prose de la vie d'une
personne (naissance, parents, enfants, événements), généré à partir des
templates de phrases JSON (locals/templates.py + locals/template1.py).

⚠️ POINTS REPÉRÉS lors de la revue de code (non corrigés) :

1. DUPLICATION DE LOGIQUE DE RENDU : `render_event()` (méthode de cette
   classe, ligne ~286) réimplémente exactement ce que fait déjà
   `chronique_render.construire_phrase_event()` (charger le template via
   `render_event()` de locals.templates, puis `render_cft_chronicle()`), sans
   passer par ce module partagé. Pareil pour `afficher_entete()` et
   `afficher_parents()`, qui construisent leurs dicts `%NN`/`%N`/`%WD`/`%D`/
   `%P` à la main plutôt que d'appeler `construire_phrase_event()`. Or
   `chronique_render.py` a précisément été écrit pour être LE point unique de
   rendu, découplé de Tkinter, en vue d'un futur export rapport/livre (voir
   son propre docstring). Cette duplication signifie que toute évolution du
   rendu (nouveau champ, correction de bug) doit être répercutée à deux
   endroits. À unifier un jour en faisant passer ongletchronique.py par
   chronique_render.construire_phrase_event() partout.

2. LA SECTION "ÉVÉNEMENTS" NE S'AFFICHE JAMAIS : `afficher_chronique()`
   récupère la liste des événements via
   `if hasattr(self.db, "get_events_for_person"): events = self.db.get_events_for_person(...)`.
   Cette méthode a été retirée de classDB3.DB lors du nettoyage de ce
   fichier (elle interrogeait `events.person_id`, colonne qui n'existe plus
   depuis migration_9 — voir classDB3.py). Le `hasattr` renvoie donc
   maintenant `False`, `events` reste `[]`, et `afficher_events()` n'affiche
   jamais rien au-delà de la naissance (déjà traitée dans l'en-tête).
   IMPORTANT : ce n'est pas une régression introduite par le nettoyage —
   avant suppression, `get_events_for_person()` levait de toute façon une
   `sqlite3.OperationalError` immédiatement capturée par le `try/except`
   englobant, avec le même résultat final (`events = []`). Le comportement
   observable est donc inchangé, mais le problème de fond demeure : pour que
   la chronique affiche vraiment les événements (mariages, etc.), il faudra
   écrire une méthode qui interroge `event_ref`/`events` correctement (sur
   le modèle de `classGestionEvenements.charger_evenements()`), et adapter
   `render_event()`/`afficher_events()` en conséquence — ces derniers
   accèdent à `event.place_nom`/`event.misc_texte`/`event.event_code`,
   attributs qu'une éventuelle ligne `event_ref` récupérée en tuple brut
   n'aura pas sous cette forme.

3. `afficher_chronique_old()` est une méthode legacy manifestement
   remplacée par `afficher_chronique()` (jamais appelée nulle part dans ce
   fichier ni ailleurs). Laissée en l'état, pas supprimée ici — à toi de
   confirmer qu'elle peut partir.
"""

import tkinter as tk
from tkinter import ttk
from locals.templates import load_templates, render_event
from locals.template1 import render_cft_chronicle
from modules.module2fctdate import get_weekday
from modules.ClassPerson import *
from modules.classFamily import *


class OngletChronique(ttk.Frame):
    """
    Onglet affichant la chronique (récit en prose) d'une personne : en-tête
    (nom + naissance), parents, enfants, puis événements (voir avertissement
    #2 en tête de fichier : cette dernière section est actuellement toujours
    vide pour les bases migrées au schéma event_ref).
    """

    def __init__(self, parent, db, person_id, lang="fr"):
        super().__init__(parent)
        self.db = db
        self.person_id = person_id
        print(f"OngletChronique pour person_id={person_id}")
        self.lang = lang
        self.templates = load_templates(lang)

        self.text = tk.Text(self, wrap="word")
        self.text.pack(fill="both", expand=True)
        indiv = self.db.get_person(self.person_id)
        self.afficher_chronique(indiv)

    def afficher_chronique_old(self):
        """
        ⚠️ LEGACY, non appelée (voir avertissement #3 en tête de fichier) :
        première version de l'affichage de chronique, remplacée par
        afficher_chronique(). Laissée en l'état pour référence historique.
        """
        # on efface ce qu'il y a déjà'
        self.text.delete("1.0", "end")
        # récupère la personne principale
        person = self.db.get_person(self.person_id)
        father_id = self.db.get_father(self.person_id)
        father = self.db.get_person(father_id)
        mother_id = self.db.get_mother(self.person_id)
        mother = self.db.get_person(mother_id)

        # 1 : naissance
        print(f"dans chronique on fait la chronique de {person.first_name}")
        # jour = weekday(person["birth_date"])
        data_birth = {
            "first_name": person.first_name,
            "last_name": person.last_name,
            "weekday": get_weekday(person.birth_date,"fr",False),
            "date": person.birth_date,
            "place": person.birth_place
        }
        
        phrase_birth = render_event(
            self.templates, "birth", data_birth, gender=person.gender)

       #  self.text.insert("end", phrase_birth + "\n\n")
        data_nais = {
            "%NP": person.first_name,
            "%NN": person.last_name,
            "%WD": get_weekday(person.birth_date,"fr",False),
            "%D": person.birth_date
            }
        phrase_nais = render_cft_chronicle(phrase_birth,data_nais)
        self.text.insert("end", phrase_nais + "\n")
        # 2 : intro parents
        intro = render_event(self.templates, "parents_intro",
                             {"%NP": person.first_name,
                              "NN": person.last_name})
        print(intro , type(intro))
        self.text.insert("end", str(intro) + "\n")
        intro1 = render_event(self.templates, "parents_intro1",
                             {"%NP": person.first_name,
                              "NN": person.last_name})
        print(intro1 , type(intro1))
        self.text.insert("end", str(intro1) + "\n")

        # 3 : père
        if father:
            data_father = {
                "first_name": father.first_name,
                "last_name": father.last_name,
                "date": father.birth_date,
                "place": father.birth_place
            }
            self.text.insert("end",
                             render_event(self.templates, "father", data_father) + "\n")

        # 4 : mère
        if mother:
            data_mother = {
                "first_name": mother.first_name,
                "last_name": mother.last_name,
                "date": mother.birth_date,
                "place": mother.birth_place
            }
            self.text.insert("end",render_event(self.templates, "mother", data_mother) + "\n")

    def afficher_chronique(self, person_or_id=None):
        """Affiche la chronique pour :
           - une instance Person passée en argument,
           - ou un person_id (int) passé en argument,
           - ou pour self.person_id si None."""
        self.text.delete("1.0", "end")

        # S'assurer que la DB est connectée (si possible)
        if not getattr(self.db, "cursor", None):
            if hasattr(self.db, "connect"):
                try:
                    self.db.connect()
                except Exception as e:
                    self.text.insert("end", f"Erreur connexion DB : {e}\n")
                    return
            else:
                self.text.insert("end", "DB non disponible.\n")
                return

        # Résoudre l'argument en instance Person
        person = None

        # cas : on a reçu un id (int)
        if isinstance(person_or_id, int):
            try:
                person = self.db.get_person(person_or_id)
            except Exception:
                person = None
            if person is None:
                try:
                    person = Person.from_db(self.db, person_or_id)
                except Exception:
                    person = None

        # cas : on a reçu directement une instance Person
        elif isinstance(person_or_id, Person):
            person = person_or_id

        # cas : aucun argument -> utiliser self.person_id
        elif person_or_id is None:
            try:
                person = self.db.get_person(self.person_id)
            except Exception:
                person = None
            if person is None or not isinstance(person, Person):
                try:
                    person = Person.from_db(self.db, self.person_id)
                except Exception:
                    person = None

        # cas inattendu (ex: string) -> tenter de convertir en int puis chercher
        else:
            try:
                pid = int(person_or_id)
                try:
                    person = self.db.get_person(pid)
                except Exception:
                    person = None
                if person is None:
                    try:
                        person = Person.from_db(self.db, pid)
                    except Exception:
                        person = None
            except Exception:
                person = None

        if not person:
            self.text.insert("end", "Personne introuvable.\n")
            return

        # === EN-TÊTE ===
        data_individu = person.chronique_individu()
        self.afficher_entete(data_individu)

        # === PARENTS ===
        data_pere = None
        data_mere = None
        try:
            data_pere = person.chronique_pere(self.db)
        except Exception:
            data_pere = None
        try:
            data_mere = person.chronique_mere(self.db)
        except Exception:
            data_mere = None
        self.afficher_parents(data_pere, data_mere,data_individu)

        # === ENFANTS ===
        try:
            data_enfants = person.chronique_enfants(self.db)
        except Exception:
            data_enfants = None
        self.afficher_enfants(data_enfants, data_individu)

        # === ÉVÉNEMENTS ===
        # ⚠️ Voir avertissement #2 en tête de fichier : hasattr renvoie
        # toujours False depuis le retrait de get_events_for_person, donc
        # cette section reste vide (comportement inchangé par rapport à
        # avant, où l'appel échouait silencieusement de toute façon).
        events = []
        if hasattr(self.db, "get_events_for_person"):
            try:
                events = self.db.get_events_for_person(person.id if isinstance(person, Person) else self.person_id) or []
            except Exception:
                events = []
        self.afficher_events(person, events)

    def afficher_entete(self, data):
        """Affiche l'en-tête : NOM Prénom, puis la phrase de naissance."""
        nom = f"{data['last_name'].upper()} {data['first_name']}"
        self.text.insert("end", f"\n{'='*50}\n")
        self.text.insert("end", f"{nom}\n")
        self.text.insert("end", f"{'='*50}\n\n")
        
        data_birth = {
            "%NN": data['last_name'].upper(),
            "%N": data['first_name'],
            "%WD": get_weekday(data['birth_date'],"fr",False),
            "%D": data['birth_date'],
            "%P": data['birth_place']

        }
           
        phrase_nais = render_cft_chronicle(self.templates["BIRT"],data_birth,data['gender'])
        self.text.insert("end", phrase_nais + "\n")

    def afficher_parents(self, data_pere, data_mere,data_individu):
        """Affiche père et mère : nom + phrase de naissance de chacun."""
        if data_pere: 
            data_ddnp = {"%NN": data_pere['last_name'].upper(),
            "%N": data_pere['first_name'],
            "%WD": get_weekday(data_pere['birth_date'],"fr",False),
            "%D": data_pere['birth_date'],
            "%P": data_pere['birth_place']

            }
        if data_mere:
            data_ddnm = {"%NN": data_mere['last_name'].upper(),
            "%N": data_mere['first_name'],
            "%WD": get_weekday(data_mere['birth_date'],"fr",False),
            "%D": data_mere['birth_date'],
            "%P": data_mere['birth_place']

            }
        if data_pere or data_mere:
            self.text.insert("end", f"LES PARENTS de {data_individu["first_name"]} SONT :\n\n")
        
            if data_pere:
                self.afficher_parent("Père", data_pere)
                phrase_nais = render_cft_chronicle(self.templates["BIRT"],data_ddnp,data_pere['gender'])
                self.text.insert("end", phrase_nais + "\n\n")
        
            if data_mere:
                self.afficher_parent("Mère", data_mere)
                phrase_nais = render_cft_chronicle(self.templates["BIRT"],data_ddnm,data_mere['gender'])
                self.text.insert("end", phrase_nais + "\n\n")
            self.text.insert("end", "\n")

    def afficher_parent(self, role, data):
        """Affiche une ligne "Rôle : Prénom Nom ;" (utilisé pour parents ET enfants, rôle="• Enfant")."""
        texte = f"{role} : {data['first_name']} {data['last_name']}; "
        """
        if data['birth_date'] or data['birth_place']:
            texte += f"       Né(e) le {data['birth_date']} à {data['birth_place']}\n"
    
        if data['death_date'] or data['death_place']:
            texte += f"       Décédé(e) le {data['death_date']} à {data['death_place']}\n"
        """
        if role == "• Enfant" :
            texte += "\n"
        
        self.text.insert("end", texte)

    def afficher_enfants(self, data_enfants, data_individu):
        """Affiche la liste des enfants (dict {id: dict_chronique}), s'il y en a."""
        if data_enfants:
            self.text.insert("end", f" {data_individu["first_name"]} A EU LES ENFANTS SUIVANTS :\n")
        
            for enfant_id, data in data_enfants.items():
                self.afficher_parent("• Enfant", data)

    def afficher_events(self, person, events):
        """
        Affiche les événements (hors naissance, déjà traitée dans l'en-tête).

        ⚠️ Voir avertissement #2 en tête de fichier : `events` est toujours
        vide en l'état actuel (get_events_for_person indisponible), donc ce
        bloc ne produit jamais de sortie visible pour l'instant.
        """
        if events:
            self.text.insert("end", f"{'='*50}\n")
            self.text.insert("end", f"ÉVÉNEMENTS DE {person.last_name.upper()} {person.first_name}\n")
            self.text.insert("end", f"{'='*50}\n\n")

            for event in events:
                # La naissance est déjà affichée dans l'en-tête (afficher_entete)
                if event.event_code == "BIRT":
                    continue
                texte_event = self.render_event(event, person)
                self.text.insert("end", f"• {texte_event}\n")

    def render_event(self, event, person):
        """
        Construit la phrase de chronique pour un événement donné.

        ⚠️ Voir avertissement #1 en tête de fichier : réimplémente
        manuellement ce que fait déjà chronique_render.construire_phrase_event()
        (mêmes deux étapes render_event + render_cft_chronicle), sans
        réutiliser ce module partagé. À unifier un jour.

        NB : c'est ici que sera branché, dans un second temps, le champ
        "chronique" saisi/affiché dans FenetreEditionEvenement (texte figé
        validé par l'utilisateur), en remplacement ou en complément du
        rendu automatique via les templates.
        """
        data_event = {
            "%NP": person.first_name,
            "%NN": person.last_name.upper() if person.last_name else "",
            "%WD": get_weekday(event.date, "fr", False) if event.date else "",
            "%D":  event.date or "",
            "%P":  event.place_nom or "",
            "%S":  event.misc_texte or "",
        }
        try:
            tpl = render_event(self.templates, event.event_code, data_event, gender=person.gender)
            return render_cft_chronicle(tpl, data_event, person.gender)
        except Exception as e:
            return f"[Erreur rendu événement {event.event_code} : {e}]"
