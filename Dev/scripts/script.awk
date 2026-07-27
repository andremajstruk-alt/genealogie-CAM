BEGIN {
    print "=== ANALYSE DES IMPORTS PYTHON ==="
    print ""
    
    # Tableaux globaux pour le récapitulatif
    total_fichiers_avec_doublons = 0
    
    # Étape 1 : Récupérer la liste des fichiers .py dans un tableau
    nb_fichiers = 0
    system("dir /b *.py > fichiers.txt")
    
    # Lire le fichier
    while ((getline fichier < "fichiers.txt") > 0) {
        print "Fichier trouvé: ", fichier
    }
    close("fichiers.txt")

    s= getline fichier < "C:/PERSO/genealogie/CAM/Dev/scripts/fichiers.txt"
	print s
	print "fichier = ", fichier 
    while ( s>0) {
        s= getline fichier < "C:/PERSO/genealogie/CAM/Dev/scripts/fichiers.txt"
	print fichier
        nb_fichiers++
        fichiers[nb_fichiers] = fichier
    }
    close("C:/PERSO/genealogie/CAM/Dev/scripts/fichiers.txt")
    
    print "Fichiers Python trouvés:", nb_fichiers
    print ""
    
    # Étape 2 : Analyser chaque fichier
    for (i = 1; i <= nb_fichiers; i++) {
        nom_fichier = fichiers[i]
        print "----------------------------------------"
        print "Fichier:", nom_fichier
        print "----------------------------------------"
        
        # Tableau pour stocker les imports de CE fichier
        delete imports_fichier
        nb_imports = 0
        
        # Tableau pour détecter les doublons dans CE fichier
        delete vu_dans_fichier
        delete doublons_trouves
        nb_doublons = 0
        
        # Lire le fichier ligne par ligne
        while ((getline ligne < nom_fichier) > 0) {
            
            # Détecter "import module"
            if (ligne ~ /^[ \t]*import /) {
                temp = ligne
                sub(/^[ \t]*import[ \t]+/, "", temp)
                sub(/[ \t]*#.*$/, "", temp)  # Enlever commentaires
                
                # Gérer les imports multiples : import a, b, c
                split(temp, modules, /[ \t]*,[ \t]*/)
                for (j in modules) {
                    module = modules[j]
                    sub(/[ \t]+as.*$/, "", module)  # Enlever "as alias"
                    gsub(/^[ \t]+|[ \t]+$/, "", module)  # Trim
                    
                    if (module != "") {
                        nb_imports++
                        imports_fichier[nb_imports] = "import " module
                        
                        # Vérifier doublon
                        if (module in vu_dans_fichier) {
                            nb_doublons++
                            doublons_trouves[nb_doublons] = "import " module
                            print "  [DOUBLON] import " module
                        } else {
                            vu_dans_fichier[module] = 1
                            print "  import " module
                        }
                    }
                }
            }
            
            # Détecter "from module import ..."
            if (ligne ~ /^[ \t]*from /) {
                temp = ligne
                sub(/^[ \t]*from[ \t]+/, "", temp)
                
                # Extraire le nom du module (avant "import")
                if (match(temp, /import/)) {
                    module = substr(temp, 1, RSTART-1)
                    gsub(/^[ \t]+|[ \t]+$/, "", module)
                    
                    # Extraire ce qui est importé (après "import")
                    imports_detail = substr(temp, RSTART)
                    sub(/^import[ \t]+/, "", imports_detail)
                    sub(/[ \t]*#.*$/, "", imports_detail)  # Enlever commentaires
                    gsub(/^[ \t]+|[ \t]+$/, "", imports_detail)
                    
                    if (module != "") {
                        nb_imports++
                        
                        cle = "from " module
                        imports_fichier[nb_imports] = cle " import " imports_detail
                        
                        # Vérifier doublon
                        if (cle in vu_dans_fichier) {
                            nb_doublons++
                            doublons_trouves[nb_doublons] = cle
                            print "  [DOUBLON] from " module " import " imports_detail
                        } else {
                            vu_dans_fichier[cle] = 1
                            print "  from " module " import " imports_detail
                        }
                    }
                }
            }
        }
        close(nom_fichier)
        
        print ""
        print "Total imports:", nb_imports
        if (nb_doublons > 0) {
            print "*** ATTENTION: " nb_doublons " doublon(s) detecte(s) ! ***"
            
            # Enregistrer pour le récapitulatif global
            total_fichiers_avec_doublons++
            fichiers_problemes[total_fichiers_avec_doublons] = nom_fichier
            nb_doublons_par_fichier[nom_fichier] = nb_doublons
            
            # Stocker les doublons pour ce fichier
            for (d = 1; d <= nb_doublons; d++) {
                detail_doublons[nom_fichier, d] = doublons_trouves[d]
            }
        } else {
            print "Aucun doublon detecte."
        }
        print ""
    }
    
    # RÉCAPITULATIF GLOBAL
    print "========================================"
    print "=== RECAPITULATIF GLOBAL ==="
    print "========================================"
    print ""
    
    if (total_fichiers_avec_doublons == 0) {
        print "Aucun doublon detecte dans tous les fichiers !"
    } else {
        print total_fichiers_avec_doublons " fichier(s) avec des doublons :"
        print ""
        
        for (f = 1; f <= total_fichiers_avec_doublons; f++) {
            fichier_pb = fichiers_problemes[f]
            nb = nb_doublons_par_fichier[fichier_pb]
            
            print "  Fichier: " fichier_pb
            print "  Nombre de doublons: " nb
            print "  Imports en double:"
            
            for (d = 1; d <= nb; d++) {
                print "    - " detail_doublons[fichier_pb, d]
            }
            print ""
        }
    }
    
    print "========================================"
    print "Analyse terminee !"
    print "Total de fichiers analyses:", nb_fichiers
    print "========================================"
}