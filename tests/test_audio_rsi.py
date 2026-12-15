import wave

import pytest

import audio_loop as loop
from learn.audio_rsi import BASE, keep, train


def signal(count=0, hz=10.0, finding="modulation"):
    return dict(finding=finding, hz=hz, count=count, regular_pct=0)


def test_measurement_is_not_a_diagnosis():
    assert loop.repeats(signal(), signal(hz=11))
    assert not loop.repeats(signal(), signal(hz=11.01))
    assert not loop.repeats(signal(), signal(finding="periodic"))
    for finding in ("clipped", "quiet", "inconclusive"):
        assert not keep(BASE, signal(finding=finding))


def test_pair_is_disjoint_and_short_files_fail(tmp_path, monkeypatch):
    path = tmp_path / "pair.wav"
    monkeypatch.setattr(loop, "measure", lambda pcm: pcm)
    for n in (64000, 63999):
        with wave.open(str(path), "wb") as wav:
            wav.setparams((1, 2, 16000, 0, "NONE", "NONE"))
            wav.writeframes(b"aa" * 64000 + b"bb" * n)
        if n == 64000:
            assert loop.pair(path) == (b"aa" * n, b"bb" * n)
        else:
            with pytest.raises(ValueError):
                loop.pair(path)


def test_rejects_group_and_window_leakage(tmp_path, monkeypatch):
    manifest = tmp_path / "set.csv"
    monkeypatch.setattr(loop, "measure", lambda pcm: signal())
    for group, audio in (("one", 3), ("two", 2)):
        with wave.open(str(tmp_path / "a.wav"), "wb") as wav:
            wav.setparams((1, 2, 16000, 0, "NONE", "NONE"))
            wav.writeframes(b"aa" * 64000 + b"bb" * 64000)
        with wave.open(str(tmp_path / "b.wav"), "wb") as wav:
            wav.setparams((1, 2, 16000, 0, "NONE", "NONE"))
            wav.writeframes(bytes([96 + audio]) * 128000 + b"dd" * 64000)
        manifest.write_text(f"split,group,path\ndev,one,a.wav\ntest,{group},b.wav\n")
        with pytest.raises(ValueError, match="repetid"):
            loop.load(manifest)


def test_training_is_replayable():
    dev = [(signal(i), i < 8) for i in range(20)]
    for adaptive in (False, True):
        args = dict(adaptive=adaptive, seed=1, rounds=12)
        policy, log = train(dev, **args)
        assert len(log) == 12
        assert (policy, log) == train(dev, **args)
        assert not keep(policy, signal(finding="quiet"))


def test_blind_evaluation_and_equal_budget():
    dev = [(signal(i), i < 8) for i in range(20)]
    cases = dict(dev=dev, val=dev[:4], test=dev[4:10])
    runs = list(loop.experiment(cases))
    changed = list(loop.experiment(dict(cases, test=[(x, not y) for x, y in dev])))
    assert len(runs) == 18
    for old, new in zip(runs, changed, strict=True):
        assert old["policy"] == new["policy"]
        assert old["history"] == new["history"]
        if old["split"] == "val":
            assert old["metrics"] == new["metrics"]
        assert len(old["history"]) == (0 if old["version"] == "base" else 12)


def test_no_credit_for_declining_everything():
    assert loop.evaluate(BASE, [(signal(), True)])["balanced_accuracy"] is None
    data = [(signal(), True), (signal(7), False), (signal(2), False)]
    metrics = loop.evaluate(BASE, data)
    assert metrics["false_keep"] == 2 and metrics["balanced_accuracy"] == .5


def test_meta_feedback_has_an_effect_and_budget_is_fixed():
    from learn.audio_rsi import _ucb
    stats = {"a": {"n": 3, "mean": .1}, "b": {"n": 3, "mean": .3}}
    assert _ucb(stats, ["a", "b"]) == "b"
    stats["a"]["mean"] = .5
    assert _ucb(stats, ["a", "b"]) == "a"
    dev = [(signal(i), i >= 8) for i in range(20)]
    for adaptive in (False, True):
        policy, log = train(dev, adaptive=adaptive, seed=1, rounds=12)
        assert any(step["accepted"] for step in log)
        for i, step in enumerate(log):
            prev = log[i-1]["policy"] if i else BASE
            assert sum(step["policy"][k] != prev[k] for k in prev) == int(step["accepted"])
            assert len(step["candidates"]) == 6
            assert step["meta_before"] == (log[i-1]["meta_after"] if i else {})
            assert (step["strategy"]["arm"] == "uniform") != adaptive
            assert not step["accepted"] or step["gain"] > 0
        assert all(keep(policy, x) for x, y in dev if y)


def test_refusing_all_cannot_win_by_class_imbalance():
    dev = [(signal(i), i < 3) for i in range(20)]
    for adaptive in (False, True):
        policy, _ = train(dev, adaptive=adaptive, seed=1, rounds=12)
        assert all(keep(policy, x) for x, y in dev if y)


def test_trace_for_native_engine(monkeypatch):
    def check(args, *, input):
        assert args == [loop.ENGINE]
        assert len(input) == 2408 and input[:8] == b"AX01\x00\x00\x00\x28"
        assert input[8:11] == bytes([255, 128, 0])
        assert input[11:1208] == bytes(1197)
        assert input[1208:] == b"\xff" * 1200
        return b'{"finding":"inconclusive"}'
    monkeypatch.setattr(loop.subprocess, "check_output", check)
    pcm = b"\x00\x80" + bytes(158) + b"\x00\x40" + bytes(128000 - 162)
    assert loop.measure(pcm)["finding"] == "inconclusive"


def test_no_credit_for_a_tie_or_trading_errors():
    a = dict(false_keep=2, missed=0, balanced_accuracy=.8)
    assert not loop.improves(a, a)
    assert not loop.improves(dict(a, false_keep=0, missed=1), a)
    assert loop.improves(dict(a, false_keep=1), a)
