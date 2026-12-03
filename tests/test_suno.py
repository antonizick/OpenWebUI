"""Pure plan and status logic of `owh_openrouter.suno`, and the `suno` snapshot kind."""

from __future__ import annotations

import copy
import json

import pytest

from owh_openrouter import cli, snapshot, suno

CONTENT = '"""\ntitle: t\nversion: 1.0.0\n"""\nclass Filter: pass\n'
STYLE, LYRIC = suno.MODEL_ID, suno.LYRIC_ID
PROMPTS = {STYLE: "Listen and write a Suno style.", LYRIC: "Write an original lyric."}
ALL_EXCLUDED = {STYLE: True, LYRIC: True}


def installed() -> tuple[dict, dict, dict]:
    form = suno.function_form(CONTENT)
    fn = {**form, "is_active": True, "is_global": False, "meta": {**form["meta"]}}
    fn["meta"]["manifest"] = {"version": "1.0.0"}
    models = {sp.id: copy.deepcopy(suno.model_form(sp, PROMPTS[sp.id])) for sp in suno.SPECS}
    return fn, dict(suno.VALVES), models


def none() -> dict:
    return {STYLE: None, LYRIC: None}


def listed(*extra: str) -> list[dict]:
    ids = [suno.BASE_MODEL, suno.LYRIC_BASE, STYLE, LYRIC, *extra]
    return [{"id": i} for i in ids]


def test_fresh_install_plan():
    p = suno.plan_install(None, None, none(), CONTENT, PROMPTS)
    assert p.lines() == [
        "function owh_suno_audio create",
        "function owh_suno_audio activate",
        "function owh_suno_audio set valves: "
        '{"formats": "mp3,wav,flac,m4a,ogg,aac", "max_mb": 20.0}',
        "model owh-suno-style-writer create: base OR.google/gemini-4-carbon, filter owh_suno_audio",
        "model owh-suno-lyric-writer create: base OR.deepseek/deepseek-v4.1-flash-1017, no filter",
    ]
    assert set(p.model_forms) == {STYLE, LYRIC}


def test_installed_is_a_noop():
    fn, valves, models = installed()
    assert not suno.plan_install(fn, valves, models, CONTENT, PROMPTS).changes


def test_from_the_07b_state_only_the_lyric_writer_and_the_prompt_change():
    """07b left the function and Style Writer; 07c edits Style Writer's prompt."""
    fn, valves, models = installed()
    models[LYRIC] = None
    prompts = {**PROMPTS, STYLE: PROMPTS[STYLE] + "\n- Vocal phrasing"}
    p = suno.plan_install(fn, valves, models, CONTENT, prompts)
    assert p.lines() == [
        "model owh-suno-style-writer update: system prompt, meta.owh",
        "model owh-suno-lyric-writer create: base OR.deepseek/deepseek-v4.1-flash-1017, no filter",
    ]


def test_update_of_one_model_only():
    fn, valves, models = installed()
    models[LYRIC]["meta"]["capabilities"]["web_search"] = True
    p = suno.plan_install(fn, valves, models, CONTENT, PROMPTS)
    assert p.lines() == ["model owh-suno-lyric-writer update: meta.capabilities"]


def test_hash_change_and_drift_are_updates():
    fn, valves, models = installed()
    prompts = {**PROMPTS, STYLE: PROMPTS[STYLE] + " More."}
    p = suno.plan_install(fn, valves, models, CONTENT + "# edit\n", prompts)
    assert [s[:2] for s in p.steps] == [
        ("function owh_suno_audio", "update"),
        ("model owh-suno-style-writer", "update"),
    ]
    model = models[STYLE]
    model["is_active"] = False
    model["name"] = "Renamed"
    fn["meta"]["description"] = "edited in the UI"
    fn["name"] = "x"
    p = suno.plan_install(fn, valves, models, CONTENT, PROMPTS)
    assert ("function owh_suno_audio", "update", "name, description") in p.steps
    assert ("model owh-suno-style-writer", "update", "name, inactive") in p.steps


