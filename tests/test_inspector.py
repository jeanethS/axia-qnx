import json
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from core.fakes import FakeVisionClient
from core.schemas import InspectionResult
from core.taxonomy import DAMAGES, PARTS
from data.prices import dev_rows, dev_view, load_prices
from data.prices import test_rows as hidden_rows
from inspector.pricing import apply_prices
from inspector.run import build_prompt, inspect_image

ROWS = load_prices("data/precios.csv")
VIEW = dev_view(ROWS)


def fake_with(tmp_path, findings):
    fixture = tmp_path / "result.json"
    fixture.write_text(json.dumps({"image_id": "x", "findings": findings, "discount_mxn": 0}), encoding="utf-8")
    return FakeVisionClient(fixture)


def finding(part, damage, price=1234, conf=0.8):
    return {"part": part, "damage": damage, "confidence": conf, "price_mxn": price, "price_source": "propuesto"}


def test_returns_only_taxonomy_parts_and_damages(tmp_path):
    result = inspect_image("dmg_1", fake_with(tmp_path, [finding("Headlight", "Cracked")]), VIEW)
    assert all(f.part in PARTS and f.damage in DAMAGES for f in result.findings)

    with pytest.raises(ValidationError):
        inspect_image("dmg_2", fake_with(tmp_path, [finding("Wiper", "Broken part")]), VIEW)


def test_prices_from_dev_table_when_row_exists(tmp_path):
    row = dev_rows(ROWS)[0]
    result = inspect_image("dmg_1", fake_with(tmp_path, [finding(row["pieza"], row["daño"], price=1)]), VIEW)

    f = result.findings[0]
    assert f.price_mxn == row["costo_mxn"] and f.price_source == "tabla"
    assert result.discount_mxn == row["costo_mxn"]


def test_proposes_price_when_row_missing(tmp_path):
    listed = {(r["pieza"], r["daño"]) for r in ROWS}
    part, damage = next((p, d) for p in PARTS for d in DAMAGES if (p, d) not in listed)
    result = inspect_image("dmg_1", fake_with(tmp_path, [finding(part, damage, price=2750)]), VIEW)

    f = result.findings[0]
    assert f.price_mxn == 2750 and f.price_source == "propuesto"


def test_never_reads_test_price_rows(tmp_path):
    hidden = hidden_rows(ROWS)[0]
    result = inspect_image("dmg_1", fake_with(tmp_path, [finding(hidden["pieza"], hidden["daño"], price=999)]), VIEW)

    f = result.findings[0]
    assert f.price_source == "propuesto" and f.price_mxn == 999
    assert all((r["pieza"], r["daño"]) != (hidden["pieza"], hidden["daño"]) for r in VIEW)


def test_includes_standard_lessons_in_prompt(tmp_path):
    standard = tmp_path / "estandar.json"
    standard.write_text(json.dumps({"lessons": [
        {"id": "L07", "when": "faro con reflejo", "then": "buscar grietas finas antes de descartar Cracked",
         "evidence": ["dmg_0031"], "round": 1, "kind": "detect"}]}), encoding="utf-8")

    without = build_prompt("versions/v1", None)
    with_lessons = build_prompt("versions/v1", standard)

    assert "L07" not in without
    assert "L07" in with_lessons and "buscar grietas finas antes de descartar Cracked" in with_lessons
    assert with_lessons.startswith(without.rstrip())


def test_full_price_table_never_leaks_test_rows(tmp_path):
    hidden = hidden_rows(ROWS)[0]
    result = inspect_image("dmg_1", fake_with(tmp_path, [finding(hidden["pieza"], hidden["daño"], price=999)]), ROWS)

    f = result.findings[0]
    assert f.price_source == "propuesto" and f.price_mxn == 999


def test_empty_api_key_falls_back_for_local_models(monkeypatch):
    from inspector.run import openai_client_args

    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.setenv("OPENAI_BASE_URL", "http://localhost:11434/v1")
    args = openai_client_args()
    assert args["api_key"] and args["base_url"] == "http://localhost:11434/v1"


