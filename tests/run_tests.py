r"""Ejecuta las pruebas de TLS PKI Lab en una copia temporal del código.

Desde la raíz: .\.venv\Scripts\python.exe tests/run_tests.py
No copia certificados, claves, resultados, .venv ni configuración de Qt.
"""
import argparse
import os
from pathlib import Path
import shutil
import ssl
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--logic-only', action='store_true',
                        help='Solo lógica de Sandbox y Detective, sin conexiones TLS.')
    args = parser.parse_args()
    modules = ['sandbox.py', 'detective.py']
    if not args.logic_only:
        modules += ['pki.py', 'server.py', 'client.py', 'experiments.py',
                    'certificate_analyzer.py']
    missing = [name for name in modules if not (ROOT / 'core' / name).is_file()]
    if missing:
        print('Faltan módulos en core/: ' + ', '.join(missing), file=sys.stderr)
        return 2
    print(f'Python: {sys.version.split()[0]} | {ssl.OPENSSL_VERSION}', flush=True)
    # TemporaryDirectory elimina la PKI de prueba incluso si unittest falla.
    with tempfile.TemporaryDirectory(prefix='tls_pki_tests_') as directory:
        target = Path(directory).resolve()
        (target / 'core').mkdir()
        (target / 'tests').mkdir()
        # Copiamos únicamente fuentes Python, no archivos de datos ni secretos.
        for source in (ROOT / 'core').rglob('*.py'):
            destination = target / source.relative_to(ROOT)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
        for name in ('test_logic.py', 'test_tls_lab.py'):
            shutil.copy2(ROOT / 'tests' / name, target / 'tests' / name)
        env = os.environ.copy()
        env.pop('PYTHONPATH', None)
        env['TLS_PKI_TEST_ROOT'] = str(target)
        print('Entorno temporal creado. La PKI original no se utiliza.', flush=True)
        pattern = 'test_logic.py' if args.logic_only else 'test_*.py'
        result = subprocess.run(
            [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'tests',
             '-p', pattern, '-v'], cwd=target, env=env, check=False)
        code = result.returncode
    print('Entorno temporal eliminado.', flush=True)
    print('RESULTADO: ' + ('OK' if code == 0 else 'REVISAR PRUEBAS'), flush=True)
    return code


if __name__ == '__main__':
    sys.exit(main())
