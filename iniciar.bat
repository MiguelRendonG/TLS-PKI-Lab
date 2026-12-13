@echo off
setlocal
rem Abre la GUI usando el entorno virtual local, sin activarlo.
pushd "%~dp0" || exit /b 1
if not exist "main.py" goto missing_project
if not exist ".venv\Scripts\python.exe" goto missing_venv
".venv\Scripts\python.exe" main.py
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" echo ERROR: la aplicacion termino con codigo %RC%.
popd
exit /b %RC%

:missing_project
echo ERROR: falta main.py. Coloca el BAT en la raiz del proyecto.
popd
exit /b 1
:missing_venv
echo ERROR: ejecuta instalar.bat primero.
popd
exit /b 1