def test_foreign_objects_raise():
    with pytest.raises(suno.Foreign, match="function owh_suno_audio"):
        suno.plan_install({"id": suno.FUNCTION_ID, "meta": {}}, None, none(), CONTENT, PROMPTS)
    for mid in (STYLE, LYRIC):
        models = {**none(), mid: {"meta": {"owh": {"managed": "yes"}}}}
        with pytest.raises(suno.Foreign, match=f"model {mid}"):
            suno.plan_install(None, None, models, CONTENT, PROMPTS)


def test_model_forms_mark_hash_and_capabilities():
    a, b = suno.model_form(suno.STYLE, "p"), suno.model_form(suno.STYLE, "p!")
    assert suno.is_managed(a)
    assert a["meta"]["owh"]["sha256"] != b["meta"]["owh"]["sha256"]
    assert a["meta"]["capabilities"]["web_search"] is False
    assert a["base_model_id"] == "OR.google/gemini-4-carbon"
    assert a["meta"]["filterIds"] == ["owh_suno_audio"]

    lyr = suno.model_form(suno.LYRIC, "p")
    assert lyr["id"] == "owh-suno-lyric-writer" and lyr["name"] == "Suno Lyric Writer"
    assert lyr["base_model_id"] == suno.LYRIC_BASE
    assert lyr["meta"]["filterIds"] == []
    assert lyr["meta"]["defaultFeatureIds"] == []
    caps = lyr["meta"]["capabilities"]
    assert set(caps) == {
        "file_upload",
        "file_context",
        "builtin_tools",
        "web_search",
        "image_generation",
        "code_interpreter",
    }
    assert not any(caps.values())


def test_style_writer_hash_is_unchanged_by_the_refactor():
    """The 07b form, rebuilt by hand: only a prompt edit may move Style Writer's hash."""
    meta = {
        "description": suno.MODEL_DESCRIPTION,
        "capabilities": dict(suno.CAPABILITIES),
        "defaultFeatureIds": [],
        "filterIds": [suno.FUNCTION_ID],
    }
    params = {"system": "p"}
    want = suno.digest(suno.BASE_MODEL, suno.MODEL_NAME, meta, params)
    assert suno.model_form(suno.STYLE, "p")["meta"]["owh"]["sha256"] == want


def test_remove_plans():
    fn, valves, models = installed()
    assert suno.plan_remove(fn, valves, models, None).lines() == [
        "model owh-suno-style-writer delete",
        "model owh-suno-lyric-writer delete",
        "function owh_suno_audio delete",
    ]
    assert not suno.plan_remove(None, None, none(), None).changes
    # Restoring an older OWH version that was switched on and global.
    prior_fn = {**fn, "content": "old", "is_global": True}
    before = {"function": prior_fn, "valves": valves, "model": models[STYLE]}
    p = suno.plan_remove(None, None, none(), before)
    assert [s[1] for s in p.steps] == [
        "create",
        "create",
        "activate",
        "make global",
        "set valves",
    ]
    off = {**fn, "is_active": True}
    p = suno.plan_remove(
        off,
        valves,
        {**models, LYRIC: None},
        {"function": {**fn, "is_active": False}, "model": models[STYLE]},
    )
    assert [s[1] for s in p.steps] == ["deactivate"]


def test_remove_with_a_07b_snapshot_deletes_the_lyric_writer():
    """An old snapshot has no `lyric_model`: it did not exist, so remove deletes it."""
    fn, valves, models = installed()
    old_style = copy.deepcopy(models[STYLE])
    old_style["params"]["system"] = "the 07b prompt"
    before = {"function": fn, "valves": valves, "model": old_style}
    p = suno.plan_remove(fn, valves, models, before)
    assert p.lines() == [
        "model owh-suno-style-writer update: restore the prior version",
        "model owh-suno-lyric-writer delete",
    ]
    assert p.model_forms[STYLE]["params"]["system"] == "the 07b prompt"
    # A 07c snapshot that held a prior Lyric Writer restores it.
    prior = copy.deepcopy(models[LYRIC])
    prior["params"]["system"] = "older lyric prompt"
    p = suno.plan_remove(fn, valves, {**models, LYRIC: None}, {**before, "lyric_model": prior})
    assert ("model owh-suno-lyric-writer", "create", "restore the prior version") in p.steps


