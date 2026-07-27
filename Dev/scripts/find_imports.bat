@echo on
REM Usage: find_imports.bat [répertoire]   (par défaut: .)
setlocal enabledelayedexpansion

set "ROOT=%~1"
if "%ROOT%"=="" set "ROOT=."
set "AWK=C:\PERSO\genealogie\CAM\Dev\scripts\awk95.exe"    REM Remplacez par le chemin complet si nécessaire, ex: C:\tools\awk95\awk95.exe
set "SCRIPTDIR=%~dp0"

REM Construire la liste des fichiers .py (quotés)
set "FILES="
for /R "%ROOT%" %%F in (*.py) do (
  set "FILES=!FILES! " "%%F""
)

if "%FILES%"=="" (
  echo Aucun fichier .py trouve dans %ROOT%
  endlocal
  exit /b 1
)

REM Appel unique d'awk avec la liste complète
"%AWK%" -f "%SCRIPTDIR%find_imports.awk" %FILES%

endlocal