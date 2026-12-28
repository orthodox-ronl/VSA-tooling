@echo off
REM Ruimt branches op waarvan alle commits al in origin/development of
REM origin/main zitten. Werkt in elke git-map (bibliotheek en VSA-tooling).
REM
REM   scripts\branches-opruimen.cmd        alleen tonen wat er weg zou gaan
REM   scripts\branches-opruimen.cmd ja     echt verwijderen (lokaal en op GitHub)
REM
REM Nooit verwijderd: main, development, gh-pages, werkplaats, de branch waar je
REM nu op staat, en branches zonder eigen commits (net aangemaakt, nog geen werk).
REM Branches met commits die nergens in main/development zitten blijven staan
REM en worden onderaan getoond. Let op: een branch die met "squash" is
REM samengevoegd telt als niet-gemerged en blijft dus staan.
setlocal EnableDelayedExpansion

set "DOEN=0"
if /i "%~1"=="ja" set "DOEN=1"

git rev-parse --git-dir >nul 2>&1
if errorlevel 1 (
  echo Dit is geen git-map. Ga eerst naar de map van bibliotheek of VSA-tooling.
  exit /b 1
)

for /f "delims=" %%b in ('git branch --show-current') do set "HUIDIG=%%b"

echo Ophalen van GitHub en opruimen van verwijzingen naar al verwijderde branches...
git fetch --prune origin
if errorlevel 1 (
  echo Ophalen is mislukt. Controleer je internetverbinding en probeer opnieuw.
  exit /b 1
)

set "BASIS="
set "TIPS="
for %%r in (origin/development origin/main) do (
  git rev-parse --verify -q %%r >nul 2>&1
  if not errorlevel 1 (
    set "BASIS=!BASIS! %%r"
    for /f "delims=" %%t in ('git rev-parse %%r') do set "TIPS=!TIPS! %%t"
  )
)
if "!BASIS!"=="" (
  echo Geen origin/development of origin/main gevonden. Gestopt.
  exit /b 1
)

set /a N_WEG=0
set /a N_BLIJFT=0
set "BLIJFT="

echo.
echo === Lokale branches ===
for /f "delims=" %%b in ('git for-each-ref "--format=%%(refname:short)" refs/heads') do (
  call :bekijk "%%b" lokaal
)

echo.
echo === Branches op GitHub (origin) ===
for /f "delims=" %%b in ('git for-each-ref "--format=%%(refname:short)" refs/remotes/origin') do (
  call :bekijk "%%b" remote
)

echo.
if defined BLIJFT (
  echo === Blijven staan: bevatten commits die nog nergens gemerged zijn ===
  echo !BLIJFT!
  echo.
)
if "%DOEN%"=="1" (
  echo Klaar: !N_WEG! verwijderd.
) else (
  echo Dit was een proefrun: !N_WEG! branches zouden verwijderd worden.
  echo Echt verwijderen:  scripts\branches-opruimen.cmd ja
)
exit /b 0


:bekijk
REM %1 = branchnaam (bij remote: origin/naam), %2 = lokaal of remote
set "B=%~1"
set "SOORT=%~2"
if "!SOORT!"=="remote" (
  if "!B!"=="origin" exit /b 0
  if "!B!"=="origin/HEAD" exit /b 0
  set "NAAM=!B:~7!"
) else (
  set "NAAM=!B!"
)
REM Vaste branches: nooit verwijderen.
for %%v in (main development gh-pages werkplaats) do (
  if /i "!NAAM!"=="%%v" exit /b 0
)
if "!SOORT!"=="lokaal" if "!NAAM!"=="!HUIDIG!" (
  echo   !NAAM!  [overgeslagen: hier sta je nu op]
  exit /b 0
)

for /f "delims=" %%t in ('git rev-parse "!B!"') do set "TIP=%%t"
for %%t in (!TIPS!) do (
  if "!TIP!"=="%%t" (
    echo   !NAAM!  [overgeslagen: nog geen eigen commits]
    exit /b 0
  )
)

set "GEMERGED=0"
for %%r in (!BASIS!) do (
  git merge-base --is-ancestor "!B!" %%r >nul 2>&1
  if not errorlevel 1 set "GEMERGED=1"
)

if "!GEMERGED!"=="0" (
  set "BLIJFT=!BLIJFT!!NAAM! (!SOORT!)  "
  exit /b 0
)

if "%DOEN%"=="1" (
  if "!SOORT!"=="lokaal" (
    git branch -D "!NAAM!" >nul 2>&1
  ) else (
    git push origin --delete "!NAAM!" >nul 2>&1
  )
  if errorlevel 1 (
    echo   !NAAM!  [VERWIJDEREN MISLUKT: staat hij open in een andere werkmap of is hij beschermd?]
    exit /b 0
  )
  echo   !NAAM!  [verwijderd]
) else (
  echo   !NAAM!  [zou verwijderd worden]
)
set /a N_WEG+=1
exit /b 0
