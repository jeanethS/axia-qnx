"""Smoke HTTP externo, fuera de pytest: python deploy/check.py URL.

Requiere un despliegue real; no llama al modelo ni usa fotos o cookies reales.
"""
import hashlib
import json
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def request(base, path, body=None, origin=None):
    headers = {'Content-Type': 'application/json'}
    if origin:
        headers['Origin'] = origin
    req = Request(base + path, data=body, headers=headers)
    try:
        response = urlopen(req, timeout=15)
    except HTTPError as error:
        response = error
    with response:
        return response.status, response.read(), response.headers


def main():
    base = sys.argv[1].rstrip('/')
    status, _, _ = request(base, '/api/inspect', b'not multipart', 'https://example.com')
    assert status == 403, f'Origen ajeno: esperado 403, recibido {status}'
    status, _, _ = request(base, '/api/inspect', b'not multipart', base)
    assert status == 400, f'Formulario inválido: esperado 400, recibido {status}'
    status, body, _ = request(base, '/api/state')
    assert status == 200 and json.loads(body)['versions'], 'Estado no disponible'
    status, body, _ = request(base, '/')
    source = Path(__file__).resolve().parents[1] / 'demo' / 'inspect.html'
    assert status == 200 and hashlib.sha256(body).digest() == hashlib.sha256(source.read_bytes()).digest(), 'HTML distinto del revisado'
    status, _, headers = request(base, '/report')
    assert status == 200 and 'text/html' in headers.get('Content-Type', ''), 'Reporte no disponible'
    for path in ('/.env', '/api/no-existe'):
        status, _, _ = request(base, path)
        assert status == 404, f'Ruta inesperadamente accesible: {path}: {status}'
    status, _, headers = request(base, '/api/chat/clear', b'{}', base)
    cookie = headers.get('Set-Cookie', '')
    assert status == 200 and 'HttpOnly' in cookie and 'Domain=' not in cookie, 'Cookie de chat no conservada'
    print('Smoke HTTP correcto: origen, formulario, estado, HTML, reporte, rutas y cookie')


if __name__ == '__main__':
    main()
