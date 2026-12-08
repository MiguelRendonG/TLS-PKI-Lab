#Importaciones y configuración
from pathlib import Path
from datetime import datetime, timedelta, timezone

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID


BASE_DIR = Path(__file__).resolve().parent.parent
CERT_DIR = BASE_DIR / "certificates"

KEY_SIZE = 2048

#Generar las claves RSA
def generate_private_key():
    return rsa.generate_private_key(
        public_exponent=65537,
        key_size=KEY_SIZE
    )
    
#Definir la identidad de cada entidad
def create_name(common_name):
    return x509.Name([
        x509.NameAttribute(
            NameOID.ORGANIZATION_NAME,
            "TLS PKI Lab"
        ),
        x509.NameAttribute(
            NameOID.COMMON_NAME,
            common_name
        )
    ])
    
#Construir y firmar certificados
def create_certificate(
    common_name,
    private_key,
    validity_days,
    is_ca=False,
    path_length=None,
    issuer_cert=None,
    issuer_key=None
):
    subject = create_name(common_name)

    if issuer_cert is None:
        issuer = subject
        issuer_key = private_key
    else:
        issuer = issuer_cert.subject

    now = datetime.now(timezone.utc)

    builder = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(private_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=5))
        .not_valid_after(now + timedelta(days=validity_days))
    )

    builder = builder.add_extension(
        x509.BasicConstraints(
            ca=is_ca,
            path_length=path_length
        ),
        critical=True
    )

    builder = builder.add_extension(
        x509.KeyUsage(
            digital_signature=not is_ca,
            content_commitment=False,
            key_encipherment=not is_ca,
            data_encipherment=False,
            key_agreement=False,
            key_cert_sign=is_ca,
            crl_sign=is_ca,
            encipher_only=False,
            decipher_only=False
        ),
        critical=True
    )

    builder = builder.add_extension(
        x509.SubjectKeyIdentifier.from_public_key(
            private_key.public_key()
        ),
        critical=False
    )

    builder = builder.add_extension(
        x509.AuthorityKeyIdentifier.from_issuer_public_key(
            issuer_key.public_key()
        ),
        critical=False
    )

    if not is_ca:
        builder = builder.add_extension(
            x509.SubjectAlternativeName([
                x509.DNSName(common_name)
            ]),
            critical=False
        )

        builder = builder.add_extension(
            x509.ExtendedKeyUsage([
                ExtendedKeyUsageOID.SERVER_AUTH
            ]),
            critical=False
        )

    return builder.sign(
        private_key=issuer_key,
        algorithm=hashes.SHA256()
    )
    
    #Guardar las claves y certificados
def save_private_key(private_key, filename):
    data = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    )

    (CERT_DIR / filename).write_bytes(data)


def save_certificate(certificate, filename):
    data = certificate.public_bytes(
        serialization.Encoding.PEM
    )

    (CERT_DIR / filename).write_bytes(data)
    
#Generar la infraestructura completa
def generate_pki():
    CERT_DIR.mkdir(parents=True, exist_ok=True)

    filenames = [
        "root_ca.key",
        "root_ca.pem",
        "intermediate_ca.key",
        "intermediate_ca.pem",
        "server.key",
        "server.pem",
        "server_chain.pem"
    ]

    if any((CERT_DIR / name).exists() for name in filenames):
        print("Ya existen archivos PKI. No se sobrescribiran.")
        return

    # 1. CA raiz
    root_key = generate_private_key()

    root_cert = create_certificate(
        common_name="TLS Lab Root CA",
        private_key=root_key,
        validity_days=3650,
        is_ca=True,
        path_length=1
    )

    save_private_key(root_key, "root_ca.key")
    save_certificate(root_cert, "root_ca.pem")

    print("[OK] CA raiz generada")

    # 2. CA intermedia
    intermediate_key = generate_private_key()

    intermediate_cert = create_certificate(
        common_name="TLS Lab Intermediate CA",
        private_key=intermediate_key,
        validity_days=1825,
        is_ca=True,
        path_length=0,
        issuer_cert=root_cert,
        issuer_key=root_key
    )

    save_private_key(
        intermediate_key,
        "intermediate_ca.key"
    )

    save_certificate(
        intermediate_cert,
        "intermediate_ca.pem"
    )

    print("[OK] CA intermedia generada")

    # 3. Servidor
    server_key = generate_private_key()

    server_cert = create_certificate(
        common_name="localhost",
        private_key=server_key,
        validity_days=365,
        issuer_cert=intermediate_cert,
        issuer_key=intermediate_key
    )

    save_private_key(server_key, "server.key")
    save_certificate(server_cert, "server.pem")

    print("[OK] Certificado del servidor generado")

    # 4. Cadena que presentara el servidor
    chain = (
        server_cert.public_bytes(serialization.Encoding.PEM)
        + intermediate_cert.public_bytes(serialization.Encoding.PEM)
    )

    (CERT_DIR / "server_chain.pem").write_bytes(chain)

    print("[OK] Cadena de certificados generada")
    print("\nInfraestructura PKI creada correctamente.")


if __name__ == "__main__":
    generate_pki()