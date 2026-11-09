import pytest

from inspector.ui import ChatStore, depth_flags, inspect_upload, run_log_path, valid_version, validate_media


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