class _TruncatingAgent:
    """Agente que se queda sin tokens las primeras `failures` veces, como qwen cuando se cicla."""

    def __init__(self, failures):
        self.failures, self.calls, self.messages = failures, 0, []

    def structured_output(self, model, prompt):
        import openai

        self.calls += 1
        if self.calls <= self.failures:
            raise openai.LengthFinishReasonError(completion=SimpleNamespace(usage=None))
        return InspectionResult(image_id="otro", findings=[], discount_mxn=0)


def _client_with(agent, tmp_path):
    from inspector.run import StrandsVisionClient

    image = tmp_path / "foto.jpg"
    image.write_bytes(b"jpg")
    client = object.__new__(StrandsVisionClient)
    client.agent, client.image_path_for = agent, lambda _id: image
    return client


def test_retries_once_when_model_runs_out_of_tokens(tmp_path):
    agent = _TruncatingAgent(failures=1)
    result = _client_with(agent, tmp_path).inspect("foto.jpg")
    assert agent.calls == 2 and result.image_id == "foto.jpg"


def test_gives_up_after_second_truncation(tmp_path):
    import openai

    agent = _TruncatingAgent(failures=2)
    with pytest.raises(openai.LengthFinishReasonError):
        _client_with(agent, tmp_path).inspect("foto.jpg")
    assert agent.calls == 2


def test_model_params_use_the_token_parameter_each_model_accepts():
    from inspector.run import model_params

    assert model_params("gpt-4.1-mini", 1500) == {"max_tokens": 1500}
    assert model_params("qwen3-vl:8b", 1500) == {"max_tokens": 1500}
    for model in ("gpt-5.4-mini", "gpt-5.5", "gpt-5", "o3"):
        assert model_params(model, 1500) == {"max_completion_tokens": 1500}


class _Scripted:
    def __init__(self, error=None):
        self.error, self.calls = error, 0

    def inspect(self, image_id):
        self.calls += 1
        if self.error:
            raise self.error
        return InspectionResult(image_id=image_id, findings=[], discount_mxn=0)


def test_chain_answers_with_the_first_model_that_works():
    from inspector.run import FallbackClient

    local, cloud = _Scripted(), _Scripted()
    chain = FallbackClient([("local", local), ("nube", cloud)])
    assert chain.inspect("foto.jpg").image_id == "foto.jpg"
    assert chain.answered_by == "local" and cloud.calls == 0


def test_chain_falls_back_when_the_local_model_fails():
    from inspector.run import FallbackClient

    local, cloud = _Scripted(error=ConnectionError("ollama apagado")), _Scripted()
    chain = FallbackClient([("local", local), ("nube", cloud)])
    chain.inspect("foto.jpg")
    assert chain.answered_by == "nube" and local.calls == 1 and cloud.calls == 1


def test_chain_raises_the_last_error_when_every_model_fails():
    from inspector.run import FallbackClient

    chain = FallbackClient([("local", _Scripted(error=ConnectionError("a"))), ("nube", _Scripted(error=TimeoutError("b")))])
    with pytest.raises(TimeoutError):
        chain.inspect("foto.jpg")


def test_chain_does_not_retry_authentication_error():
    import httpx
    import openai
    from inspector.run import FallbackClient

    response = httpx.Response(401, request=httpx.Request("POST", "https://example.com"))
    cloud = _Scripted()
    chain = FallbackClient([("local", _Scripted(openai.AuthenticationError("secret", response=response, body=None))), ("cloud", cloud)])
    with pytest.raises(openai.AuthenticationError):
        chain.inspect("foto.jpg")
    assert cloud.calls == 0


def test_chain_retries_timeout_and_resets_metadata():
    from inspector.run import FallbackClient

    local, cloud = _Scripted(TimeoutError("secret")), _Scripted()
    chain = FallbackClient([("local", local), ("cloud", cloud)])
    chain.inspect("first.jpg")
    assert chain.answered_by == "cloud"
    assert chain.attempts == [{"model": "local", "error_type": "TimeoutError"}, {"model": "cloud", "error_type": None}]
    local.error = ValueError("secret")
    with pytest.raises(ValueError):
        chain.inspect("second.jpg")
    assert chain.answered_by is None
    assert chain.attempts == [{"model": "local", "error_type": "ValueError"}]


