@echo off
setlocal
cd /d %~dp0\..
rem Expliciet woordenboek wanneer vendor\bibliotheek (CI-checkout) aanwezig is.
if exist vendor\bibliotheek\data\syllable_dictionary.nl.txt (
  if not defined VSA_SYLLABLE_DICTIONARY set VSA_SYLLABLE_DICTIONARY=vendor\bibliotheek\data\syllable_dictionary.nl.txt
)
call scripts\_msg.cmd section "=== VSA check (CI-spiegel) ==="
call scripts\_ensure.cmd --vsa-tool --pip-e ".[dev,rendering]" --import vsa --import pytest --import PIL
if errorlevel 1 exit /b 1

if exist generated\ci rmdir /s /q generated\ci

python -m ruff check src tests
if errorlevel 1 (
  call scripts\_msg.cmd hard "ERROR  ruff failed"
  exit /b 1
)

python -m pytest
if errorlevel 1 (
  call scripts\_msg.cmd hard "ERROR  pytest failed"
  exit /b 1
)

python -m vsa.cli validate --summary examples\consumer-minimal\content-source
if errorlevel 1 (
  call scripts\_msg.cmd hard "ERROR  validate failed"
  exit /b 1
)

python -m vsa.cli build-markdown examples\consumer-minimal\content-source generated\ci\content generated\ci\static\vsa
if errorlevel 1 (
  call scripts\_msg.cmd hard "ERROR  build-markdown failed"
  exit /b 1
)

call scripts\_msg.cmd ok "OK  check"
exit /b 0
