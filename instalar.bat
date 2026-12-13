@echo off
setlocal
rem Preparacion de TLS PKI Lab. No modifica certificados ni claves.
rem Ejecutar desde PowerShell: .\instalar.bat [--lock]
pushd "%~dp0" || exit /b 1
set "REQ=requirements.txt"
if "%~1"=="" goto check_files
if /i not "%~1"=="--lock" goto usage
if not "%~2"=="" goto usage
set "REQ=requirements-lock.txt"

:check_files
if not exist "main.py" goto missing_project
if not exist "requirements.txt" goto missing_project
if not exist "%REQ%" goto missing_requirements
if exist ".venv\Scripts\python.exe" goto check_venv
if exist ".venv" goto broken_venv

rem Primero buscamos el lanzador de Python; si no esta, probamos PATH.
echo [1/4] Buscando Python 3.12 y creando el entorno virtual...
py -3.12 -c "import sys; sys.exit(0 if sys.version_info[:2] == (3,12) else 1)" >nul 2>&1
if not errorlevel 1 goto create_py
python -c "import sys; sys.exit(0 if sys.version_info[:2] == (3,12) else 1)" >nul 2>&1
if errorlevel 1 goto missing_python
python -m venv .venv
if errorlevel 1 goto failed
goto check_venv

:create_py
py -3.12 -m venv .venv
if errorlevel 1 goto failed

:check_venv
rem No eliminamos ni reemplazamos un entorno existente incompatible.
if not exist ".venv\Scripts\python.exe" goto broken_venv
".venv\Scripts\python.exe" -c "import sys; sys.exit(0 if sys.version_info[:2] == (3,12) else 1)"
if errorlevel 1 goto broken_venv
echo [1/4] Entorno virtual Python 3.12 disponible.
".venv\Scripts\python.exe" --version
if errorlevel 1 goto failed

echo [2/4] Instalando dependencias desde %REQ%...
".venv\Scripts\python.exe" -m pip install -r "%REQ%"
if errorlevel 1 goto failed

echo [3/4] Comprobando dependencias instaladas...
".venv\Scripts\python.exe" -m pip check
if errorlevel 1 goto failed

echo [4/4] Comprobando TLS 1.3 y las bibliotecas del laboratorio...
rem Comprobamos las API que usa el proyecto, no solo que exista el paquete.
".venv\Scripts\python.exe" -c "import sys, ssl, cryptography, PySide6; from PySide6 import QtWidgets; from cryptography import x509; assert ssl.HAS_TLSv1_3, 'TLS 1.3 no disponible'; assert hasattr(x509.Certificate, 'not_valid_before_utc') and hasattr(x509.Certificate, 'not_valid_after_utc') and hasattr(x509.Certificate, 'verify_directly_issued_by') and hasattr(x509, 'load_pem_x509_certificates'), 'API X.509 incompatible'; print(ssl.OPENSSL_VERSION); print('cryptography:', cryptography.__version__); print('PySide6:', PySide6.__version__)"
if errorlevel 1 goto failed

echo.
echo Instalacion completada. Ejecuta iniciar.bat para abrir el laboratorio.
echo Ejecuta probar.bat para comprobar el funcionamiento del nucleo.
popd
exit /b 0

:usage
echo Uso: instalar.bat [--lock]
goto failed
:missing_project
echo ERROR: faltan main.py o requirements.txt. Coloca el BAT en la raiz del proyecto.
goto failed
:missing_requirements
echo ERROR: no existe %REQ%. Usa instalar.bat sin --lock o solicita el lock verificado.
goto failed
:missing_python
echo ERROR: no se encontro Python 3.12. Instala esa version y vuelve a ejecutar.
goto failed
:broken_venv
echo ERROR: .venv esta incompleto o no usa Python 3.12.
echo Conserva el entorno anterior con otro nombre antes de crear uno nuevo.
goto failed
:failed
echo Instalacion no completada. Revisa el mensaje anterior. No se modificaron certificados.
popd
exit /b 1
