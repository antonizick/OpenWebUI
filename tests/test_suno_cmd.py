"""`owh-openrouter suno install|remove|status` and the global `remove`, against the fakes."""

from __future__ import annotations

import copy
import json
import stat

import pytest

from owh_openrouter import cli, snapshot, suno, websearch
from tests.fakes.server import FakeOpenWebUI


@pytest.fixture
def sn_env(env, tmp_path):
    """Carbon known to the fake OpenRouter and on the allowlist; `apply` already run."""
    env.orr.models.append(
        {
            "id": suno.CARBON,
            "name": "Google: Gemini 4 Carbon",
            "context_length": 1_048_576,
            "pricing": {"prompt": "0.000004", "completion": "0.00002"},
        }
    )
    env.orr.models.append(
        {
            "id": suno.LYRIC_UPSTREAM,
            "name": "DeepSeek: DeepSeek V4.1 Flash",
            "context_length": 1_048_576,
            "pricing": {"prompt": "0.000000038", "completion": "0.0000005"},
        }
    )
    env.allowlist.write_text(
        env.allowlist.read_text() + suno.CARBON + "\n" + suno.LYRIC_UPSTREAM + "\n"
    )
    env.store_key()
    env.pristine = copy.deepcopy(env.ui.state)
    assert env.run("apply") == 0, env.err
    return env


def sn(env, *args):
    return env.run("suno", *args)


def test_install_noop_status(sn_env):
    ui: FakeOpenWebUI = sn_env.ui
    assert sn(sn_env, "install") == 0, sn_env.err
    assert "function owh_suno_audio create" in sn_env.out
    assert "model owh-suno-style-writer create" in sn_env.out
    assert "model owh-suno-lyric-writer create: base OR.deepseek" in sn_env.out
    assert 'switch the same chat to "Suno Lyric Writer"' in sn_env.out

    fn = ui.state["functions"][suno.FUNCTION_ID]
    assert fn["type"] == "filter" and fn["is_active"] and not fn["is_global"]
    assert fn["content"] == cli.SUNO_FUNCTION.read_text()
    assert fn["meta"]["manifest"]["version"] == "1.0.1"
    assert suno.is_managed(fn)
    assert ui.state["valves"][suno.FUNCTION_ID] == suno.VALVES

    row = ui.state["rows"][suno.MODEL_ID]
    assert row["base_model_id"] == "OR.google/gemini-4-carbon"
    assert row["name"] == "Suno Style Writer"
    assert row["meta"]["filterIds"] == ["owh_suno_audio"]
    assert row["meta"]["defaultFeatureIds"] == []
    caps = row["meta"]["capabilities"]
    assert caps["file_upload"] and caps["file_context"]
    assert not (caps["web_search"] or caps["image_generation"] or caps["code_interpreter"])
    assert caps["builtin_tools"] is False
    assert row["params"]["system"] == cli.SUNO_PROMPT.read_text().strip()
    assert suno.is_managed(row)

    lyr = ui.state["rows"][suno.LYRIC_ID]
    assert lyr["base_model_id"] == suno.LYRIC_BASE
    assert lyr["name"] == "Suno Lyric Writer"
    assert lyr["meta"]["filterIds"] == []
    assert lyr["meta"]["defaultFeatureIds"] == []
    assert not any(lyr["meta"]["capabilities"].values())
    assert lyr["params"]["system"] == cli.SUNO_LYRIC_PROMPT.read_text().strip()
    assert suno.is_managed(lyr)

    # Idempotent: a second run reads only.
    writes = len(ui.writes())
    assert sn(sn_env, "install") == 0
    assert "already up to date; nothing written" in sn_env.out
    assert ui.writes()[writes:] == ["/api/v1/auths/signin"]

    assert sn(sn_env, "status") == 0
    out = sn_env.out
    assert "installed as the repo defines them" in out
    assert "version 1.0.1, active, not global, OWH-managed, matches the repo" in out
    assert (
        "filter owh_suno_audio, capabilities on: file_context, file_upload, web search excluded"
        in out
    )
    assert "(Suno Lyric Writer): base OR.deepseek/deepseek-v4.1-flash-1017, filter none, " in out
    assert "capabilities on: none, web search excluded, OWH-managed, matches the repo" in out
    assert "suno snapshots: 1" in out


