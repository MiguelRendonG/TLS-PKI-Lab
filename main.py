
"""
Punto de entrada de TLS PKI Lab.

Ejecutar este archivo permite preparar automaticamente
la infraestructura criptografica y abrir la interfaz.
"""

import sys

from PySide6.QtWidgets import QApplication, QMessageBox

from core.pki import CERT_DIR, generate_pki
from core.experiments import prepare_scenarios

from desktop.main_window import MainWindow


# =========================================================
# 1. PREPARAR LA INFRAESTRUCTURA PKI
# =========================================================

def initialize_pki():
    """
    Comprueba si existe la PKI original.

    Si no existe, la genera automaticamente.
    Si esta incompleta, evita sobrescribir archivos.
    """

    required_files = [
        "root_ca.key",
        "root_ca.pem",
        "intermediate_ca.key",
        "intermediate_ca.pem",
        "server.key",
        "server.pem",
        "server_chain.pem"
    ]

    existing = [
        name for name in required_files
        if (CERT_DIR / name).exists()
    ]

    if not existing:

        # Primera ejecucion del laboratorio.
        generate_pki()

    elif len(existing) != len(required_files):

        # No regeneramos automaticamente una PKI parcial,
        # porque podriamos mezclar claves y certificados.
        missing = [
            name for name in required_files
            if name not in existing
        ]

        raise RuntimeError(
            "La infraestructura PKI está incompleta.\n"
            "Archivos faltantes:\n"
            + "\n".join(missing)
        )


# =========================================================
# 2. INICIAR LA APLICACION
# =========================================================

def main():

    # QApplication administra el ciclo de vida de Qt.
    app = QApplication(sys.argv)

    app.setApplicationName("TLS PKI Lab")

    # Fusion facilita una apariencia consistente
    # entre diferentes sistemas operativos.
    app.setStyle("Fusion")

    try:

        # Generamos los certificados si es necesario.
        initialize_pki()

        # Preparamos los cinco escenarios experimentales.
        # Solo se hace una vez durante el inicio.
        scenarios = prepare_scenarios()

        # Creamos y mostramos la ventana principal.
        window = MainWindow(scenarios)
        window.show()

    except Exception as error:

        QMessageBox.critical(
            None,
            "Error al iniciar TLS PKI Lab",
            str(error)
        )

        return 1

    # Iniciamos el bucle de eventos de Qt.
    # Mantiene la aplicacion abierta y permite interactuar
    # con botones, ventanas y otros componentes.
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
