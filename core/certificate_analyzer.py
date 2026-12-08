
"""
Analizador de certificados X.509.

Este modulo permite:

1. Leer certificados y cadenas en formato PEM.
2. Extraer sus propiedades criptograficas.
3. Analizar su periodo de validez.
4. Verificar las firmas digitales.
5. Examinar las relaciones entre certificados.
6. Comparar certificados.
7. Preparar informacion para la futura interfaz grafica.

IMPORTANTE:
Las comprobaciones de este modulo son diagnosticas.
La validacion TLS real sigue siendo responsabilidad
de OpenSSL, mediante el modulo experiments.py.
"""

import argparse
import json

from pathlib import Path
from datetime import datetime, timezone

from cryptography import x509
from cryptography.exceptions import (
    InvalidSignature,
    UnsupportedAlgorithm
)
from cryptography.hazmat.primitives import (
    hashes,
    serialization
)
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

from core.pki import CERT_DIR
from core.experiments import prepare_scenarios


# =========================================================
# 1. CARGA DE CERTIFICADOS
# =========================================================

def load_certificates(file_path):
    """
    Lee todos los certificados contenidos en un archivo PEM.

    Un archivo puede contener un unico certificado
    o varios certificados concatenados.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"No existe el archivo: {path}"
        )

    return x509.load_pem_x509_certificates(
        path.read_bytes()
    )


def get_common_name(name):
    """Extrae el Common Name de una identidad X.509."""

    attributes = name.get_attributes_for_oid(
        NameOID.COMMON_NAME
    )

    if attributes:
        return attributes[0].value

    return "Sin Common Name"


# =========================================================
# 2. FUNCIONES AUXILIARES
# =========================================================

def get_fingerprint(certificate):
    """
    Calcula la huella digital SHA-256 del certificado.

    La huella identifica el contenido del certificado
    completo, no solamente su clave publica.
    """

    fingerprint = certificate.fingerprint(
        hashes.SHA256()
    )

    return fingerprint.hex(":").upper()


def get_extension(certificate, extension_type):
    """
    Busca una extension concreta del certificado.

    Retorna None si dicha extension no esta presente.
    """

    try:
        return certificate.extensions.get_extension_for_class(
            extension_type
        ).value

    except x509.ExtensionNotFound:
        return None


# =========================================================
# 3. ANALISIS TEMPORAL
# =========================================================

def analyze_validity(certificate, now=None):
    """
    Compara la fecha actual con el periodo de validez.

    Posibles estados:

    valid: certificado vigente.
    expired: certificado expirado.
    not_yet_valid: certificado todavia no vigente.
    """

    if now is None:
        now = datetime.now(timezone.utc)

    start = certificate.not_valid_before_utc
    end = certificate.not_valid_after_utc

    if now < start:
        status = "not_yet_valid"

    elif now > end:
        status = "expired"

    else:
        status = "valid"

    remaining = end - now

    return {
        "not_before": start.isoformat(),
        "not_after": end.isoformat(),
        "checked_at": now.isoformat(),
        "status": status,
        "is_valid": status == "valid",

        # Puede ser negativo si el certificado expiro.
        "remaining_seconds": int(
            remaining.total_seconds()
        ),

        "remaining_days": round(
            remaining.total_seconds() / 86400,
            4
        ),

        "total_validity_days": round(
            (end - start).total_seconds() / 86400,
            4
        )
    }


# =========================================================
# 4. ANALISIS DE LA CLAVE PUBLICA
# =========================================================

def analyze_public_key(certificate):
    """
    Extrae las propiedades de la clave publica.

    Nuestra PKI utiliza RSA, por lo que podemos mostrar
    su modulo n y su exponente publico e.
    """

    public_key = certificate.public_key()

    result = {
        "algorithm": type(public_key).__name__,

        # Representacion PEM de la clave PUBLICA.
        "pem": public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        ).decode("ascii")
    }

    if isinstance(public_key, rsa.RSAPublicKey):

        numbers = public_key.public_numbers()

        result.update({
            "algorithm": "RSA",
            "key_size": public_key.key_size,

            # n = p * q, modulo publico de RSA.
            "modulus_hex": format(numbers.n, "X"),

            # Exponente publico, normalmente 65537.
            "public_exponent": numbers.e
        })

    return result


# =========================================================
# 5. ANALISIS DE LA FIRMA DIGITAL
# =========================================================

def analyze_signature(certificate):
    """
    Extrae la firma digital almacenada en el certificado.

    Leer una firma no significa haberla verificado.
    La comprobacion se realiza en otra funcion.
    """

    hash_algorithm = certificate.signature_hash_algorithm

    return {
        "algorithm_oid":
            certificate.signature_algorithm_oid.dotted_string,

        "hash_algorithm":
            hash_algorithm.name if hash_algorithm else None,

        "signature_hex":
            certificate.signature.hex().upper(),

        "signature_size_bytes":
            len(certificate.signature)
    }


# =========================================================
# 6. ANALISIS DE EXTENSIONES X.509
# =========================================================

def analyze_extensions(certificate):
    """
    Extrae las extensiones mas importantes de nuestra PKI.

    Tambien conserva una lista general de todas las
    extensiones presentes en el certificado.
    """

    basic = get_extension(
        certificate,
        x509.BasicConstraints
    )

    usage = get_extension(
        certificate,
        x509.KeyUsage
    )

    eku = get_extension(
        certificate,
        x509.ExtendedKeyUsage
    )

    san = get_extension(
        certificate,
        x509.SubjectAlternativeName
    )

    ski = get_extension(
        certificate,
        x509.SubjectKeyIdentifier
    )

    aki = get_extension(
        certificate,
        x509.AuthorityKeyIdentifier
    )

    result = {
        "basic_constraints": None,
        "key_usage": None,
        "extended_key_usage": [],
        "san_dns": [],
        "san_ip": [],
        "subject_key_identifier": None,
        "authority_key_identifier": None,
        "all_extensions": []
    }

    # Indica si el certificado puede actuar como CA.
    if basic is not None:

        result["basic_constraints"] = {
            "is_ca": basic.ca,
            "path_length": basic.path_length
        }

    # Indica para que operaciones se permite usar la clave.
    if usage is not None:

        result["key_usage"] = {
            "digital_signature": usage.digital_signature,
            "content_commitment": usage.content_commitment,
            "key_encipherment": usage.key_encipherment,
            "data_encipherment": usage.data_encipherment,
            "key_agreement": usage.key_agreement,
            "key_cert_sign": usage.key_cert_sign,
            "crl_sign": usage.crl_sign
        }

    # Propositos adicionales, como autenticacion TLS.
    if eku is not None:

        result["extended_key_usage"] = [
            oid.dotted_string
            for oid in eku
        ]

    # Identidades DNS e IP acreditadas por el certificado.
    if san is not None:

        result["san_dns"] = san.get_values_for_type(
            x509.DNSName
        )

        result["san_ip"] = [
            str(address)
            for address in san.get_values_for_type(
                x509.IPAddress
            )
        ]

    # Identificador de la clave publica del titular.
    if ski is not None:

        result["subject_key_identifier"] = (
            ski.digest.hex(":").upper()
        )

    # Identificador de la clave de la autoridad emisora.
    if aki is not None and aki.key_identifier is not None:

        result["authority_key_identifier"] = (
            aki.key_identifier.hex(":").upper()
        )

    # Conservamos todas las extensiones, incluso aquellas
    # que no analizamos individualmente.
    for extension in certificate.extensions:

        result["all_extensions"].append({
            "name": type(extension.value).__name__,
            "oid": extension.oid.dotted_string,
            "critical": extension.critical,
            "value": str(extension.value)
        })

    return result


# =========================================================
# 7. VERIFICACION DE FIRMAS DIGITALES
# =========================================================

def verify_signature(certificate, issuer_certificate):
    """
    Comprueba que el certificado fue emitido directamente
    por la autoridad indicada.

    Se comprueba el nombre del emisor y la firma digital.

    NO comprueba por si sola toda la politica X.509,
    la confianza, la vigencia ni el hostname.
    """

    result = {
        "certificate": get_common_name(
            certificate.subject
        ),

        "issuer_candidate": get_common_name(
            issuer_certificate.subject
        ),

        "issuer_name_matches":
            certificate.issuer == issuer_certificate.subject,

        "verified": False,
        "error": None
    }

    try:

        # Utiliza la clave publica del emisor para verificar
        # la firma incluida en el certificado.
        certificate.verify_directly_issued_by(
            issuer_certificate
        )

        result["verified"] = True

    except InvalidSignature:

        result["error"] = "Firma digital incorrecta."

    except (ValueError, TypeError, UnsupportedAlgorithm) as error:

        result["error"] = str(error)

    return result


# =========================================================
# 8. ANALISIS COMPLETO DE UN CERTIFICADO
# =========================================================

def analyze_certificate(certificate, now=None):
    """
    Reune toda la informacion de un certificado en
    un diccionario que puede utilizar la interfaz grafica.
    """

    extensions = analyze_extensions(certificate)

    basic = extensions["basic_constraints"]

    is_ca = basic["is_ca"] if basic else False

    # Comparamos el nombre del titular y del emisor.
    # Esto no demuestra por si solo que sea autofirmado.
    self_issued = certificate.subject == certificate.issuer

    self_signed = False

    if self_issued:

        self_signed = verify_signature(
            certificate,
            certificate
        )["verified"]

    return {
        "common_name": get_common_name(
            certificate.subject
        ),

        "subject": certificate.subject.rfc4514_string(),

        "issuer": certificate.issuer.rfc4514_string(),

        "serial_number": str(
            certificate.serial_number
        ),

        "serial_number_hex": format(
            certificate.serial_number,
            "X"
        ),

        "version": certificate.version.name,

        "is_ca": is_ca,
        "self_issued": self_issued,
        "self_signed": self_signed,

        "validity": analyze_validity(certificate, now),

        "public_key": analyze_public_key(certificate),

        "signature": analyze_signature(certificate),

        "fingerprint_sha256": get_fingerprint(
            certificate
        ),

        "extensions": extensions,

        "pem": certificate.public_bytes(
            serialization.Encoding.PEM
        ).decode("ascii")
    }


# =========================================================
# 9. ANALISIS DE LA CADENA DE CERTIFICADOS
# =========================================================

def analyze_chain(chain_file, trusted_ca_file):
    """
    Analiza la cadena configurada en nuestro servidor.

    Comprueba las firmas entre certificados consecutivos
    y si la ruta examinada llega a la CA de confianza.

    No implementa un constructor general de rutas X.509.
    Utiliza el orden conocido de nuestra PKI experimental.
    """

    certificates = load_certificates(chain_file)

    trusted_ca = load_certificates(trusted_ca_file)[0]

    now = datetime.now(timezone.utc)

    certificate_details = [
        analyze_certificate(cert, now)
        for cert in certificates
    ]

    links = []

    # Nuestros archivos tienen este orden:
    # Servidor -> Intermedia -> Raiz, si esta incluida.
    for index in range(len(certificates) - 1):

        verification = verify_signature(
            certificates[index],
            certificates[index + 1]
        )

        links.append(verification)

    last_certificate = certificates[-1]

    # Determinamos si el ultimo certificado presentado
    # es exactamente la CA de confianza del cliente.
    anchor_matches = (
        get_fingerprint(last_certificate)
        == get_fingerprint(trusted_ca)
    )

    # En TLS normalmente la raiz no se envia.
    # Si no esta incluida, intentamos comprobar si
    # el ultimo certificado fue firmado por la CA confiable.
    if not anchor_matches:

        if last_certificate.issuer == trusted_ca.subject:

            verification = verify_signature(
                last_certificate,
                trusted_ca
            )

            links.append(verification)

            anchor_matches = verification["verified"]

    # Todas las relaciones examinadas deben ser correctas.
    links_verified = all(
        link["verified"]
        for link in links
    )

    reaches_trust_anchor = (
        links_verified and anchor_matches
    )

    return {
        "chain_file": str(chain_file),

        "certificate_count": len(certificates),

        "certificates": certificate_details,

        "signature_links": links,

        "all_examined_links_verified": links_verified,

        "trusted_ca": analyze_certificate(
            trusted_ca,
            now
        ),

        "reaches_trust_anchor": reaches_trust_anchor
    }


# =========================================================
# 10. COMPROBACION DE LA IDENTIDAD DEL SERVIDOR
# =========================================================

def analyze_hostname(certificate, expected_hostname):
    """
    Compara el nombre esperado con los SAN DNS.

    Para nuestro laboratorio usamos nombres DNS exactos.
    Esta funcion no sustituye la comprobacion general
    de nombres, IP y comodines realizada por OpenSSL.
    """

    extensions = analyze_extensions(certificate)

    names = extensions["san_dns"]

    matches = any(
        name.casefold() == expected_hostname.casefold()
        for name in names
    )

    return {
        "expected_hostname": expected_hostname,
        "certificate_dns_names": names,
        "matches": matches
    }


# =========================================================
# 11. ANALISIS DE UN ESCENARIO EXPERIMENTAL
# =========================================================

def analyze_scenario(scenario):
    """
    Recibe un escenario de experiments.py y analiza
    los certificados que participan en el experimento.
    """

    chain = analyze_chain(
        scenario.cert_file,
        scenario.ca_file
    )

    server_certificate = load_certificates(
        scenario.cert_file
    )[0]

    hostname = analyze_hostname(
        server_certificate,
        scenario.hostname
    )

    return {
        "id": scenario.id,
        "name": scenario.name,
        "description": scenario.description,

        "hostname_analysis": hostname,

        "chain_analysis": chain,

        "expected_tls_success": scenario.expected_success,
        "expected_tls_error": scenario.expected_code
    }


# =========================================================
# 12. COMPARACION ENTRE DOS CERTIFICADOS
# =========================================================

def compare_certificates(first_file, second_file):
    """
    Compara el contenido de dos certificados.

    Es especialmente util para demostrar que el
    certificado expirado conserva la identidad y la
    clave publica del certificado original.
    """

    now = datetime.now(timezone.utc)

    first = analyze_certificate(
        load_certificates(first_file)[0],
        now
    )

    second = analyze_certificate(
        load_certificates(second_file)[0],
        now
    )

    fields = {
        "subject": (
            first["subject"],
            second["subject"]
        ),

        "issuer": (
            first["issuer"],
            second["issuer"]
        ),

        "public_key": (
            first["public_key"],
            second["public_key"]
        ),

        "serial_number": (
            first["serial_number"],
            second["serial_number"]
        ),

        "not_before": (
            first["validity"]["not_before"],
            second["validity"]["not_before"]
        ),

        "not_after": (
            first["validity"]["not_after"],
            second["validity"]["not_after"]
        ),

        "extensions": (
            first["extensions"],
            second["extensions"]
        ),

        "signature": (
            first["signature"],
            second["signature"]
        ),

        "fingerprint_sha256": (
            first["fingerprint_sha256"],
            second["fingerprint_sha256"]
        )
    }

    comparison = []

    for field, values in fields.items():

        first_value, second_value = values

        comparison.append({
            "field": field,
            "same": first_value == second_value,
            "first_value": first_value,
            "second_value": second_value
        })

    return {
        "first_file": str(first_file),
        "second_file": str(second_file),
        "comparison": comparison
    }


# =========================================================
# 13. PRESENTACION DE RESULTADOS
# =========================================================

def print_analysis(result):
    """Muestra un resumen legible en la terminal."""

    chain = result["chain_analysis"]

    print("\n" + "=" * 65)
    print(result["name"].upper())
    print("=" * 65)

    print(
        "Archivo presentado:",
        Path(chain["chain_file"]).name
    )

    print(
        "Certificados incluidos:",
        chain["certificate_count"]
    )

    for index, cert in enumerate(chain["certificates"]):

        print(f"\n--- CERTIFICADO {index + 1} ---")

        print("Nombre:", cert["common_name"])
        print("Emisor:", cert["issuer"])
        print("Version:", cert["version"])
        print("Es una CA:", cert["is_ca"])

        print(
            "Clave publica:",
            cert["public_key"]["algorithm"],
            cert["public_key"].get("key_size", ""),
            "bits"
        )

        print(
            "Hash de la firma:",
            cert["signature"]["hash_algorithm"]
        )

        print(
            "Valido desde:",
            cert["validity"]["not_before"]
        )

        print(
            "Valido hasta:",
            cert["validity"]["not_after"]
        )

        print(
            "Estado temporal:",
            cert["validity"]["status"]
        )

        print(
            "SAN DNS:",
            cert["extensions"]["san_dns"]
        )

        print(
            "Huella SHA-256:",
            cert["fingerprint_sha256"]
        )

    print("\n--- RELACIONES CRIPTOGRAFICAS ---")

    for link in chain["signature_links"]:

        status = "OK" if link["verified"] else "ERROR"

        print(
            f"[{status}] {link['certificate']}"
            f" -> {link['issuer_candidate']}"
        )

    if not chain["signature_links"]:

        print("No hay relaciones de firma disponibles.")

    print("\n--- DIAGNOSTICO ---")

    print(
        "Nombre esperado:",
        result["hostname_analysis"]["expected_hostname"]
    )

    print(
        "Nombre coincide:",
        result["hostname_analysis"]["matches"]
    )

    print(
        "CA de confianza:",
        chain["trusted_ca"]["common_name"]
    )

    print(
        "Ruta examinada llega a la CA confiable:",
        chain["reaches_trust_anchor"]
    )

    print(
        "Resultado TLS esperado:",
        "ACEPTADA" if result["expected_tls_success"]
        else "RECHAZADA"
    )


def print_comparison(result):
    """Presenta las diferencias entre dos certificados."""

    print("\n" + "=" * 65)
    print("COMPARACION DE CERTIFICADOS")
    print("=" * 65)

    print("Original:", Path(result["first_file"]).name)
    print("Comparado:", Path(result["second_file"]).name)

    for item in result["comparison"]:

        status = "IGUAL" if item["same"] else "DIFERENTE"

        print(f"[{status}] {item['field']}")


# =========================================================
# 14. PUNTO DE ENTRADA
# =========================================================

def main():

    parser = argparse.ArgumentParser(
        description="Analizador de certificados TLS y PKI"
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
            "untrusted",
            "compare"
        ],
        help="Escenario que se desea analizar"
    )

    # Permite obtener todos los datos estructurados,
    # incluyendo claves publicas, firmas y extensiones.
    parser.add_argument(
        "--json",
        action="store_true",
        help="Mostrar el resultado completo en formato JSON"
    )

    args = parser.parse_args()

    scenarios = prepare_scenarios()

    if args.scenario == "compare":

        result = compare_certificates(
            CERT_DIR / "server.pem",
            CERT_DIR / "experiments" / "expired_server.pem"
        )

        if args.json:

            print(json.dumps(
                result,
                indent=4,
                ensure_ascii=False
            ))

        else:

            print_comparison(result)

        return

    results = []

    for scenario in scenarios:

        if args.scenario not in ("all", scenario.id):
            continue

        result = analyze_scenario(scenario)

        results.append(result)

        if not args.json:
            print_analysis(result)

    if args.json:

        print(json.dumps(
            results,
            indent=4,
            ensure_ascii=False
        ))


if __name__ == "__main__":
    main()