def test_status_json_and_web_search_status(sn_env):
    assert sn(sn_env, "status", "--json") == 0
    r = json.loads(sn_env.out)
    assert r["function"] is None
    assert r["models"] == {suno.MODEL_ID: None, suno.LYRIC_ID: None}
    assert "function owh_suno_audio is not installed" in r["problems"]
    assert sn(sn_env, "install") == 0
    assert sn(sn_env, "status", "--json") == 0
    r = json.loads(sn_env.out)
    assert r["problems"] == [] and r["carbon_listed"] and r["lyric_base_listed"]
    assert r["models"][suno.LYRIC_ID]["listed"]
    # The Suno model never starts with web search on, and `on` never edits it.
    assert sn_env.run("web-search", "on") == 0, sn_env.err
    models = {m["id"]: m for m in sn_env.ui._models()}
    assert not websearch.starts_on(websearch.effective_meta(models[suno.MODEL_ID]))
    assert not websearch.starts_on(websearch.effective_meta(models[suno.LYRIC_ID]))
    assert websearch.starts_on(websearch.effective_meta(models[suno.BASE_MODEL]))
    assert sn_env.run("web-search", "status") == 0
    assert "every non-image model starts with web search on" in sn_env.out


def test_dry_run_writes_nothing(sn_env):
    before = copy.deepcopy(sn_env.ui.state)
    assert sn(sn_env, "install", "--dry-run") == 0
    assert "dry run: nothing written" in sn_env.out
    assert "model owh-suno-style-writer create" in sn_env.out
    assert sn_env.ui.state == before
    assert not snapshot.all_paths(sn_env.state, kind=snapshot.SUNO)


def test_snapshot_is_private_and_holds_the_prior_state(sn_env):
    assert sn(sn_env, "install") == 0
    paths = snapshot.all_paths(sn_env.state, sn_env.ui.url, snapshot.SUNO)
    assert len(paths) == 1
    assert stat.S_IMODE(paths[0].stat().st_mode) == 0o600
    data = snapshot.load(paths[0])
    assert data["kind"] == "suno"
    assert data["before"] == {"function": None, "valves": None, "model": None, "lyric_model": None}


def test_update_when_the_prompt_or_filter_changes(sn_env, tmp_path, monkeypatch):
    assert sn(sn_env, "install") == 0
    prompt = tmp_path / "prompt.md"
    prompt.write_text("A different prompt.\n")
    monkeypatch.setattr(cli, "SUNO_PROMPT", prompt)
    assert sn(sn_env, "install") == 0, sn_env.err
    assert "model owh-suno-style-writer update: system prompt, meta.owh" in sn_env.out
    assert sn_env.ui.state["rows"][suno.MODEL_ID]["params"]["system"] == "A different prompt."

    fn_src = tmp_path / "owh_suno_audio.py"
    fn_src.write_text(cli.SUNO_FUNCTION.read_text().replace("version: 1.0.1", "version: 1.0.2"))
    monkeypatch.setattr(cli, "SUNO_FUNCTION", fn_src)
    assert sn(sn_env, "install") == 0, sn_env.err
    assert "function owh_suno_audio update: content" in sn_env.out
    fn = sn_env.ui.state["functions"][suno.FUNCTION_ID]
    assert fn["meta"]["manifest"]["version"] == "1.0.2"
    assert sn(sn_env, "install") == 0 and "nothing written" in sn_env.out


def test_repairs_a_function_switched_off_or_made_global(sn_env):
    assert sn(sn_env, "install") == 0
    fn = sn_env.ui.state["functions"][suno.FUNCTION_ID]
    fn["is_active"], fn["is_global"] = False, True
    sn_env.ui.state["valves"][suno.FUNCTION_ID] = {"max_mb": 5}
    assert sn(sn_env, "status") == 0
    assert "INACTIVE, GLOBAL" in sn_env.out
    assert sn(sn_env, "install") == 0, sn_env.err
    assert fn["is_active"] and not fn["is_global"]
    assert sn_env.ui.state["valves"][suno.FUNCTION_ID] == suno.VALVES


