#!/usr/bin/env python3
"""Rend exécutables les scripts du dossier Dev/scripts.
Usage: python Dev/scripts/make_scripts_executable.py
"""
import os
import stat

SCRIPTS = ["find_imports.sh"]
BASE = os.path.join(os.path.dirname(__file__))

for s in SCRIPTS:
    path = os.path.join(BASE, s)
    try:
        st = os.stat(path)
        os.chmod(path, st.st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        print(f"OK: rendu exécutable -> {path}")
    except FileNotFoundError:
        print(f"Non trouvé: {path}")
    except Exception as e:
        print(f"Erreur sur {path}: {e}")
