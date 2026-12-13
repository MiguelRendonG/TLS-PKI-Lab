"""Pruebas de integración: usa los módulos reales del proyecto, sin GUI.

Ejecutar mediante tests/run_tests.py para generar una PKI independiente.
"""
from datetime import datetime, timezone
import os
from pathlib import Path
import ssl
import unittest


class TLSLabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Protección: nunca generar certificados en el repositorio original.
        root = Path(__file__).resolve().parents[1]
        if os.environ.get('TLS_PKI_TEST_ROOT') != str(root):
            raise RuntimeError('Ejecuta tests/run_tests.py para aislar la PKI.')
        from cryptography import x509
        from core import pki, experiments, certificate_analyzer, client, server
        from core.sandbox import build_sandbox_scenarios, annotate_sandbox_payload
        from core.detective import evidence
        if Path(pki.CERT_DIR).resolve() != root / 'certificates':
            raise RuntimeError('CERT_DIR no apunta a la carpeta temporal esperada.')
        if server.HOST != '127.0.0.1':
            raise RuntimeError('Las pruebas deben utilizar únicamente el servidor local.')
        if Path(pki.CERT_DIR).exists():
            raise RuntimeError('Se esperaba una PKI temporal nueva.')
        cls.x509 = x509
        cls.pki = pki
        cls.client = client
        cls.experiments = experiments
        cls.analyzer = certificate_analyzer
        cls.annotate = staticmethod(annotate_sandbox_payload)
        cls.evidence = staticmethod(evidence)
        pki.generate_pki()
        cls.base = {s.id:s for s in experiments.prepare_scenarios()}
        cls.custom = build_sandbox_scenarios(list(cls.base.values()))
        cls.cache = {}

    def payload(self, scenario):
        """Una conexión real por escenario; reutilizamos sus datos al analizarlos."""
        if scenario.id not in self.cache:
            result = self.experiments.run_experiment(scenario)
            analysis = self.analyzer.analyze_scenario(scenario)
            payload = {'result':result, 'analysis':analysis}
            if scenario.id.startswith('sandbox_'):
                payload = self.annotate(payload)
            self.cache[scenario.id] = payload
        return self.cache[scenario.id]

    def assert_accepted(self, result):
        self.assertEqual(result['status'], 'accepted', result)
        self.assertTrue(result['tcp_connected'])
        self.assertTrue(result['handshake_completed'])
        self.assertTrue(result['success'])
        self.assertEqual(result['tls_version'], 'TLSv1.3')
        self.assertTrue(result['cipher_suite'])
        self.assertIsNone(result['verify_code'])
        self.assertTrue(result['matches_expected'])

    def assert_rejected(self, result, expected_code=None):
        self.assertEqual(result['status'], 'rejected', result)
        self.assertTrue(result['tcp_connected'])
        self.assertFalse(result['handshake_completed'])
        self.assertFalse(result['success'])
        self.assertIsInstance(result['verify_code'], int)
        self.assertGreater(result['verify_code'], 0)
        self.assertTrue(result['verify_message'])
        if expected_code is not None:
            self.assertEqual(result['verify_code'], expected_code, result)
        self.assertTrue(result['matches_expected'], result)

    def test_pki_signatures_and_constraints(self):
        """Comprueba firmas X.509 con cryptography, no con textos del analizador."""
        x509 = self.x509
        directory = Path(self.pki.CERT_DIR)
        root, intermediate, leaf = [x509.load_pem_x509_certificate((directory / name).read_bytes())
                                    for name in ('root_ca.pem','intermediate_ca.pem','server.pem')]
        root.verify_directly_issued_by(root)
        intermediate.verify_directly_issued_by(root)
        leaf.verify_directly_issued_by(intermediate)
        for cert, is_ca in [(root, True), (intermediate, True), (leaf, False)]:
            with self.subTest(subject=cert.subject.rfc4514_string()):
                constraints = cert.extensions.get_extension_for_class(x509.BasicConstraints).value
                self.assertEqual(constraints.ca, is_ca)
                now = datetime.now(timezone.utc)
                self.assertLessEqual(cert.not_valid_before_utc, now)
                self.assertGreater(cert.not_valid_after_utc, now)
        san = leaf.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
        self.assertIn('localhost', san.get_values_for_type(x509.DNSName))
        from cryptography.x509.oid import ExtendedKeyUsageOID
        eku = leaf.extensions.get_extension_for_class(x509.ExtendedKeyUsage).value
        self.assertIn(ExtendedKeyUsageOID.SERVER_AUTH, eku)
        from cryptography.hazmat.primitives import serialization
        for name, cert in [('root_ca',root),('intermediate_ca',intermediate),('server',leaf)]:
            key = serialization.load_pem_private_key((directory / (name+'.key')).read_bytes(), password=None)
            self.assertEqual(key.public_key().public_numbers(), cert.public_key().public_numbers())
        expired = x509.load_pem_x509_certificate((directory / 'experiments' / 'expired_server.pem').read_bytes())
        expired.verify_directly_issued_by(intermediate)
        self.assertLess(expired.not_valid_after_utc, datetime.now(timezone.utc))
        self.assertEqual(expired.public_key().public_numbers(), leaf.public_key().public_numbers())

    def test_client_policy(self):
        """La autenticación del servidor permanece obligatoria."""
        context = self.client.create_client_context(self.base['valid'].ca_file)
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(context.check_hostname)
        self.assertEqual(context.minimum_version, ssl.TLSVersion.TLSv1_3)
        self.assertEqual(context.maximum_version, ssl.TLSVersion.TLSv1_3)

    def test_original_scenarios(self):
        """Los cinco requisitos principales: códigos independientes del Scenario."""
        expected = {'valid':None, 'expired':10, 'hostname':62, 'incomplete':20, 'untrusted':19}
        self.assertEqual(set(self.base), set(expected))
        for name, code in expected.items():
            with self.subTest(scenario=name):
                scenario = self.base[name]
                self.assertEqual(scenario.expected_code, code)
                self.assertEqual(scenario.expected_success, code is None)
                result = self.payload(scenario)['result']
                if code is None:
                    self.assert_accepted(result)
                else:
                    self.assert_rejected(result, code)

    def test_sandbox_all_configurations(self):
        """Una conexión aceptada, cuatro fallos simples y once combinados."""
        self.assertEqual(len(self.custom), 16)
        for mask, scenario in enumerate(self.custom):
            with self.subTest(mask=mask):
                self.assertEqual(scenario.id, f'sandbox_{mask:02d}')
                result = self.payload(scenario)['result']
                if mask == 0:
                    self.assert_accepted(result)
                else:
                    # No imponemos prioridad de errores si hay varios fallos.
                    self.assert_rejected(result, {1:10,2:62,4:20,8:19}.get(mask))

    def test_analyzer_against_configuration(self):
        """Distingue firmas, vigencia, identidad y ruta: no son lo mismo."""
        for mask, scenario in enumerate(self.custom):
            with self.subTest(mask=mask):
                a = self.payload(scenario)['analysis']
                chain = a['chain_analysis']
                leaf = chain['certificates'][0]
                self.assertEqual(leaf['validity']['status'], 'expired' if mask & 1 else 'valid')
                self.assertEqual(a['hostname_analysis']['matches'], not bool(mask & 2))
                self.assertEqual(chain['certificate_count'], 1 if mask & 4 else 3)
                self.assertEqual(len(chain['certificates']), chain['certificate_count'])
                self.assertEqual(chain['reaches_trust_anchor'], not bool(mask & (4|8)))
                # Solo los enlaces entre certificados presentados: no inferir
                # que una cadena incompleta tenga una firma inválida.
                links = chain['signature_links']
                if mask & 4:
                    # Puede existir un intento de enlace directo con el ancla.
                    self.assertFalse(any(link['verified'] for link in links))
                else:
                    self.assertGreaterEqual(len(links), 2)
                    self.assertTrue(all(link['verified'] for link in links[:2]))
                self.assertEqual(leaf['common_name'], 'localhost')
                self.assertEqual(leaf['public_key']['algorithm'], 'RSA')
                self.assertEqual(leaf['public_key']['key_size'], 2048)
                cert = self.x509.load_pem_x509_certificate(leaf['pem'].encode())
                from cryptography.hazmat.primitives import hashes
                fingerprint = ':'.join(f'{byte:02X}' for byte in cert.fingerprint(hashes.SHA256()))
                self.assertEqual(leaf['fingerprint_sha256'].upper(), fingerprint)

    def test_detective_real_evidence(self):
        """Los expedientes se construyen a partir del analizador real."""
        for mask in range(1,16):
            with self.subTest(mask=mask):
                payload = self.payload(self.custom[mask])
                facts = self.evidence(payload)
                self.assertEqual(set(facts), {'Conexión','Certificado','Identidad','Cadena','Confianza'})
                self.assertIn('otro.test' if mask & 2 else 'localhost', facts['Identidad'])
                self.assertIn(f'Certificados presentados: {1 if mask & 4 else 3}', facts['Cadena'])
                self.assertIn(payload['analysis']['chain_analysis']['trusted_ca']['fingerprint_sha256'], facts['Confianza'])
                self.assertNotIn(payload['result']['id'], '\n'.join(facts.values()))

    def test_repair_new_connection(self):
        """Dos conexiones nuevas: rechazo del caso y aceptación al corregirlo."""
        bad = self.experiments.run_experiment(self.custom[15])
        bad = self.annotate({'result':bad})['result']
        self.assert_rejected(bad)
        repaired = self.experiments.run_experiment(self.custom[0])
        self.assert_accepted(repaired)