@pytest.mark.parametrize("what", ["function", "model", "lyric"])
def test_a_foreign_object_with_the_same_id_is_refused(sn_env, what):
    ui = sn_env.ui
    if what == "function":
        ui.state["functions"][suno.FUNCTION_ID] = {
            "id": suno.FUNCTION_ID,
            "name": "someone's",
            "type": "filter",
            "content": "class Filter: pass",
            "meta": {"description": "not OWH"},
            "is_active": True,
            "is_global": False,
        }
    else:
        mid = suno.MODEL_ID if what == "model" else suno.LYRIC_ID
        ui.add_row(mid, {"description": "not OWH"}, "qwen3:8b")
    before = copy.deepcopy(ui.state)
    assert sn(sn_env, "install") == 3
    assert "was not made by OWH" in sn_env.err
    assert ui.state == before
    # ...and remove leaves it alone too.
    assert sn(sn_env, "remove") == 0
    assert "was not made by OWH; left alone" in sn_env.out
    assert ui.state == before


def test_install_needs_carbon_in_the_model_list(env):
    env.store_key()
    assert env.run("apply") == 0
    assert sn(env, "install") == 1
    assert "run `owh-openrouter apply` first" in env.err
    assert env.ui.state["functions"] == {}


def test_install_needs_the_lyric_base_in_the_model_list(sn_env):
    sn_env.allowlist.write_text(sn_env.allowlist.read_text().replace(suno.LYRIC_UPSTREAM, ""))
    assert sn_env.run("apply") == 0, sn_env.err
    assert sn(sn_env, "install") == 1
    assert f"add {suno.LYRIC_UPSTREAM} to the allowlist" in sn_env.err
    assert sn_env.ui.state["functions"] == {}


def test_install_needs_the_model_on_the_exclusion_list(sn_env, tmp_path):
    excl = tmp_path / "x.txt"
    excl.write_text("*-image\n")
    assert sn(sn_env, "install", "--exclude", str(excl)) == 1
    assert "not on the web-search exclusion list" in sn_env.err


def test_shipped_exclusion_list_matches_the_suno_model():
    patterns = websearch.load_patterns(cli.REPO_WS_EXCLUDE)
    assert websearch.is_excluded("owh-suno-style-writer", patterns)
    assert websearch.is_excluded("owh-suno-lyric-writer", patterns)
    assert not websearch.is_excluded(suno.LYRIC_BASE, patterns)
    assert not websearch.is_excluded("OR.google/gemini-4-carbon", patterns)


def test_partial_failure_is_exit_5(sn_env):
    sn_env.ui.fail[("POST", "/api/v1/models/create")] = 500
    assert sn(sn_env, "install") == 5
    assert "suno remove" in sn_env.err
    assert suno.FUNCTION_ID in sn_env.ui.state["functions"]
    sn_env.ui.fail.clear()
    assert sn(sn_env, "remove") == 0, sn_env.err
    assert sn_env.ui.state["functions"] == {}


def test_failure_before_any_write_is_exit_4(sn_env):
    sn_env.ui.fail[("POST", "/api/v1/functions/create")] = 500
    assert sn(sn_env, "install") == 4
    assert "nothing changed" in sn_env.err


def test_suno_remove_restores_exactly(sn_env):
    ui = sn_env.ui
    before = copy.deepcopy(ui.state)
    assert sn(sn_env, "install") == 0
    assert sn(sn_env, "remove") == 0, sn_env.err
    assert "model owh-suno-style-writer delete" in sn_env.out
    assert out_order(sn_env.out, "model owh-suno-style-writer delete", "function owh_suno_audio")
    assert out_order(sn_env.out, "model owh-suno-lyric-writer delete", "function owh_suno_audio")
    assert ui.state == before
    assert sn(sn_env, "remove") == 0  # again: nothing to do
    assert "nothing to remove" in sn_env.out
    assert sn(sn_env, "install") == 0  # and back again
    assert suno.MODEL_ID in ui.state["rows"]


def test_suno_remove_without_snapshot_still_removes_owh_objects(sn_env):
    assert sn(sn_env, "install") == 0
    for p in snapshot.all_paths(sn_env.state, kind=snapshot.SUNO):
        p.unlink()
    assert sn(sn_env, "remove") == 0
    assert sn_env.ui.state["functions"] == {} and suno.MODEL_ID not in sn_env.ui.state["rows"]
    assert suno.LYRIC_ID not in sn_env.ui.state["rows"]


