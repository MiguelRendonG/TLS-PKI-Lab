
"""
Controlador de experimentos TLS y PKI.

Este modulo prepara y ejecuta cinco escenarios:

    1. Conexion valida.
    2. Certificado expirado.
    3. Nombre no coincidente.
    4. Cadena incompleta.
    5. CA no confiable.

Todos los experimentos utilizan conexiones TLS 1.3 reales
en el computador local.

Los errores de validacion son generados por OpenSSL,
no son mensajes de error simulados.
"""

import argparse
import socket
import ssl

from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization

from core.pki import (
    CERT_DIR,
    generate_private_key,
    create_certificate
)

from core.server import create_server_context, HOST
from core.client import create_client_context


# =========================================================
# 1. CONFIGURACION GENERAL
# =========================================================

# Los certificados experimentales se almacenan por separado
# para no modificar nuestra infraestructura PKI original.
EXP_DIR = CERT_DIR / "experiments"

ROOT_CERT = CERT_DIR / "root_ca.pem"
INTERMEDIATE_CERT = CERT_DIR / "intermediate_ca.pem"
INTERMEDIATE_KEY = CERT_DIR / "intermediate_ca.key"

SERVER_CERT = CERT_DIR / "server.pem"
SERVER_KEY = CERT_DIR / "server.key"

# Tiempo maximo de espera de las conexiones.
TIMEOUT = 5


# =========================================================
# 2. MODELO DE UN ESCENARIO EXPERIMENTAL
# =========================================================

@dataclass(frozen=True)
class Scenario:
    """
    Representa la configuracion de un experimento.

    Cada escenario especifica los certificados que presenta
    el servidor, la CA en la que confia el cliente y el
    nombre que espera encontrar en el certificado.
    """

    id: str
    name: str
    description: str

    cert_file: Path
    key_file: Path
    ca_file: Path

    hostname: str

    # Resultado teorico esperado.
    expected_success: bool

    # Codigo de OpenSSL que esperamos observar.
    # None significa que no esperamos errores de validacion.
    expected_code: int | None


# =========================================================
# 3. FUNCIONES AUXILIARES
# =========================================================

def load_certificate(path):
    """Carga un certificado X.509 almacenado en formato PEM."""

    return x509.load_pem_x509_certificate(
        path.read_bytes()
    )


def load_private_key(path):
    """Carga una clave privada de nuestro laboratorio."""

    return serialization.load_pem_private_key(
        path.read_bytes(),
        password=None
    )


def certificate_to_pem(certificate):
    """Convierte un certificado X.509 al formato PEM."""

    return certificate.public_bytes(
        serialization.Encoding.PEM
    )


# =========================================================
# 4. GENERAR UN CERTIFICADO EXPIRADO
# =========================================================

def generate_expired_certificate():
    """
    Emite un certificado similar al certificado valido,
    conservando su identidad, clave publica y extensiones.

    La diferencia principal es que sus fechas de validez
    se encuentran en el pasado.
    """

    original = load_certificate(SERVER_CERT)

    issuer_cert = load_certificate(INTERMEDIATE_CERT)
    issuer_key = load_private_key(INTERMEDIATE_KEY)

    now = datetime.now(timezone.utc)

    # El certificado comenzo a ser valido hace dos minutos
    # y expiro hace un minuto.
    valid_from = now - timedelta(minutes=2)
    valid_until = now - timedelta(minutes=1)

    builder = (
        x509.CertificateBuilder()

        # Conservamos la identidad del servidor.
        .subject_name(original.subject)

        # Conservamos la CA intermedia como emisora.
        .issuer_name(issuer_cert.subject)

        # Utilizamos la misma clave publica del servidor.
        .public_key(original.public_key())

        # Cada certificado emitido tiene un nuevo serial.
        .serial_number(x509.random_serial_number())

        # Establecemos un periodo de validez ya terminado.
        .not_valid_before(valid_from)
        .not_valid_after(valid_until)
    )

    # Conservamos las extensiones del certificado original:
    # SAN, Key Usage, Basic Constraints, SKI, AKI, etc.
    for extension in original.extensions:

        builder = builder.add_extension(
            extension.value,
            critical=extension.critical
        )

    # Firmamos el nuevo certificado con la CA intermedia.
    # La firma es correcta, aunque el certificado haya expirado.
    expired_cert = builder.sign(
        private_key=issuer_key,
        algorithm=hashes.SHA256()
    )

    expired_path = EXP_DIR / "expired_server.pem"

    expired_path.write_bytes(
        certificate_to_pem(expired_cert)
    )

    return expired_path


