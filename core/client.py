
"""
Cliente TLS del laboratorio.

Este modulo establece una conexion con el servidor,
valida su certificado y envia un mensaje utilizando
un canal seguro mediante TLS 1.3.
"""

import socket
import ssl

from core.pki import CERT_DIR
from core.server import HOST, PORT


# =========================================================
# CONFIGURACION DEL CLIENTE
# =========================================================

# Identidad que esperamos encontrar en el certificado.
SERVER_NAME = "localhost"

# Autoridad certificadora en la que confiara el cliente.
CA_FILE = CERT_DIR / "root_ca.pem"


# =========================================================
# CONFIGURACION DEL CONTEXTO TLS
# =========================================================

def create_client_context(ca_file=CA_FILE):
    """
    Crea el contexto criptografico del cliente.

    El cliente confiara exclusivamente en la CA
    proporcionada para nuestro laboratorio.
    """

    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)

    # Utilizamos exclusivamente TLS 1.3.
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    context.maximum_version = ssl.TLSVersion.TLSv1_3

    # Exigimos un certificado valido del servidor.
    context.verify_mode = ssl.CERT_REQUIRED

    # Exigimos que el nombre solicitado coincida
    # con la identidad acreditada por el certificado.
    context.check_hostname = True

    # Cargamos nuestra CA raiz como ancla de confianza.
    # No modificamos el almacen de certificados de Windows.
    context.load_verify_locations(
        cafile=str(ca_file)
    )

    return context


# =========================================================
# CONEXION CON EL SERVIDOR
# =========================================================

def connect_to_server(
    port=PORT,
    server_name=SERVER_NAME,
    ca_file=CA_FILE
):
    """
    Establece una conexion TLS y valida al servidor.

    Retorna True si la conexion y el intercambio
    de mensajes funcionan correctamente.

    Retorna False si ocurre algun error.
    """

    print("=" * 55)
    print("       TLS PKI LAB - CLIENTE")
    print("=" * 55)

    print(f"[INFO] Direccion: {HOST}")
    print(f"[INFO] Puerto: {port}")
    print(f"[INFO] Nombre esperado: {server_name}")
    print(f"[INFO] CA de confianza: {ca_file.name}")

    try:

        context = create_client_context(ca_file)

        # Primero establecemos una conexion TCP.
        with socket.create_connection(
            (HOST, port),
            timeout=10
        ) as connection:

            print("\n[OK] Conexion TCP establecida")
            print("[INFO] Iniciando handshake TLS...")

            # Durante el handshake, OpenSSL valida
            # automaticamente el certificado del servidor.
            with context.wrap_socket(
                connection,
                server_hostname=server_name
            ) as tls_connection:

                print("[OK] Handshake TLS completado")
                print("[OK] Certificado validado correctamente")

                # Obtenemos informacion criptografica
                # de la conexion que acabamos de establecer.
                print(f"[OK] Version TLS: {tls_connection.version()}")
                print(f"[OK] Cipher suite: {tls_connection.cipher()[0]}")

                # Obtenemos el certificado verificado del servidor.
                certificate = tls_connection.getpeercert()

                print("\n--- CERTIFICADO DEL SERVIDOR ---")

                print(f"Titular: {certificate.get('subject')}")
                print(f"Emisor: {certificate.get('issuer')}")
                print(f"Valido desde: {certificate.get('notBefore')}")
                print(f"Valido hasta: {certificate.get('notAfter')}")
                print(f"SAN: {certificate.get('subjectAltName')}")

                # Enviamos datos de aplicacion solamente
                # despues de validar correctamente al servidor.
                message = "Hola, servidor. Soy el cliente TLS.\n"

                tls_connection.sendall(
                    message.encode("utf-8")
                )

                print(f"\n[ENVIADO] {message.strip()}")

                # Leemos la respuesta del servidor.
                with tls_connection.makefile("rb") as reader:
                    data = reader.readline(4096)

                if not data:
                    print("[ERROR] El servidor no envio una respuesta.")
                    return False

                response = data.decode("utf-8").strip()

                print(f"[RECIBIDO] {response}")

                print("\n[RESULTADO] Conexion exitosa.")

                return True

    # =====================================================
    # GESTION DE ERRORES DE VALIDACION
    # =====================================================

    except ssl.SSLCertVerificationError as error:

        # Error especifico producido cuando falla
        # la validacion del certificado del servidor.

        print("\n[RESULTADO] Conexion rechazada.")
        print("[ERROR] Fallo de validacion del certificado")

        # Estos datos provienen realmente de OpenSSL.
        print(f"Codigo de validacion: {error.verify_code}")
        print(f"Mensaje de validacion: {error.verify_message}")
        print(f"Error completo: {error}")

        return False

    except ssl.SSLError as error:

        # Otros errores relacionados con el protocolo TLS.
        print(f"\n[ERROR TLS] {error}")

        return False

    except ConnectionRefusedError:

        # Normalmente ocurre si el servidor no esta ejecutandose.
        print("\n[ERROR] No se pudo conectar con el servidor.")

        return False

    except OSError as error:

        # Otros problemas de red o archivos.
        print(f"\n[ERROR DEL SISTEMA] {error}")

        return False


# =========================================================
# PUNTO DE ENTRADA DEL MODULO
# =========================================================

if __name__ == "__main__":
    raise SystemExit(0 if connect_to_server() else 1)
