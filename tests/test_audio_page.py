from fastapi.testclient import TestClient

import app


def test_audio_only_when_built(tmp_path, monkeypatch):
    monkeypatch.setattr(app, 'ROOT', tmp_path)
    client = TestClient(app.app)
    assert client.get('/api/health').json().get('audio') is False
    assert client.get('/audio').status_code == 404
    assert client.get('/iphone.html').status_code == 404
    page = tmp_path / 'qnx/dist/audio.html'
    page.parent.mkdir(parents=True)
    page.write_text('<title>AXIA</title>')
    assert client.get('/api/health').json()['audio'] is True
    assert client.get('/audio').text == page.read_text()
    phone = page.with_name('iphone.html')
    phone.write_text('<title>Estetoscopio</title>')
    assert client.get('/iphone.html').text == phone.read_text()
    assert client.get('/casos.html').status_code == 404
    cases = page.with_name('casos.html')
    cases.write_text('<title>Casos</title>')
    assert client.get('/casos.html').text == cases.read_text()
    assert client.get('/audio.html').text == page.read_text()
    demo = page.parent / 'demo/casos.html'
    demo.parent.mkdir()
    demo.write_text('<title>Solo audio</title>')
    assert client.get('/casos.html').text == demo.read_text()