def test_global_remove_undoes_everything_in_order(sn_env):
    ui = sn_env.ui
    assert sn(sn_env, "install") == 0
    assert sn_env.run("web-search", "on") == 0
    assert sn_env.run("remove") == 0, sn_env.err
    out = sn_env.out
    assert out_order(out, "model owh-suno-style-writer delete", "restoring the web-search")
    assert out_order(out, "model owh-suno-lyric-writer delete", "restoring the web-search")
    assert out_order(out, "restoring the web-search", "restoring the connection")
    assert ui.state == sn_env.pristine


def test_remove_restores_an_earlier_owh_version(sn_env):
    """If the earliest snapshot holds an older OWH install, remove puts that back."""
    ui = sn_env.ui
    assert sn(sn_env, "install") == 0
    old_fn = copy.deepcopy(ui.state["functions"][suno.FUNCTION_ID])
    old_row = copy.deepcopy(ui.state["rows"][suno.MODEL_ID])
    for p in snapshot.all_paths(sn_env.state, kind=snapshot.SUNO):
        p.unlink()
    snapshot.save(
        sn_env.state,
        {
            "kind": snapshot.SUNO,
            "webui_url": ui.url,
            "before": {"function": old_fn, "valves": dict(suno.VALVES), "model": old_row},
        },
    )
    ui.state["rows"][suno.MODEL_ID]["params"]["system"] = "changed later"
    ui.state["functions"][suno.FUNCTION_ID]["is_active"] = False
    del ui.state["functions"][suno.FUNCTION_ID]
    assert sn(sn_env, "remove") == 0, sn_env.err
    assert ui.state["rows"][suno.MODEL_ID]["params"]["system"] == old_row["params"]["system"]
    fn = ui.state["functions"][suno.FUNCTION_ID]
    assert fn["content"] == old_fn["content"] and fn["is_active"]
    assert ui.state["valves"][suno.FUNCTION_ID] == suno.VALVES
    # The 07b-style snapshot has no lyric_model: the Lyric Writer did not exist, so it goes.
    assert suno.LYRIC_ID not in ui.state["rows"]


def test_07b_install_and_snapshot_upgrade_then_undo_to_pristine(sn_env, tmp_path, monkeypatch):
    """The live path: a 07b install (one model, old prompt, old snapshot) gets the 07c install,
    and both `suno remove` and the global `remove` still go back to the pre-07b state."""
    ui = sn_env.ui
    pre_suno = copy.deepcopy(ui.state)
    real_prompt = cli.SUNO_PROMPT
    old_prompt = tmp_path / "old.md"
    old_prompt.write_text(cli.SUNO_PROMPT.read_text().replace("   - Vocal phrasing", "   - x"))
    monkeypatch.setattr(cli, "SUNO_PROMPT", old_prompt)
    assert sn(sn_env, "install") == 0
    # Make it look exactly like 07b left it: no Lyric Writer, a snapshot without lyric_model.
    ui.state["rows"].pop(suno.LYRIC_ID)
    [path] = snapshot.all_paths(sn_env.state, kind=snapshot.SUNO)
    data = json.loads(path.read_text())
    del data["before"]["lyric_model"]
    path.write_text(json.dumps(data))
    monkeypatch.setattr(cli, "SUNO_PROMPT", real_prompt)

    assert sn(sn_env, "install", "--dry-run") == 0
    assert sn_env.out.count(" create") == 1 and "model owh-suno-lyric-writer create" in sn_env.out
    assert "model owh-suno-style-writer update: system prompt, meta.owh" in sn_env.out
    assert sn(sn_env, "install") == 0, sn_env.err
    assert sn(sn_env, "install") == 0 and "nothing written" in sn_env.out
    assert len(snapshot.all_paths(sn_env.state, kind=snapshot.SUNO)) == 2

    assert sn(sn_env, "remove") == 0, sn_env.err
    assert ui.state == pre_suno
    assert sn(sn_env, "install") == 0
    assert sn_env.run("remove") == 0, sn_env.err
    assert ui.state == sn_env.pristine


def test_unknown_action_is_usage_error(sn_env):
    with pytest.raises(SystemExit) as e:
        cli.main(["suno", "purge"])
    assert e.value.code == 2


def out_order(out: str, first: str, second: str) -> bool:
    return first in out and second in out and out.index(first) < out.index(second)
