"""Configuración del modo libre: combina condiciones de la PKI local.

No desactiva verificaciones TLS, no crea conexiones externas y no modifica
los certificados. Reutiliza las variantes preparadas al arrancar la app.
"""
from dataclasses import replace

# Cada bit representa una condición incorrecta. El orden es el mismo
# que el de los selectores de la interfaz (fecha, nombre, cadena, CA).
FAULTS = (
    (1, 'Certificado expirado'),
    (2, 'Nombre no coincidente'),
    (4, 'Cadena incompleta'),
    (8, 'CA no confiable'),
)
SINGLE_IDS = {1: 'expired', 2: 'hostname', 4: 'incomplete', 8: 'untrusted'}


def fault_names(mask):
    """Devuelve las condiciones configuradas, NO errores observados."""
    if not isinstance(mask, int) or not 0 <= mask <= 15:
        raise ValueError('La máscara debe estar entre 0 y 15.')
    return [name for bit, name in FAULTS if mask & bit]


def build_sandbox_scenarios(scenarios):
    """Crea 16 objetos Scenario sin regenerar la PKI de la sesión."""
    by_id = {s.id: s for s in scenarios}
    valid, expired = by_id['valid'], by_id['expired']
    incomplete, hostname = by_id['incomplete'], by_id['hostname']
    untrusted = by_id['untrusted']
    # Fase 4 ya genera este certificado individual, con la misma clave
    # privada de servidor. Se utiliza cuando faltan CA y hay expiración.
    expired_leaf = expired.cert_file.parent / 'expired_server.pem'
    if not expired_leaf.is_file():
        raise FileNotFoundError(f'No existe el certificado experimental: {expired_leaf}')
    custom = []
    for mask in range(16):
        names = fault_names(mask)
        if mask & 4:
            cert_file = expired_leaf if mask & 1 else incomplete.cert_file
        else:
            cert_file = expired.cert_file if mask & 1 else valid.cert_file
        # Un fallo individual conserva el código de referencia original.
        # Con varios fallos NO imponemos un orden a la validación OpenSSL.
        expected_code = by_id[SINGLE_IDS[mask]].expected_code if mask in SINGLE_IDS else None
        custom.append(replace(valid,
            id=f'sandbox_{mask:02d}',
            name=f'Sandbox {mask:02d} · {len(names)} fallo(s)',
            description='Condiciones configuradas: ' + (', '.join(names) if names else 'Todas correctas'),
            cert_file=cert_file,
            ca_file=untrusted.ca_file if mask & 8 else valid.ca_file,
            hostname=hostname.hostname if mask & 2 else valid.hostname,
            expected_success=mask == 0,
            expected_code=expected_code))
    return custom


def annotate_sandbox_payload(payload):
    """Adapta la comparación experimental, no la decisión real de TLS.

    experiments.py compara un único código esperado. En el modo libre,
    cuando hay varios fallos, el criterio es un rechazo X.509 real y no
    un código específico. No alteramos status, verify_code ni verify_message.
    """
    result = payload['result']
    mask = int(result['id'].split('_')[-1])
    names = fault_names(mask)
    result['source'] = 'sandbox'
    result['configured_faults'] = names
    if len(names) > 1:
        result['expected_policy'] = 'Rechazo X.509; código no predeterminado'
        result['matches_expected'] = (
            result['status'] == 'rejected' and result['verify_code'] is not None
        )
    elif names:
        result['expected_policy'] = f"Rechazo X.509 con código {result['expected_code']}"
    else:
        result['expected_policy'] = 'Conexión aceptada e intercambio de datos exitoso'
    return payload
