"""Pure plan and status logic of `owh_openrouter.suno`, and the `suno` snapshot kind."""

from __future__ import annotations

import copy
import json

import pytest

from owh_openrouter import snapshot, suno

CONTENT = '"""\ntitle: t\nversion: 1.0.0\n"""\nclass Filter: pass\n'
PROMPT = "Listen and write a Suno style."


def installed() -> tuple[dict, dict, dict]:
    form = suno.function_form(CONTENT)
    fn = {**form, "is_active": True, "is_global": False, "meta": {**form["meta"]}}
    fn["meta"]["manifest"] = {"version": "1.0.0"}
    model = copy.deepcopy(suno.model_form(PROMPT))
    return fn, dict(suno.VALVES), model


def listed(*extra: str) -> list[dict]:
    return [{"id": suno.BASE_MODEL}, {"id": suno.MODEL_ID}, *({"id": e} for e in extra)]


def test_fresh_install_plan():
    p = suno.plan_install(None, None, None, CONTENT, PROMPT)
    assert p.lines() == [
        "function owh_suno_audio create",
        "function owh_suno_audio activate",
        "function owh_suno_audio set valves: "
        '{"formats": "mp3,wav,flac,m4a,ogg,aac", "max_mb": 20.0}',
        "model owh-suno-style-writer create: base OR.google/gemini-4-carbon, filter owh_suno_audio",
    ]


def test_installed_is_a_noop():
    fn, valves, model = installed()
    assert not suno.plan_install(fn, valves, model, CONTENT, PROMPT).changes


def test_hash_change_and_drift_are_updates():
    fn, valves, model = installed()
    p = suno.plan_install(fn, valves, model, CONTENT + "# edit\n", PROMPT + " More.")
    assert [s[:2] for s in p.steps] == [
        ("function owh_suno_audio", "update"),
        ("model owh-suno-style-writer", "update"),
    ]
    model["is_active"] = False
    model["name"] = "Renamed"
    fn["meta"]["description"] = "edited in the UI"
    fn["name"] = "x"
    p = suno.plan_install(fn, valves, model, CONTENT, PROMPT)
    assert ("function owh_suno_audio", "update", "name, description") in p.steps
    assert ("model owh-suno-style-writer", "update", "name, inactive") in p.steps


def test_foreign_objects_raise():
    with pytest.raises(suno.Foreign, match="function owh_suno_audio"):
        suno.plan_install({"id": suno.FUNCTION_ID, "meta": {}}, None, None, CONTENT, PROMPT)
    with pytest.raises(suno.Foreign, match="model owh-suno-style-writer"):
        suno.plan_install(None, None, {"meta": {"owh": {"managed": "yes"}}}, CONTENT, PROMPT)


def test_model_form_marks_and_hashes():
    a, b = suno.model_form(PROMPT), suno.model_form(PROMPT + "!")
    assert suno.is_managed(a)
    assert a["meta"]["owh"]["sha256"] != b["meta"]["owh"]["sha256"]
    assert a["meta"]["capabilities"]["web_search"] is False
    assert a["base_model_id"] == "OR.google/gemini-4-carbon"


def test_remove_plans():
    fn, valves, model = installed()
    assert suno.plan_remove(fn, valves, model, None).lines() == [
        "model owh-suno-style-writer delete",
        "function owh_suno_audio delete",
    ]
    assert not suno.plan_remove(None, None, None, None).changes
    # Restoring an older OWH version that was switched on and global.
    prior_fn = {**fn, "content": "old", "is_global": True}
    p = suno.plan_remove(None, None, None, {"function": prior_fn, "valves": valves, "model": model})
    assert [s[1] for s in p.steps] == [
        "create",
        "create",
        "activate",
        "make global",
        "set valves",
    ]
    off = {**fn, "is_active": True}
    p = suno.plan_remove(
        off, valves, model, {"function": {**fn, "is_active": False}, "model": model}
    )
    assert [s[1] for s in p.steps] == ["deactivate"]


def test_status_report_all_good_and_all_bad():
    fn, valves, model = installed()
    r = suno.status_report(fn, valves, model, listed(), CONTENT, PROMPT, True)
    assert r["problems"] == []
    assert r["function"]["version"] == "1.0.0"

    bad_fn = {**fn, "meta": {}, "is_active": False, "is_global": True}
    bad_model = {**model, "meta": {}, "base_model_id": "qwen3:8b"}
    r = suno.status_report(bad_fn, {"max_mb": 1}, bad_model, [], CONTENT, PROMPT, False)
    text = "\n".join(r["problems"])
    for needle in (
        "not in the model list (run `apply`)",
        "function owh_suno_audio was not made by OWH",
        "is not active",
        "is global",
        "function owh_suno_audio differs from the repo",
        "valves differ",
        "model owh-suno-style-writer was not made by OWH",
        "is based on qwen3:8b",
        "does not have the owh_suno_audio filter",
        "model owh-suno-style-writer differs from the repo",
        "is not in the model list",
        "not on the web-search exclusion list",
    ):
        assert needle in text, needle


def test_snapshot_round_trip_and_validation(tmp_path):
    fn, valves, model = installed()
    before = {"function": fn, "valves": valves, "model": model}
    path = snapshot.save(
        tmp_path, {"kind": snapshot.SUNO, "webui_url": "http://127.0.0.1:1", "before": before}
    )
    assert snapshot.load(path)["before"] == before
    assert snapshot.all_paths(tmp_path, "http://127.0.0.1:1", snapshot.SUNO) == [path]
    assert snapshot.all_paths(tmp_path, "http://127.0.0.1:1", snapshot.WEB_SEARCH) == []
    data = json.loads(path.read_text())
    del data["before"]["model"]
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="complete suno snapshot"):
        snapshot.load(path)
