# TLS PKI Lab

**Sentinel Graphite · v0.2 · Laboratorio educativo de confianza digital**

Criptografía y Seguridad Informática — TLS y PKI, variante B: errores de validación.

Este proyecto permite estudiar cómo un cliente TLS autentica a un servidor mediante certificados X.509 y una infraestructura de clave pública (PKI) propia. Reproduce conexiones TLS 1.3 reales en un entorno local y permite inspeccionar las causas de aceptación o rechazo desde una interfaz gráfica de escritorio.

> Comprende antes de confiar. Cifrar una conexión no basta: también hay que autenticar al servidor.

## Contenido

- [Instalación y ejecución](#instalación-y-ejecución)
- [Escenarios de validación](#escenarios-de-validación)
- [Interfaz gráfica](#interfaz-gráfica)
- [Arquitectura](#arquitectura)
- [Pruebas automatizadas](#pruebas-automatizadas)
- [Reproducibilidad y colaboración](#reproducibilidad-y-colaboración)
- [Solución de problemas](#solución-de-problemas)

## Instalación y ejecución

### Requisitos

- Windows 10/11 (entorno de desarrollo previsto).
- Python **3.12** con `pip` y `venv` disponibles.
- Git, si se va a clonar o actualizar el repositorio.
- Conexión a Internet durante la descarga del código y las dependencias, salvo que ya estén disponibles localmente.

Las dependencias de Python se declaran en `requirements.txt`: `cryptography` para X.509 y `PySide6` para Qt. El código utiliza las API modernas de certificados de `cryptography` (incluidas las fechas UTC, disponibles desde la versión 42). No hace falta instalar OpenSSL como programa independiente para ejecutar la aplicación: el módulo estándar `ssl` utiliza la biblioteca OpenSSL incluida con Python. VS Code es opcional.

### 1. Obtener el proyecto

En GitHub, abre **Code** y copia la URL HTTPS del repositorio. En PowerShell, ejecuta `git clone` seguido de esa URL y entra en la carpeta clonada. Si el repositorio es privado, primero debes tener acceso autorizado. También puedes descargar y extraer el ZIP del repositorio si solo deseas ejecutarlo.

Si ya tienes el proyecto clonado, no lo clones de nuevo; consulta la sección de colaboración.

### 2. Instalación rápida

Abre PowerShell en la carpeta raíz del proyecto (donde se encuentra `main.py`).

```powershell
.\instalar.bat
```

El script comprueba Python 3.12, crea `.venv` si todavía no existe, instala las dependencias declaradas y verifica que las bibliotecas necesarias se puedan importar. No necesita permisos de administrador ni activar el entorno virtual. Si `.venv` ya existe, lo reutiliza; si es incompatible o está incompleto, informa del problema sin borrarlo.

### 3. Abrir la aplicación

```powershell
.\iniciar.bat
```

En el primer inicio, `main.py` prepara la PKI local si no existe y genera los escenarios de prueba. Si la PKI está incompleta, el programa avisa en lugar de sobrescribirla. Los certificados y claves de cada instalación se conservan localmente.

### 4. Comprobar la instalación

Cierra la aplicación y ejecuta:

```powershell
.\probar.bat
```

El resultado esperado de la suite es `OK`. Si aparece `FAIL` o `ERROR`, revisa la salida antes de considerar la instalación verificada.

<details>
<summary>Instalación manual (sin los scripts BAT)</summary>

Desde la raíz del proyecto:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe main.py
```

Si no tienes el lanzador `py`, puedes usar `python -m venv .venv` después de comprobar que `python --version` devuelve Python 3.12.x. No es necesario cambiar la política de ejecución de PowerShell.

</details>

## Escenarios de validación

El laboratorio usa una CA raíz propia, una CA intermedia y un certificado de servidor para `localhost`. El cliente mantiene activa la verificación de certificados y de identidad en todos los experimentos.

| Escenario | Condición experimental | Resultado esperado | Código de referencia de OpenSSL |
|---|---|---|---:|
| Conexión válida | Certificado vigente, identidad correcta, cadena y confianza correctas | Aceptada | — |
| Certificado expirado | El certificado del servidor ya no está vigente | Rechazada | 10 |
| Nombre no coincidente | El cliente espera `otro.test`, pero el SAN del servidor contiene `localhost` | Rechazada | 62 |
| Cadena incompleta | El servidor no presenta la CA intermedia necesaria | Rechazada | 20 |
| CA no confiable | El cliente confía en una raíz distinta de la que emitió la cadena | Rechazada | 19 |

Los códigos son las referencias de los escenarios construidos en este laboratorio. El resultado real se obtiene de OpenSSL en cada conexión. En particular, el código 19 corresponde a la configuración que presenta también la raíz no confiable; no es un código universal para cualquier problema de confianza.

El modo libre combina cuatro condiciones binarias y produce 16 configuraciones (una válida, cuatro con un fallo y once con varios). Cuando hay varios problemas, se espera un rechazo de certificado, pero no se presupone qué error reportará primero OpenSSL.

## Interfaz gráfica

| Módulo | Propósito |
|---|---|
| Inicio | Navegación mediante el tablero hexagonal de Sentinel Graphite. |
| Laboratorio | Ejecutar los cinco escenarios, visualizar el resultado y consultar el diagnóstico. |
| Certificados | Explorar propiedades X.509, extensiones, claves públicas, firmas, huellas y comparar certificados. |
| Cadena PKI | Examinar certificados presentados, firmas disponibles y ancla de confianza configurada. |
| Handshake | Estudiar el flujo teórico de TLS 1.3 junto con el resultado observado de la conexión. |
| Historial | Recuperar resultados de la sesión sin repetir la conexión. |
| Modo libre (Sandbox) | Configurar y ejecutar combinaciones de errores. |
| Modo detective | Investigar evidencias, comprobar hipótesis y probar una reparación mediante otra conexión real. |
| Configuración | Mostrar u ocultar Sandbox y Detective sin borrar su código. |

Las animaciones del laboratorio presentan datos de una prueba ya realizada; se pueden omitir cuando el resultado esté disponible. El diagrama del handshake es una representación didáctica, no una captura de paquetes. El analizador complementa la validación de OpenSSL y no pretende sustituir un validador X.509 general.

### Demostración sugerida

1. Ejecuta la conexión válida y comprueba TLS 1.3 y el intercambio de datos.
2. Ejecuta el caso expirado y examina las fechas del certificado.
3. Ejecuta el nombre no coincidente y compara el SAN con la identidad esperada.
4. Ejecuta la cadena incompleta y la CA no confiable; explica por qué son problemas diferentes.
5. Si hay tiempo, muestra el modo libre o un expediente de Detective.

Desde **Configuración** se pueden ocultar los dos módulos opcionales para concentrarse en los cinco casos principales. Las preferencias se conservan localmente. Si las vistas de análisis muestran un resultado anterior de Sandbox, ejecuta un escenario original para actualizar su contexto.

## Arquitectura

### Jerarquía de confianza

```mermaid
graph TD
    R[CA raíz propia] -->|Firma| I[CA intermedia]
    I -->|Firma| S[Certificado de servidor: localhost]
    C[Cliente TLS] -->|Ancla de confianza| R
    C <-->|TLS 1.3 sobre TCP local| S
```

La raíz se configura como ancla de confianza en el contexto del cliente, no en el almacén global de Windows. El servidor presenta su certificado y los certificados de cadena correspondientes al escenario. En TLS no es obligatorio enviar la raíz; el laboratorio la incluye en determinadas variantes para estudiar el comportamiento de validación.

### Flujo de ejecución

```mermaid
graph LR
    UI[Interfaz PySide6] --> W[ExperimentWorker]
    W --> E[Experimento local]
    E --> S[Servidor TLS]
    E --> C[Cliente TLS]
    S <-->|127.0.0.1| C
    W --> A[Analizador X.509]
    E --> R[Resultado TLS real]
    A --> V[Vistas de análisis]
    R --> V
```

La interfaz utiliza un trabajador Qt para no bloquear la ventana durante las conexiones. El ejecutor prepara un servidor en `127.0.0.1` con un puerto disponible y un cliente con validación obligatoria. El resultado distingue una conexión aceptada, un rechazo de certificado y otros errores de ejecución.

### Estructura principal

```text
TLS-PKI-Lab/
├── core/
│   ├── pki.py                  # Generación de claves y certificados X.509
│   ├── server.py               # Contexto y servidor TLS 1.3
│   ├── client.py               # Contexto y cliente TLS con validación
│   ├── experiments.py          # Escenarios y conexiones reales
│   ├── certificate_analyzer.py # Inspección y verificación de certificados
│   ├── sandbox.py              # Configuraciones combinadas
│   └── detective.py            # Casos, evidencias e hipótesis
├── desktop/
│   ├── main_window.py          # Navegación, coordinación e historial
│   ├── worker.py               # Ejecución en segundo plano
│   ├── styles.py               # Estilos Qt de Sentinel Graphite
│   ├── widgets/                # Componentes visuales reutilizables
│   └── views/                  # Pantallas de la aplicación
├── tests/
│   ├── run_tests.py            # Ejecutor aislado
│   ├── test_tls_lab.py         # Pruebas de integración
│   └── test_logic.py           # Pruebas unitarias
├── certificates/              # Generada localmente; no se publica
├── main.py                    # Punto de entrada
├── requirements.txt
├── instalar.bat
├── iniciar.bat
├── probar.bat
└── README.md
```

Se omiten los archivos auxiliares de los paquetes y otras carpetas locales en este esquema.

### Uso sin interfaz gráfica

Cierra primero la aplicación: los comandos del núcleo pueden volver a preparar certificados experimentales. Desde la raíz, con la PKI inicial ya generada:

```powershell
# Los cinco escenarios
.\.venv\Scripts\python.exe -m core.experiments

# Un escenario específico
.\.venv\Scripts\python.exe -m core.experiments expired

# Inspección y comparación de certificados
.\.venv\Scripts\python.exe -m core.certificate_analyzer valid
.\.venv\Scripts\python.exe -m core.certificate_analyzer compare
```

Identificadores de los casos: `valid`, `expired`, `hostname`, `incomplete`, `untrusted`.

## Pruebas automatizadas

La suite utiliza `unittest` (biblioteca estándar). `tests/run_tests.py` copia el código necesario a un directorio temporal, genera una PKI de prueba independiente y ejecuta las verificaciones. No copia ni modifica las claves de la instalación original.

```powershell
# Suite completa
.\probar.bat

# Solo lógica de Sandbox y Detective
.\probar.bat --logic-only

# Alternativa sin BAT
.\.venv\Scripts\python.exe tests/run_tests.py
```

La suite incluye 13 métodos de prueba, varios de ellos con subpruebas:

- Firmas, restricciones, vigencia, identidad y correspondencia de claves de la PKI.
- Política de validación obligatoria del cliente.
- Cinco escenarios originales y 16 configuraciones del modo libre.
- Coherencia del analizador y de las evidencias con los escenarios.
- Selección de casos, comparación de hipótesis y una nueva conexión tras la reparación.

El ejecutor informa de las versiones de Python y OpenSSL y devuelve un código de salida distinto de cero si falla. Las pruebas no sustituyen la revisión manual de la GUI (navegación, animaciones, visibilidad de módulos y recuperación del historial).

## Reproducibilidad y colaboración

### Versiones de dependencias

`requirements.txt` es el manifiesto de instalación del proyecto. Para una reproducción más estricta en Windows con Python 3.12, el equipo puede generar un archivo de versiones exactas **después de verificar una instalación limpia y superar las pruebas**:

```powershell
.\.venv\Scripts\python.exe -m pip freeze | Set-Content -Encoding utf8 requirements-lock.txt
```

Revisa que el archivo no contenga rutas locales, instalaciones editables o referencias privadas antes de publicarlo. Si el equipo incorpora ese archivo al repositorio, se puede instalar con:

```powershell
.\instalar.bat --lock
```

El modo normal usa `requirements.txt`; el modo `--lock` exige que exista `requirements-lock.txt`. El archivo congelado depende de la plataforma y la versión de Python utilizadas. No se distribuye un lock sin verificar.

### Actualizar una instalación existente

Cierra la aplicación y abre una terminal en el repositorio. Comprueba que estás en la rama acordada y que no tienes cambios locales pendientes que puedan interferir:

```powershell
git status
git pull --ff-only
.\instalar.bat
.\probar.bat
.\iniciar.bat
```

Si Git no puede avanzar directamente, revisa la situación con el equipo; no borres cambios ni fuerces la actualización. No necesitas volver a clonar ni regenerar la PKI solo por actualizar el código.

### Límites y seguridad

- Uso educativo en un entorno local controlado. No es una PKI ni un servicio TLS para producción.
- El cliente conserva `CERT_REQUIRED` y `check_hostname`; no se desactiva la validación para aceptar certificados incorrectos.
- No se instalan CA en el almacén de confianza del sistema ni se necesitan permisos de administrador.
- No publiques `certificates/`, claves privadas, `.venv/`, archivos de resultados locales ni secretos. Revisa `.gitignore` y `git status` antes de cada commit.
- El historial es de sesión. Las preferencias de visibilidad son locales a la instalación.
- La revocación de certificados, la transición poscuántica y la versión web no forman parte de esta versión.

## Solución de problemas

| Problema | Qué comprobar |
|---|---|
| No se encuentra Python 3.12 | Instala Python 3.12 desde su sitio oficial y comprueba `py -3.12 --version` o `python --version`. |
| `.venv` incompatible o incompleto | Cierra la aplicación, conserva el entorno anterior con otro nombre y ejecuta `instalar.bat` para crear uno nuevo. No borres `certificates/`. |
| Falta `PySide6` o `cryptography` | Ejecuta `instalar.bat` y revisa cualquier error de `pip`. |
| PKI incompleta | Conserva una copia de los archivos existentes y consulta al equipo antes de regenerar; el instalador no los modifica. |
| Fallan las fechas de los certificados | Comprueba la fecha y hora del sistema. Los certificados originales pueden vencer con el tiempo. |
| No aparecen Sandbox o Detective | Abre Configuración y habilita los módulos correspondientes. |
| La suite falla | Lee el nombre de la prueba, el traceback y las versiones de Python/OpenSSL. No cambies los códigos esperados solo para hacer pasar una prueba. |

## Referencias técnicas

- [RFC 8446 — TLS 1.3](https://www.rfc-editor.org/rfc/rfc8446)
- [RFC 5280 — Certificados X.509 y validación de rutas](https://www.rfc-editor.org/rfc/rfc5280)
- [Python: módulo ssl](https://docs.python.org/3.12/library/ssl.html)
- [cryptography: X.509](https://cryptography.io/en/latest/x509/)
- [Qt for Python / PySide6](https://doc.qt.io/qtforpython-6/)

---

Proyecto académico de Criptografía y Seguridad Informática · TLS y PKI, variante B.
