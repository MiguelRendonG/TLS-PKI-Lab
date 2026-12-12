"""Casos educativos del laboratorio local. No modifica la PKI ni TLS."""
from random import choice
from core.sandbox import FAULTS, fault_names


def choose_case(level, previous=None):
    """Nivel básico: un fallo; avanzado: dos; experto: tres o cuatro."""
    levels = {'basic': (1,), 'advanced': (2,), 'expert': (3, 4)}
    allowed = levels[level]
    candidates = [mask for mask in range(1, 16)
                  if len(fault_names(mask)) in allowed and mask != previous]
    return choice(candidates)


def evidence(payload):
    """Evidencias extraídas del analizador, sin nombres de escenarios ni códigos.

    Una CA ausente no demuestra una firma incorrecta. Las fechas corresponden
    al instante del análisis, no a una actualización continua del certificado.
    """
    r, a = payload['result'], payload['analysis']
    chain = a['chain_analysis']
    certs = chain['certificates']
    leaf = certs[0]
    validity = leaf['validity']
    host = a['hostname_analysis']
    dates = (f"Fecha de comprobación: {validity['checked_at']}\n"
             f"Not Before: {validity['not_before']}\n"
             f"Not After: {validity['not_after']}\n"
             f"Titular: {leaf['subject']}\nEmisor: {leaf['issuer']}")
    identity = (f"Identidad solicitada: {host['expected_hostname']}\n"
                f"SAN DNS: {', '.join(host['certificate_dns_names']) or 'No disponible'}")
    path = [f"Certificados presentados: {len(certs)}"]
    path += [f"{i+1}. {c['common_name']} — emisor: {c['issuer']}" for i,c in enumerate(certs)]
    path += ['\nFirmas examinadas:']
    path += [f"{link['certificate']} → {link['issuer_candidate']}: "
             f"{'verificada' if link['verified'] else 'no verificada'}" for link in chain['signature_links']]
    if not chain['signature_links']:
        path.append('No hay relaciones disponibles para verificar.')
    anchor = chain['trusted_ca']
    trust = (f"CA configurada por el cliente: {anchor['common_name']}\n"
             f"Huella SHA-256: {anchor['fingerprint_sha256']}\n"
             f"Último certificado presentado: {certs[-1]['common_name']}\n"
             f"Huella SHA-256: {certs[-1]['fingerprint_sha256']}\n"
             "La raíz de la PKI original se llama TLS Lab Root CA. "
             "No es obligatorio que el servidor envíe la raíz en TLS.")
    connection = (f"TCP establecido: {'Sí' if r['tcp_connected'] else 'No'}\n"
                  f"Handshake completado: {'Sí' if r['handshake_completed'] else 'No'}\n"
                  f"Intercambio de datos: {'Sí' if r['success'] else 'No'}\n"
                  'El código y el mensaje de OpenSSL se reservan hasta resolver o revelar el caso.')
    return {'Conexión': connection, 'Certificado': dates, 'Identidad': identity,
            'Cadena': '\n'.join(path), 'Confianza': trust}


def grade(mask, guess):
    """Compara la hipótesis con la configuración, no con el primer error TLS."""
    fault_names(mask); fault_names(guess)
    return mask == guess
