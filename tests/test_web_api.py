"""HTTP contract and real pricing integration; model fakes exist only in tests."""
import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

import app as web
from core.fakes import FakeVisionClient
from demo.report import build_summary

client = TestClient(web.app)


def image_bytes():
    stream = io.BytesIO()
    Image.new('RGB', (40, 40), 'white').save(stream, 'JPEG')
    return stream.getvalue()


def test_missing_model_configuration_is_actionable(monkeypatch):
    monkeypatch.setattr(web, 'configuration', lambda: {'ready': False, 'model': 'test', 'message': 'Configura OPENAI_API_KEY en Vercel.'})
    assert client.get('/api/health').json()['inspector']['ready'] is False
    response = client.post('/api/inspect', content=image_bytes(), headers={'Content-Type': 'image/jpeg'})
    assert response.status_code == 503
    assert response.json()['code'] == 'MODEL_NOT_CONFIGURED'
    assert 'Vercel' in response.json()['error']


def test_invalid_photo_rejected_before_model_call(monkeypatch):
    monkeypatch.setattr(web, 'evaluate', lambda *args: pytest.fail('model must not be called'))
    assert client.post('/api/inspect', content=b'bad', headers={'Content-Type':'image/jpeg'}).status_code == 400
    assert client.post('/api/inspect', content=b'bad', headers={'Content-Type':'text/plain'}).status_code == 415
    assert client.post('/api/inspect', content=b'x' * 4_000_001, headers={'Content-Type':'image/jpeg'}).status_code == 413


@pytest.mark.parametrize('version', ['v1', 'v2'])
def test_photo_route_uses_existing_inspector_and_real_price_table(monkeypatch, version):
    from inspector import run
    from data.prices import dev_view, load_prices
    from inspector.pricing import apply_prices
    fake = FakeVisionClient(Path('tests/fixtures/inspection.json'))
    prompts = []
    def factory(prompt, *args):
        prompts.append(prompt)
        return fake
    monkeypatch.setattr(run, 'StrandsVisionClient', factory)
    monkeypatch.setattr(web, 'configuration', lambda: {'ready': True, 'model': 'test-only'})
    response = client.post('/api/inspect?version='+version, content=image_bytes(), headers={'Content-Type':'image/jpeg'})
    assert response.status_code == 200, response.text
    payload = response.json()
    expected = apply_prices(fake.inspect('vehicle.jpg'), dev_view(load_prices('data/precios.csv')))
    assert payload['findings'] == expected.model_dump()['findings']
    assert payload['discount_mxn'] == expected.discount_mxn
    assert payload['version'] == version
    assert bool(payload['standard']) is (version == 'v2')
    assert ('[L01]' in prompts[0]) is (version == 'v2')


@pytest.mark.parametrize('experiment', ['cal', 'llm', 'tpl'])
def test_learning_matches_repository_reporter_and_lessons(experiment):
    response = client.get('/api/learning?experiment='+experiment)
    assert response.status_code == 200
    payload = response.json()
    report = build_summary('runs', f'versions/estandar-oai-{experiment}.json')
    assert payload['versions'] == [v for v in report['versions'] if v['tag'] == 'oai-'+experiment]
    assert payload['lessons'] == report['lessons']
    assert len(payload['versions']) == 2
    assert all(v['images'] == 20 and v['seeds'] == 3 for v in payload['versions'])
    assert all(lesson['evidence'] for lesson in payload['lessons'])


def test_landing_and_iphone_assets_load():
    assert client.get('/').status_code == 200
    assert 'capture="environment"' in client.get('/').text
    assert client.get('/manifest.webmanifest').json()['display'] == 'standalone'
    assert client.get('/assets/vehicle.svg').status_code == 200
    assert client.get('/api/learning?experiment=bad').status_code == 400


def test_multiple_photos_are_consolidated_using_backend_estimate():
    from demo.escaneo import consolidate, estimate
    original = FakeVisionClient(Path('tests/fixtures/inspection.json')).inspect('one')
    payload = {'results': [original.model_dump(), original.model_dump()], 'quote_mxn': 100_000}
    response = client.post('/api/estimate', json=payload)
    assert response.status_code == 200
    data = response.json()
    car = consolidate([original, original])
    assert data['findings'] == car.model_dump()['findings']
    assert len(data['findings']) == len(original.findings)
    assert data['offer_range_mxn'] == list(estimate(100_000, car))
    assert data['photos'] == 2
    assert client.post('/api/estimate', json={'results': [], 'quote_mxn': 1}).status_code == 422
    assert client.post('/api/estimate', json={'results':[original.model_dump()], 'quote_mxn': -1}).status_code == 422


