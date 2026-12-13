@echo off
setlocal
rem Ejecuta la suite aislada de la fase 7.1 y conserva su codigo de salida.
rem Opcional: probar.bat --logic-only
pushd "%~dp0" || exit /b 1
if not exist "tests\run_tests.py" goto missing_tests
if not exist ".venv\Scripts\python.exe" goto missing_venv
".venv\Scripts\python.exe" tests\run_tests.py %*
set "RC=%ERRORLEVEL%"
popd
exit /b %RC%

:missing_tests
echo ERROR: falta tests\run_tests.py. Incorpora la fase 7.1 antes de probar.
popd
exit /b 1
:missing_venv
echo ERROR: ejecuta instalar.bat primero.
popd
exit /b 1
