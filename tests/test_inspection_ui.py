import pytest
import subprocess
from pathlib import Path

from inspector.ui import ChatStore, depth_flags, inspect_upload, run_log_path, valid_version, validate_media


def run_history(script):
    html = (Path(__file__).parents[1] / 'demo' / 'inspect.html').read_text()
    source = next((line for line in html.splitlines() if line.startswith('const recordRun=')), None)
    assert source is not None, 'recordRun must keep the session history'
    return subprocess.run(['node', '-e', source + script], capture_output=True, text=True, check=True).stdout.strip()


def test_preserves_completed_runs_across_reinspection():
    result = run_history("const runs=[];recordRun(runs,'v1',{result:{findings:[]}},null);recordRun(runs,'v2',{result:{findings:[{part:'Hood'}]}},null);console.log(JSON.stringify(runs.map(r=>[r.number,r.version,r.data.result.findings.length])))")
    assert result == '[[1,"v1",0],[2,"v2",1]]'


def test_shows_version_for_each_run():
    html = (Path(__file__).parents[1] / 'demo' / 'inspect.html').read_text()
    assert 'id="run-history"' in html
    assert 'Corrida ${run.number} · ${esc(run.version)}' in html


def test_failed_run_keeps_prior_results():
    result = run_history("const runs=[];recordRun(runs,'v1',{result:{findings:[]}},null);recordRun(runs,'v2',null,'Modelo no disponible');console.log(JSON.stringify(runs.map(r=>[r.version,r.status,!!r.data])))")
    assert result == '[["v1","Completa",true],["v2","Error",false]]'


def test_shows_recorded_learning_loop_without_claiming_live_training():
    html = (Path(__file__).parents[1] / 'demo' / 'inspect.html').read_text()
    assert 'id="loop-map"' in html and 'href="#learning-loop"' in html
    assert 'Ciclo de mejora registrado' in html
    assert 'Corrida v1' in html and 'Evidencia dev' in html and 'Lección' in html
    assert 'Sucesor' in html and 'Comparación en test' in html
    assert 'La inspección interactiva no entrena' in html


def test_rejects_invalid_media_before_inference():
    with pytest.raises(ValueError):
        validate_media(b"not an image", "car.jpg")


def test_returns_existing_inspector_result():
    from io import BytesIO
    from PIL import Image
    image = BytesIO()
    Image.new('RGB', (2, 2)).save(image, 'JPEG')
    seen = []
    def runner(path, version):
        seen.append((path, version))
        return {"findings": [{"part": "Hood", "damage": "Dent", "price_mxn": 1200}], "discount_mxn": 1200}
    result = inspect_upload(image.getvalue(), "car.jpg", "v1", runner)
    assert result["discount_mxn"] == 1200 and seen[0][1] == "v1"


def test_flags_low_confidence_dent_for_lidar():
    result = {"image_id": "car", "findings": [{"part": "Hood", "damage": "Dent", "confidence": .4}]}
    assert depth_flags(result)[0]["part"] == "Hood"


def test_rejects_unknown_version_and_unsafe_origin(tmp_path):
    (tmp_path / "versions" / "v1").mkdir(parents=True)
    (tmp_path / "versions" / "v1" / "prompt.md").write_text("prompt")
    assert valid_version("v1", tmp_path)
    assert not valid_version("../v1", tmp_path)


def test_keeps_interactive_runs_out_of_evaluation(tmp_path):
    assert "interactive" in str(run_log_path(tmp_path))


def test_http_upload_rejects_invalid_media():
    import http.client
    from threading import Thread
    from http.server import ThreadingHTTPServer
    from inspector.ui import Handler

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        boundary = "inspection-test"
        body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"version\"\r\n\r\nv1\r\n"
                f"--{boundary}\r\nContent-Disposition: form-data; name=\"media\"; filename=\"car.jpg\"\r\n"
                f"Content-Type: image/jpeg\r\n\r\nnot a photo\r\n--{boundary}--\r\n").encode()
        connection = http.client.HTTPConnection("127.0.0.1", server.server_port)
        connection.request("POST", "/api/inspect", body, {"Content-Type": f"multipart/form-data; boundary={boundary}"})
        response = connection.getresponse()
        assert response.status == 400 and b"Imagen" in response.read()
        connection.close()
    finally:
        server.shutdown()
        server.server_close()