def test_new_upstream_experiment_has_real_saved_lessons():
    data = client.get('/api/learning?experiment=g54mini').json()
    assert len(data['versions']) == 2
    assert data['lessons']
    assert data['run_tag'] == 'g54mini-cal'
    assert 'exploratoria' in data['notice']


def _glb(tmp_path, depth_mm):
    from tests.test_dent_depth import panel, write_glb

    return write_glb(tmp_path / 'scan.glb', panel(depth_mm=depth_mm)).read_bytes()


def test_depth_measures_an_uploaded_scan(tmp_path):
    response = client.post('/api/depth', content=_glb(tmp_path, 15), headers={'Content-Type': 'model/gltf-binary'})
    assert response.status_code == 200
    body = response.json()
    assert body['is_dent'] is True and 14 <= body['depth_mm'] <= 16
    assert body['summary'].startswith(f"desviación de {body['depth_mm']:.0f} mm")


def test_depth_does_not_claim_a_dent_on_a_flat_panel(tmp_path):
    body = client.post('/api/depth', content=_glb(tmp_path, 0), headers={'Content-Type': 'model/gltf-binary'}).json()
    assert body['is_dent'] is False and 'no se afirma abolladura' in body['summary']


def test_depth_rejects_files_that_are_not_scans():
    response = client.post('/api/depth', content=b'no es un glb', headers={'Content-Type': 'model/gltf-binary'})
    assert response.status_code == 400 and 'GLB' in response.json()['error']
    assert client.post('/api/depth', content=b'').status_code == 400


def test_depth_accepts_a_phone_sized_scan(tmp_path):
    from tests.test_dent_depth import write_glb
    import numpy as np

    # Un escaneo real con textura pasa fácil de 4 MB; este pesa unos 6 MB.
    xs, ys = np.meshgrid(np.linspace(0, 0.5, 710), np.linspace(0, 0.5, 710))
    z = -0.015 * np.exp(-((xs - 0.25) ** 2 + (ys - 0.25) ** 2) / (2 * 0.04 ** 2))
    scan = write_glb(tmp_path / 'grande.glb', np.column_stack([xs.ravel(), ys.ravel(), z.ravel()])).read_bytes()
    assert len(scan) > 6_000_000
    response = client.post('/api/depth', content=scan, headers={'Content-Type': 'model/gltf-binary'})
    assert response.status_code == 200 and response.json()['is_dent'] is True


def test_depth_still_has_a_ceiling(monkeypatch):
    monkeypatch.setattr(web, 'MAX_SCAN_BYTES', 1000)
    big = client.post('/api/depth', content=b'glTF' + b'0' * 2000)
    assert big.status_code == 413 and 'supera' in big.json()['error']


def test_frontend_extras_are_served():
    assert client.get('/extras.js').status_code == 200
    assert client.get('/assets/panel-prueba.glb').content[:4] == b'glTF'


def test_axia_asks_the_model_for_repeatable_answers(monkeypatch):
    monkeypatch.delenv('AXIA_TEMPERATURE', raising=False)
    monkeypatch.delenv('AXIA_SEED', raising=False)
    assert web.sampling_params('gpt-4.1-mini', 1500) == {'max_tokens': 1500, 'seed': 0, 'temperature': 0.0}
    # Los gpt-5.x y la serie o no aceptan temperatura distinta de la suya: solo va la semilla.
    assert web.sampling_params('gpt-5.4-mini', 1500) == {'max_completion_tokens': 1500, 'seed': 0}


def test_axia_sampling_can_be_tuned_or_turned_off(monkeypatch):
    monkeypatch.setenv('AXIA_TEMPERATURE', '0.3')
    monkeypatch.setenv('AXIA_SEED', '7')
    assert web.sampling_params('gpt-4.1-mini', 1500) == {'max_tokens': 1500, 'seed': 7, 'temperature': 0.3}
    monkeypatch.setenv('AXIA_TEMPERATURE', '')
    monkeypatch.setenv('AXIA_SEED', '')
    assert web.sampling_params('gpt-4.1-mini', 1500) == {'max_tokens': 1500}
