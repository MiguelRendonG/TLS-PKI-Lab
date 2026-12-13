"""Pruebas unitarias: no requieren certificados reales ni sockets."""
from dataclasses import dataclass
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from core.sandbox import (build_sandbox_scenarios, fault_names,
                          annotate_sandbox_payload)
from core.detective import choose_case, grade, evidence


@dataclass(frozen=True)
class ExampleScenario:
    """Doble de prueba con el contrato público de Scenario, no una PKI real."""
    id: str
    name: str
    description: str
    cert_file: Path
    key_file: Path
    ca_file: Path
    hostname: str
    expected_success: bool
    expected_code: int | None


class LogicTests(unittest.TestCase):
    def test_fault_masks(self):
        """Las cuatro condiciones representan 16 máscaras diferentes."""
        self.assertEqual(fault_names(0), [])
        self.assertEqual(len(fault_names(15)), 4)
        for mask in range(16):
            with self.subTest(mask=mask):
                self.assertEqual(len(fault_names(mask)), mask.bit_count())
        for invalid in (-1, 16, '1', None):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                fault_names(invalid)

    def test_sandbox_factory(self):
        """Comprueba la selección de archivos, identidad y política esperada."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            leaf = root / 'expired_server.pem'
            leaf.touch()  # Solo verifica existencia; no se interpreta como PEM.
            def make(id_, cert, ca='root.pem', host='localhost', code=None):
                return ExampleScenario(id_, id_, '', root / cert, root / 'server.key',
                                       root / ca, host, id_ == 'valid', code)
            base = [make('valid', 'full_chain.pem'),
                    make('expired', 'expired_chain.pem', code=10),
                    make('hostname', 'full_chain.pem', host='otro.test', code=62),
                    make('incomplete', 'server.pem', code=20),
                    make('untrusted', 'full_chain.pem', ca='alternative.pem', code=19)]
            scenarios = build_sandbox_scenarios(base)
            self.assertEqual(len(scenarios), 16)
            self.assertEqual(len({s.id for s in scenarios}), 16)
            for mask, s in enumerate(scenarios):
                with self.subTest(mask=mask):
                    self.assertEqual(s.id, f'sandbox_{mask:02d}')
                    self.assertEqual(s.expected_success, mask == 0)
                    self.assertEqual(s.expected_code, {1:10, 2:62, 4:20, 8:19}.get(mask))
                    cert = ('expired_server.pem' if mask & 1 else 'server.pem') if mask & 4 else ('expired_chain.pem' if mask & 1 else 'full_chain.pem')
                    self.assertEqual(s.cert_file, root / cert)
                    self.assertEqual(s.key_file, root / 'server.key')
                    self.assertEqual(s.ca_file, root / ('alternative.pem' if mask & 8 else 'root.pem'))
                    self.assertEqual(s.hostname, 'otro.test' if mask & 2 else 'localhost')
            self.assertEqual([s.id for s in base], ['valid','expired','hostname','incomplete','untrusted'])

    def test_multiple_fault_policy(self):
        """Un error de ejecución no equivale a un rechazo X.509 esperado."""
        for status, code, expected in [('rejected', 10, True), ('rejected', 62, True),
                                       ('rejected', None, False), ('error', None, False),
                                       ('accepted', None, False)]:
            with self.subTest(status=status, code=code):
                payload = {'result': {'id':'sandbox_03', 'status':status,
                                      'verify_code':code, 'verify_message':'original',
                                      'matches_expected':False, 'expected_code':None}}
                result = annotate_sandbox_payload(payload)['result']
                self.assertEqual(result['matches_expected'], expected)
                self.assertEqual(result['status'], status)
                self.assertEqual(result['verify_code'], code)
                self.assertEqual(result['verify_message'], 'original')
                self.assertEqual(result['source'], 'sandbox')
                self.assertEqual(result['configured_faults'], fault_names(3))

    def test_detective_candidates(self):
        """Inspecciona todos los conjuntos posibles, sin depender del azar."""
        for level, counts in [('basic', (1,)), ('advanced', (2,)), ('expert', (3,4))]:
            for previous in [None, *range(16)]:
                with self.subTest(level=level, previous=previous):
                    expected = [m for m in range(1,16) if m.bit_count() in counts and m != previous]
                    with patch('core.detective.choice', side_effect=lambda pool: pool[0]) as chooser:
                        self.assertEqual(choose_case(level, previous), expected[0])
                        chooser.assert_called_once_with(expected)

    def test_detective_grading(self):
        """Compara exhaustivamente las 16 hipótesis con las 16 máscaras."""
        for mask in range(16):
            for guess in range(16):
                with self.subTest(mask=mask, guess=guess):
                    self.assertEqual(grade(mask, guess), mask == guess)

    def test_detective_evidence(self):
        """La evidencia muestra datos, no el identificador ni el error reservado."""
        leaf = {'common_name':'localhost', 'subject':'CN=localhost',
                'issuer':'CN=Intermediate', 'fingerprint_sha256':'AA:BB',
                'validity':{'checked_at':'2026-12-13', 'not_before':'2026-12-01',
                            'not_after':'2027-12-01'}}
        anchor = {'common_name':'TLS Lab Root CA', 'fingerprint_sha256':'CC:DD'}
        payload = {'result':{'id':'sandbox_04', 'verify_code':20,
                             'verify_message':'MENSAJE_RESERVADO', 'tcp_connected':True,
                             'handshake_completed':False, 'success':False},
                   'analysis':{'chain_analysis':{'certificates':[leaf], 'trusted_ca':anchor,
                                                'signature_links':[]},
                               'hostname_analysis':{'expected_hostname':'localhost',
                                                    'certificate_dns_names':['localhost']}}}
        facts = evidence(payload)
        self.assertEqual(set(facts), {'Conexión','Certificado','Identidad','Cadena','Confianza'})
        self.assertIn('Certificados presentados: 1', facts['Cadena'])
        self.assertIn('No hay relaciones disponibles', facts['Cadena'])
        self.assertIn('localhost', facts['Identidad'])
        self.assertIn('CC:DD', facts['Confianza'])
        self.assertIn('2027-12-01', facts['Certificado'])
        combined = '\n'.join(facts.values())
        self.assertNotIn('MENSAJE_RESERVADO', combined)
        self.assertNotIn('sandbox_04', combined)