# =========================================================
# 5. GENERAR UNA CA ALTERNATIVA
# =========================================================

def generate_alternative_ca():
    """
    Genera una segunda CA raiz independiente.

    Se utiliza para demostrar que una cadena correctamente
    firmada no es suficiente si el cliente no confia
    en la autoridad que la emitio.
    """

    alternative_key = generate_private_key()

    alternative_cert = create_certificate(
        common_name="TLS Lab Alternative Root CA",
        private_key=alternative_key,
        validity_days=3650,
        is_ca=True,
        path_length=1
    )

    alternative_path = EXP_DIR / "alternative_root.pem"

    alternative_path.write_bytes(
        certificate_to_pem(alternative_cert)
    )

    # No necesitamos guardar la clave privada alternativa.
    # Esta CA solamente se utilizara como ancla de confianza.

    return alternative_path


# =========================================================
# 6. PREPARAR LOS CINCO ESCENARIOS
# =========================================================

def prepare_scenarios():
    """
    Genera los certificados experimentales y construye
    las configuraciones de las cinco pruebas.
    """

    EXP_DIR.mkdir(parents=True, exist_ok=True)

    # Verificamos que exista la PKI de la fase anterior.
    required_files = [
        ROOT_CERT,
        INTERMEDIATE_CERT,
        INTERMEDIATE_KEY,
        SERVER_CERT,
        SERVER_KEY
    ]

    for path in required_files:

        if not path.exists():

            raise FileNotFoundError(
                f"No existe {path.name}. "
                "Ejecuta primero python -m core.pki"
            )

    # -----------------------------------------------------
    # Cadena completa para los experimentos.
    # -----------------------------------------------------

    full_chain = EXP_DIR / "full_chain.pem"

    # Incluimos intencionalmente la raiz en la cadena
    # presentada para distinguir con mayor claridad
    # el error de CA no confiable del de cadena incompleta.
    full_chain.write_bytes(
        SERVER_CERT.read_bytes()
        + INTERMEDIATE_CERT.read_bytes()
        + ROOT_CERT.read_bytes()
    )

    # -----------------------------------------------------
    # Cadena con certificado de servidor expirado.
    # -----------------------------------------------------

    expired_cert = generate_expired_certificate()

    expired_chain = EXP_DIR / "expired_chain.pem"

    expired_chain.write_bytes(
        expired_cert.read_bytes()
        + INTERMEDIATE_CERT.read_bytes()
        + ROOT_CERT.read_bytes()
    )

    # -----------------------------------------------------
    # Autoridad alternativa que no emitio nuestra cadena.
    # -----------------------------------------------------

    alternative_ca = generate_alternative_ca()

    # -----------------------------------------------------
    # Definicion de los escenarios.
    # -----------------------------------------------------

    scenarios = [

        # EXPERIMENTO 0: CASO BASE
        Scenario(
            id="valid",
            name="Conexion valida",
            description="Todas las condiciones son correctas.",
            cert_file=full_chain,
            key_file=SERVER_KEY,
            ca_file=ROOT_CERT,
            hostname="localhost",
            expected_success=True,
            expected_code=None
        ),

        # EXPERIMENTO 1: CERTIFICADO EXPIRADO
        Scenario(
            id="expired",
            name="Certificado expirado",
            description="El certificado ya no es vigente.",
            cert_file=expired_chain,
            key_file=SERVER_KEY,
            ca_file=ROOT_CERT,
            hostname="localhost",
            expected_success=False,
            expected_code=10
        ),

        # EXPERIMENTO 2: NOMBRE NO COINCIDENTE
        Scenario(
            id="hostname",
            name="Nombre no coincidente",
            description="El cliente espera otra identidad.",
            cert_file=full_chain,
            key_file=SERVER_KEY,
            ca_file=ROOT_CERT,
            hostname="otro.test",
            expected_success=False,
            expected_code=62
        ),

        # EXPERIMENTO 3: CADENA INCOMPLETA
        Scenario(
            id="incomplete",
            name="Cadena incompleta",
            description="El servidor omite la CA intermedia.",
            cert_file=SERVER_CERT,
            key_file=SERVER_KEY,
            ca_file=ROOT_CERT,
            hostname="localhost",
            expected_success=False,
            expected_code=20
        ),

        # EXPERIMENTO 4: CA NO CONFIABLE
        Scenario(
            id="untrusted",
            name="CA no confiable",
            description="El cliente confia en otra CA raiz.",
            cert_file=full_chain,
            key_file=SERVER_KEY,
            ca_file=alternative_ca,
            hostname="localhost",
            expected_success=False,
            expected_code=19
        )
    ]

    return scenarios


