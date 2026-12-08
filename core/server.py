
"""
Servidor TLS del laboratorio.

Este modulo permite recibir una conexion TCP,
establecer un canal seguro mediante TLS 1.3
y responder a un mensaje enviado por el cliente.
"""

import socket
import ssl

from core.pki import CERT_DIR


# =========================================================
# CONFIGURACION DEL SERVIDOR
# =========================================================

# Direccion de loopback: solo permite conexiones
# desde el mismo computador.
HOST = "127.0.0.1"

# Puerto TCP utilizado por nuestro laboratorio.
PORT = 8443

# Certificado del servidor seguido del certificado intermedio.
CERT_FILE = CERT_DIR / "server_chain.pem"

# Clave privada correspondiente al certificado del servidor.
KEY_FILE = CERT_DIR / "server.key"


# =========================================================
# CONFIGURACION DEL CONTEXTO TLS
# =========================================================

def create_server_context(cert_file=CERT_FILE, key_file=KEY_FILE):
    """
    Crea el contexto criptografico del servidor.

    El contexto contiene los certificados, la clave privada
    y las reglas que se utilizaran durante el handshake TLS.
    """

    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)

    # Restringimos el laboratorio a TLS 1.3.
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    context.maximum_version = ssl.TLSVersion.TLSv1_3

    # Cargamos el certificado del servidor, la CA intermedia
    # y la clave privada necesaria para autenticar al servidor.
    context.load_cert_chain(
        certfile=str(cert_file),
        keyfile=str(key_file)
    )

    return context


# =========================================================
# INICIO DEL SERVIDOR
# =========================================================

def start_server(port=PORT, cert_file=CERT_FILE, key_file=KEY_FILE):
    """
    Inicia el servidor y atiende una conexion.

    Por ahora el servidor finaliza despues de atender
    al cliente. Posteriormente automatizaremos este proceso
    desde el controlador de experimentos.
    """

    context = create_server_context(cert_file, key_file)

    # Creamos un socket IPv4 que utiliza TCP.
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_socket:

        # Asociamos el socket a la direccion y puerto elegidos.
        server_socket.bind((HOST, port))

        # Ponemos el socket en modo escucha.
        server_socket.listen(1)

        print("=" * 55)
        print("       TLS PKI LAB - SERVIDOR")
        print("=" * 55)
        print(f"[INFO] Direccion: {HOST}")
        print(f"[INFO] Puerto: {port}")
        print(f"[INFO] Certificado: {cert_file.name}")
        print("[INFO] Esperando conexion del cliente...")

        # accept() espera hasta que un cliente se conecte.
        connection, address = server_socket.accept()

        with connection:

            # Evita que una conexion quede bloqueada indefinidamente.
            connection.settimeout(10)

            print(f"\n[OK] Conexion TCP recibida desde {address}")

            try:

                print("[INFO] Iniciando handshake TLS...")

                # Transformamos la conexion TCP en una conexion TLS.
                # wrap_socket() realiza automaticamente el handshake.
                with context.wrap_socket(
                    connection,
                    server_side=True
                ) as tls_connection:

                    print("[OK] Handshake completado")
                    print(f"[OK] Version TLS: {tls_connection.version()}")
                    print(f"[OK] Cipher suite: {tls_connection.cipher()[0]}")

                    # Leemos una linea del canal seguro.
                    # El limite evita recibir mensajes excesivamente grandes.
                    with tls_connection.makefile("rb") as reader:
                        data = reader.readline(4096)

                    if not data:
                        print("[INFO] El cliente cerro la conexion.")
                        return

                    message = data.decode("utf-8").strip()

                    print(f"\n[RECIBIDO] {message}")

                    # Enviamos una respuesta al cliente.
                    # TLS cifra y autentica los datos automaticamente.
                    response = "Hola, cliente. Conexion TLS exitosa.\n"

                    tls_connection.sendall(
                        response.encode("utf-8")
                    )

                    print(f"[ENVIADO] {response.strip()}")

            except ssl.SSLError as error:

                # Esta excepcion sera importante para los experimentos
                # en los que el cliente rechace el certificado.
                print(f"\n[ERROR TLS] {error}")

            except OSError as error:

                print(f"\n[ERROR DE CONEXION] {error}")

        print("\n[INFO] Servidor finalizado.")


# =========================================================
# PUNTO DE ENTRADA DEL MODULO
# =========================================================

if __name__ == "__main__":
    start_server()