def test_chat_requires_session_result():
    store = ChatStore()
    with pytest.raises(ValueError, match="inspección"):
        store.ask("missing", "¿Qué daño tiene?", lambda result, question: "respuesta")


def test_chat_uses_only_own_inspection():
    store = ChatStore()
    first = store.create({"findings": [{"part": "Hood"}]})
    second = store.create({"findings": [{"part": "Door"}]})
    answer = store.ask(first, "¿Qué pieza?", lambda result, question: result["findings"][0]["part"])
    assert answer == "Hood" and first != second


def test_chat_rejects_oversized_question():
    store = ChatStore()
    token = store.create({"findings": []})
    with pytest.raises(ValueError, match="larga"):
        store.ask(token, "x" * 1001, lambda result, question: "respuesta")


@pytest.fixture
def http_app(monkeypatch, tmp_path):
    import http.client
    from http.server import ThreadingHTTPServer
    from threading import Thread
    from inspector import ui

    monkeypatch.setattr(ui, 'run_log_path', lambda: tmp_path / 'interactive.jsonl')
    monkeypatch.setattr(ui, 'chat_store', ChatStore())
    server = ThreadingHTTPServer(('127.0.0.1', 0), ui.Handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
    try:
        yield connection
    finally:
        connection.close()
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_report_serves_preserved_real_results_when_generated_report_is_absent(http_app, monkeypatch, tmp_path):
    from inspector import ui

    recorded = (ui.ROOT / 'demo' / 'resultados' / 'test20.html').read_bytes()
    target = tmp_path / 'demo' / 'resultados' / 'test20.html'
    target.parent.mkdir(parents=True)
    target.write_bytes(recorded)
    monkeypatch.setattr(ui, 'ROOT', tmp_path)
    http_app.request('GET', '/report')
    response = http_app.getresponse()
    assert response.status == 200
    assert response.read() == recorded
    assert ui.state()['report'] is True


def test_http_photo_result_and_chat_share_session(http_app, monkeypatch):
    import json
    from io import BytesIO
    from pathlib import Path
    from PIL import Image
    from inspector import ui

    result = json.loads((Path(__file__).parent / 'fixtures' / 'inspection.json').read_text())
    seen = []
    def runner(path, version):
        seen.append((path.read_bytes(), version))
        return result
    monkeypatch.setattr(ui, 'run_inspector', runner)
    monkeypatch.setattr(ui, 'answer_question', lambda saved, question: saved['findings'][0]['part'])
    image = BytesIO()
    Image.new('RGB', (2, 2)).save(image, 'JPEG')
    boundary = 'front-backend-test'
    body = (f'--{boundary}\r\nContent-Disposition: form-data; name="version"\r\n\r\nv1\r\n'
            f'--{boundary}\r\nContent-Disposition: form-data; name="media"; filename="car.jpg"\r\n'
            'Content-Type: image/jpeg\r\n\r\n').encode() + image.getvalue() + f'\r\n--{boundary}--\r\n'.encode()
    http_app.request('POST', '/api/inspect', body, {'Content-Type': f'multipart/form-data; boundary={boundary}'})
    response = http_app.getresponse()
    assert response.status == 200
    cookie = response.getheader('Set-Cookie').split(';')[0]
    assert json.loads(response.read())['result'] == result
    assert seen == [(image.getvalue(), 'v1')]
    headers = {'Content-Type': 'application/json', 'Cookie': cookie}
    http_app.request('POST', '/api/chat', json.dumps({'question': '¿Qué pieza?'}), headers)
    response = http_app.getresponse()
    assert response.status == 200
    assert json.loads(response.read())['answer'] == result['findings'][0]['part']
    http_app.request('POST', '/api/chat/clear', '{}', headers)
    response = http_app.getresponse()
    assert response.status == 200
    assert json.loads(response.read())['cleared'] is True
    http_app.request('POST', '/api/chat', json.dumps({'question': '¿Qué pieza?'}), headers)
    response = http_app.getresponse()
    assert response.status == 400
    response.read()