# =========================================================
# 7. SERVIDOR AUTOMATIZADO
# =========================================================

def serve_experiment(listener, context):
    """
    Atiende una conexion utilizando el contexto TLS
    correspondiente al escenario seleccionado.

    Esta funcion se ejecuta en un hilo independiente.
    """

    try:

        # Esperamos la conexion TCP del cliente.
        connection, address = listener.accept()

        with connection:

            connection.settimeout(TIMEOUT)

            # Intentamos completar el handshake TLS.
            with context.wrap_socket(
                connection,
                server_side=True
            ) as tls_connection:

                # Si la autenticacion funciona, realizamos
                # un pequeno intercambio de datos cifrados.
                data = tls_connection.recv(1)

                if data != b"1":
                    return "No se recibio el mensaje esperado."

                tls_connection.sendall(b"1")

                return None

    except OSError as error:

        # Incluye las alertas TLS recibidas cuando el
        # cliente rechaza el certificado del servidor.
        return str(error)


# =========================================================
# 8. EJECUTAR UN EXPERIMENTO REAL
# =========================================================

def run_experiment(scenario):
    """
    Ejecuta un escenario y devuelve un diccionario
    con los resultados reales de la conexion.

    Este diccionario sera utilizado posteriormente
    por nuestra interfaz grafica.
    """

    result = {

        "id": scenario.id,
        "name": scenario.name,
        "description": scenario.description,

        "hostname": scenario.hostname,
        "certificate_file": str(scenario.cert_file),
        "trusted_ca": str(scenario.ca_file),

        # Resultados esperados segun la teoria.
        "expected_success": scenario.expected_success,
        "expected_code": scenario.expected_code,

        # Resultados que obtendremos experimentalmente.
        "status": "error",
        "tcp_connected": False,
        "handshake_completed": False,
        "success": False,

        "tls_version": None,
        "cipher_suite": None,

        "verify_code": None,
        "verify_message": None,

        "client_error": None,
        "server_error": None,

        "matches_expected": False
    }

    # Reutilizamos las funciones de las fases anteriores.
    server_context = create_server_context(
        scenario.cert_file,
        scenario.key_file
    )

    client_context = create_client_context(
        scenario.ca_file
    )

    # Creamos un servidor TCP exclusivamente local.
    with socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM
    ) as listener:

        # Puerto 0: el sistema operativo asigna
        # automaticamente un puerto disponible.
        listener.bind((HOST, 0))

        listener.listen(1)
        listener.settimeout(TIMEOUT)

        port = listener.getsockname()[1]

        result["port"] = port

        # El servidor y el cliente deben poder ejecutarse
        # simultaneamente. Para ello utilizamos un hilo.
        with ThreadPoolExecutor(max_workers=1) as executor:

            server_future = executor.submit(
                serve_experiment,
                listener,
                server_context
            )

            try:

                # -----------------------------------------
                # Establecer conexion TCP.
                # -----------------------------------------

                with socket.create_connection(
                    (HOST, port),
                    timeout=TIMEOUT
                ) as connection:

                    result["tcp_connected"] = True

                    # -------------------------------------
                    # Handshake y validacion TLS REAL.
                    # -------------------------------------

                    with client_context.wrap_socket(
                        connection,
                        server_hostname=scenario.hostname
                    ) as tls_connection:

                        result["handshake_completed"] = True

                        result["tls_version"] = (
                            tls_connection.version()
                        )

                        result["cipher_suite"] = (
                            tls_connection.cipher()[0]
                        )

                        # Solamente enviamos datos despues
                        # de completar la autenticacion.
                        tls_connection.sendall(b"1")

                        response = tls_connection.recv(1)

                        if response != b"1":

                            raise OSError(
                                "Respuesta inesperada del servidor."
                            )

                        result["success"] = True
                        result["status"] = "accepted"

            except ssl.SSLCertVerificationError as error:

                # Error REAL generado durante la
                # validacion del certificado.
                result["status"] = "rejected"

                result["verify_code"] = error.verify_code

                result["verify_message"] = (
                    error.verify_message
                )

                result["client_error"] = str(error)

            except OSError as error:

                # Un problema de red o de otro tipo NO
                # debe confundirse con un rechazo
                # criptografico del certificado.
                result["status"] = "error"
                result["client_error"] = str(error)

            # Esperamos a que finalice el servidor y
            # recuperamos cualquier alerta que haya recibido.
            result["server_error"] = server_future.result()

    # =====================================================
    # COMPARACION ENTRE TEORIA Y RESULTADO EXPERIMENTAL
    # =====================================================

    if scenario.expected_success:

        result["matches_expected"] = (
            result["status"] == "accepted"
            and result["server_error"] is None
        )

    else:

        # No basta con que la conexion falle.
        # Debe fallar por la causa que estamos estudiando.
        result["matches_expected"] = (
            result["status"] == "rejected"
            and result["verify_code"] == scenario.expected_code
        )

    return result