def test_chain_rejects_empty_policy():
    from inspector.run import FallbackClient

    with pytest.raises(ValueError):
        FallbackClient([])


def test_chain_does_not_retry_invalid_result():
    from inspector.run import FallbackClient

    class Invalid:
        def inspect(self, image_id):
            return {"image_id": image_id, "findings": "invalid", "discount_mxn": 0}

    cloud = _Scripted()
    chain = FallbackClient([("local", Invalid()), ("cloud", cloud)])
    with pytest.raises(ValidationError):
        chain.inspect("foto.jpg")
    assert cloud.calls == 0


@pytest.mark.parametrize("status,retry", [(403, False), (429, True), (500, True), (503, True)])
def test_chain_retries_only_allowed_http_statuses(status, retry):
    import httpx
    import openai
    from inspector.run import FallbackClient

    response = httpx.Response(status, request=httpx.Request("POST", "https://example.com"))
    cloud = _Scripted()
    chain = FallbackClient([("local", _Scripted(openai.APIStatusError("secret", response=response, body=None))), ("cloud", cloud)])
    if retry:
        chain.inspect("foto.jpg")
    else:
        with pytest.raises(openai.APIStatusError):
            chain.inspect("foto.jpg")
    assert cloud.calls == int(retry)


def test_chain_does_not_retry_missing_file():
    from inspector.run import FallbackClient

    cloud = _Scripted()
    chain = FallbackClient([("local", _Scripted(FileNotFoundError("secret"))), ("cloud", cloud)])
    with pytest.raises(FileNotFoundError):
        chain.inspect("foto.jpg")
    assert cloud.calls == 0


def test_local_first_cli_emits_safe_metadata(monkeypatch, capsys):
    import dotenv
    import inspector.run as run

    def client(prompt, image_path_for, model_id, max_tokens, client_args=None):
        return _Scripted(TimeoutError("private secret")) if client_args else _Scripted()

    monkeypatch.setattr(dotenv, "load_dotenv", lambda *args: None)
    monkeypatch.setattr(run, "StrandsVisionClient", client)
    monkeypatch.setattr("sys.argv", ["run.py", "--image", "foto.jpg", "--local-first"])
    run.main()
    output = capsys.readouterr()
    assert json.loads(output.out)["image_id"] == "foto.jpg"
    metadata = json.loads(output.err)
    assert len(metadata["attempted_models"]) == 2
    assert metadata["effective_model"] == metadata["attempted_models"][1]
    assert metadata["fallback_reason"]["error_type"] == "TimeoutError"
    assert "private secret" not in output.err


def test_seed_reaches_model_params():
    from inspector.run import StrandsVisionClient, model_params

    assert model_params("gpt-4.1-mini", 1500, seed=2) == {"max_tokens": 1500, "seed": 2}
    assert model_params("gpt-5.4-mini", 1500, seed=0) == {"max_completion_tokens": 1500, "seed": 0}
    configs = []
    client = object.__new__(StrandsVisionClient)
    client.model_id, client.max_tokens = "gpt-4.1-mini", 1500
    client.agent = SimpleNamespace(model=SimpleNamespace(update_config=lambda **kw: configs.append(kw)))
    client.set_seed(2)
    assert configs == [{"params": {"max_tokens": 1500, "seed": 2}}]


def test_tokens_recorded_from_usage():
    import asyncio

    from inspector.run import count_tokens

    seen = []

    async def parse(**kwargs):
        return SimpleNamespace(usage=SimpleNamespace(total_tokens=42), kwargs=kwargs)

    async def parse_without_usage(**kwargs):
        return SimpleNamespace(usage=None)

    response = asyncio.run(count_tokens(parse, seen.append)(model="m"))
    asyncio.run(count_tokens(parse_without_usage, seen.append)(model="m"))
    assert seen == [42, 0] and response.kwargs == {"model": "m"}


def test_inspect_resets_tokens_between_images(tmp_path):
    client = _client_with(_TruncatingAgent(failures=0), tmp_path)
    client.last_tokens = 99
    client.inspect("foto.jpg")
    assert client.last_tokens == 0
