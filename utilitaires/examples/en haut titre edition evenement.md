en haut titre "edition evenement"

ligne de menu : "sortie","UCC","carac","lieu","divers"

notebook : 4 onglets :"General","Note","source","temoins"; à droite des onglets: le nom de l'évènement: nom de l'individu

&#x09;onglet "General" :

&#x09;	ligne 1 : combo label "Sûr" valeur 1 à 3

&#x09;		: case à cocher label "événement sensible"

&#x09;	ligne 2 : boite de 3 lignes

&#x09;			ligne 1 : combo label "Date" ci-dessous une description du manuel utilisateur 

&#x09;				**Date Field**: *There are actually several fields that together make up the date fields. You need to signify the date type (normal, about, before, etc.) and the calendar type for a date. The default calendar type can be set in the Database Options Window, Defaults Tab (Options Menu).*

*A brief description of each of the date types may be beneficial:*

*a. "normal" - The most commonly used date type. Used when a specific date is known. A specific date can be a day, month, year or a month, year only or a year only. Even if you do not know the exact day, as long as you are certain of the specific year (or month/year) this should still be considered a "normal" date.*

*b. "about" - This is a date that you are not certain of the exact date.*

*c. "about (est)" - This is similar to the "about" date but is different in that an "about" date was taken from the source document, while an "about (est)" is an about date which you have estimated. If you use this date type, I suggest that you make a note of it's meaning in your records somewhere (such as a Document), as this particular meaning, adopted by CFT, is not a genealogical standard.*

*d. "before" - Use this for the latest date that the event could have occurred.*

*e. "after" - Use this for the earliest date that the event could have occurred.*

*f. "from" - This date type is used for dates that cover more than one date, such as an address. This will allow you to enter two dates: a beginning and an ending date. The event occurred "from" the beginning date "to" the ending date.*

*g. "between" - Use this for a date that occurred sometime between the beginning and ending dates entered.* 

&#x09;			ligne 2 : un champ texte pour saisir la date.

&#x09;			ligne 3 : un champ de saisie label "libre"

&#x09;	ligne 3 : boite de 1 ligne 

&#x09;			ligne 1 champ de saisie label "lieu" 255 caractères

&#x09;	ligne 4 : boite de 1 ligne 

&#x09;			ligne 1 champ de saisie label "divers information" 255 caractères

&#x09;	ligne 5 : boite de 1 ligne

&#x09;			ligne 1 : champ textuel label "chronique" affichant la ligne de la chronique 						correspondant à l'évènement. le champs peux contenir 3 lignes de texte

&#x09;		*Data can be entered into the miscellaneous data field the same way data is entered into the place field. You can type the information directly in, enter a period and the record number or select an existing misc data by pressing the Misc Button. The miscellaneous data field can be up to 250 characters long.*



pour les autres onglets on verra par la suite.



traitements particulier :

la date de l'évènement "BIRT" doit être sauvegarder également dans la table person (update personne)

les lieux doivent être traiter dans la base comme entité individuelle. 

les infos diverses doivent être traité dans la base comme une entité individuelle.