# =========================================================
# 9. PRESENTAR LOS RESULTADOS EN TERMINAL
# =========================================================

def print_result(result):
    """Muestra el resultado detallado de un experimento."""

    print("\n" + "=" * 65)
    print(result["name"].upper())
    print("=" * 65)

    print(f"Descripcion: {result['description']}")
    print(f"Nombre esperado: {result['hostname']}")

    print(
        "Certificado presentado:",
        Path(result["certificate_file"]).name
    )

    print(
        "CA de confianza:",
        Path(result["trusted_ca"]).name
    )

    print(f"Puerto local: {result['port']}")

    print("\n--- RESULTADO REAL ---")

    print(
        "Conexion TCP:",
        "OK" if result["tcp_connected"] else "NO ESTABLECIDA"
    )

    print(
        "Handshake TLS:",
        "COMPLETADO"
        if result["handshake_completed"]
        else "NO COMPLETADO"
    )

    if result["status"] == "accepted":

        print("Conexion: ACEPTADA")
        print(f"Version: {result['tls_version']}")
        print(f"Cipher suite: {result['cipher_suite']}")
        print("Intercambio de datos: EXITOSO")

    elif result["status"] == "rejected":

        print("Conexion: RECHAZADA")
        print(f"Codigo OpenSSL: {result['verify_code']}")
        print(f"Mensaje: {result['verify_message']}")

    else:

        print("Conexion: ERROR DE EJECUCION")

    if result["client_error"]:

        print("\nError completo del cliente:")
        print(result["client_error"])

    if result["server_error"]:

        print("\nMensaje recibido por el servidor:")
        print(result["server_error"])

    print("\n--- COMPARACION CON LA TEORIA ---")

    print(
        "Resultado esperado:",
        "ACEPTADA" if result["expected_success"]
        else "RECHAZADA"
    )

    print(f"Codigo esperado: {result['expected_code']}")

    if result["matches_expected"]:
        print("[OK] El resultado coincide con la teoria.")
    else:
        print("[AVISO] El resultado no coincide con lo esperado.")


# =========================================================
# 10. EJECUCION DE LOS EXPERIMENTOS
# =========================================================

def main():

    # Permite ejecutar todos los escenarios o solamente uno.
    parser = argparse.ArgumentParser(
        description="Laboratorio de validacion TLS y PKI"
    )

    parser.add_argument(
        "scenario",
        nargs="?",
        default="all",
        choices=[
            "all",
            "valid",
            "expired",
            "hostname",
            "incomplete",
            "untrusted"
        ],
        help="Escenario que se desea ejecutar"
    )

    args = parser.parse_args()

    scenarios = prepare_scenarios()

    results = []

    for scenario in scenarios:

        if args.scenario != "all" and args.scenario != scenario.id:
            continue

        result = run_experiment(scenario)

        results.append(result)

        print_result(result)

    # Resumen general de los experimentos ejecutados.
    print("\n" + "=" * 65)
    print("RESUMEN GENERAL")
    print("=" * 65)

    for result in results:

        status = (
            "[OK]" if result["matches_expected"]
            else "[REVISAR]"
        )

        print(f"{status} {result['name']}")

    correct = sum(
        result["matches_expected"]
        for result in results
    )

    print(f"\nExperimentos correctos: {correct}/{len(results)}")

    return 0 if correct == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