def test_remove_leaves_a_foreign_lyric_writer_alone():
    fn, valves, models = installed()
    models[LYRIC] = {"id": LYRIC, "meta": {}}
    p = suno.plan_remove(fn, valves, models, None)
    assert "model owh-suno-lyric-writer was not made by OWH; left alone" in p.notes
    assert [s[0] for s in p.steps] == ["model owh-suno-style-writer", "function owh_suno_audio"]


def test_status_report_all_good_and_all_bad():
    fn, valves, models = installed()
    r = suno.status_report(fn, valves, models, listed(), CONTENT, PROMPTS, ALL_EXCLUDED)
    assert r["problems"] == []
    assert r["function"]["version"] == "1.0.0"
    assert r["models"][LYRIC]["filters"] == [] and r["models"][LYRIC]["capabilities_on"] == []
    assert r["models"][STYLE]["filters"] == ["owh_suno_audio"]

    bad_fn = {**fn, "meta": {}, "is_active": False, "is_global": True}
    bad = {
        STYLE: {**models[STYLE], "meta": {}, "base_model_id": "qwen3:8b"},
        LYRIC: {
            **models[LYRIC],
            "meta": {"filterIds": ["owh_suno_audio"], "capabilities": {"file_context": True}},
        },
    }
    r = suno.status_report(bad_fn, {"max_mb": 1}, bad, [], CONTENT, PROMPTS, {})
    text = "\n".join(r["problems"])
    for needle in (
        "OR.google/gemini-4-carbon is not in the model list (run `apply`)",
        "OR.deepseek/deepseek-v4.1-flash-1017 is not in the model list (run `apply`)",
        "function owh_suno_audio was not made by OWH",
        "is not active",
        "is global",
        "function owh_suno_audio differs from the repo",
        "valves differ",
        "model owh-suno-style-writer was not made by OWH",
        "is based on qwen3:8b",
        "model owh-suno-style-writer must have the owh_suno_audio filter (has none)",
        "model owh-suno-lyric-writer must have no filter (has ['owh_suno_audio'])",
        "model owh-suno-style-writer differs from the repo",
        "model owh-suno-lyric-writer differs from the repo",
        "model owh-suno-lyric-writer is not in the model list",
        "owh-suno-style-writer is not on the web-search exclusion list",
        "owh-suno-lyric-writer is not on the web-search exclusion list",
    ):
        assert needle in text, needle
    assert r["models"][LYRIC]["capabilities_on"] == ["file_context"]

    r = suno.status_report(None, None, none(), listed(), CONTENT, PROMPTS, ALL_EXCLUDED)
    assert r["models"] == {STYLE: None, LYRIC: None}
    assert "model owh-suno-lyric-writer is not installed" in r["problems"]


@pytest.mark.parametrize("with_lyric", [True, False])
def test_snapshot_round_trip_and_validation(tmp_path, with_lyric):
    fn, valves, models = installed()
    before = {"function": fn, "valves": valves, "model": models[STYLE]}
    if with_lyric:
        before["lyric_model"] = None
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


def test_prompt_files():
    style = cli.SUNO_PROMPT.read_text().strip()
    lyric = cli.SUNO_LYRIC_PROMPT.read_text().strip()
    assert style and lyric
    assert "- Vocal phrasing:" in style
    for stage in ("Stage 0", "Stage 1", "Stage 2", "Stage 3", "Stage 4", "Stage 5"):
        assert stage in lyric, stage
    assert "These scores are my own judgment, not measurements." in lyric
    assert "Never name artists, bands, songs, albums or labels" in lyric
    assert "I don't see a Suno style yet" in lyric  # the no-style fallback
    assert "Never invent a style" in lyric
    assert "pick by ear" in lyric
    assert "Original lyrics only" in lyric
    # The walk-through rules (Nick's live feedback, 2026-12-03): one stage per reply, explicit
    # approval to move on, a status line, a gate line, and stepping back at any time.
    assert "One stage per reply" in lyric
    assert "Move forward only on explicit approval" in lyric
    assert "Status line first" in lyric and 'starts with "Next:"' in lyric
    assert "Going back is always allowed" in lyric and "↺" in lyric
