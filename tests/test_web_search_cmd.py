"""`owh-openrouter web-search on|off|status` and `remove` against the fake Open WebUI."""

import copy
import json
import stat

import pytest

from owh_openrouter import cli, webui
from tests.fakes.server import ADMIN_PASSWORD, FakeOpenWebUI


@pytest.fixture
def ws_env(env, tmp_path):
    """The fake set up like the live instance: rows on, rows off, image models, no-row models."""
    ui: FakeOpenWebUI = env.ui
    ui.local_models = ["qwen3:4b-instruct", "qwen3:8b", "nomic-embed-text", "pic-image"]
    ui.add_row(
        "qwen3:8b",
        {
            "defaultFeatureIds": ["web_search", "code_interpreter"],
            "capabilities": {"web_search": True},
        },
    )
    ui.add_row("qwen3-8b-web", {"defaultFeatureIds": ["web_search"]}, "qwen3:8b")
    ui.add_row("custom", {"defaultFeatureIds": ["code_interpreter"], "x": 1}, "qwen3:8b")
    ui.add_row("pic-image", {"capabilities": {"web_search": False}}, params={"system": "keep me"})
    ui.add_row(
        "local-image-x",
        {"defaultFeatureIds": ["image_generation"], "capabilities": {"web_search": False}},
        "qwen3:4b-instruct",
    )
    ui.add_row("gemma2:9b", {}, is_active=False)
    excl = tmp_path / "exclude.txt"
    excl.write_text("*-image\nlocal-image-*\n")
    env.exclude = str(excl)
    return env


def ws(env, *args):
    return env.run("web-search", *args, "--exclude", env.exclude)


def starts(env) -> dict[str, bool]:
    from owh_openrouter import websearch

    return {m["id"]: websearch.starts_on(websearch.effective_meta(m)) for m in env.ui._models()}


WANT_ON = {
    "qwen3:4b-instruct": True,
    "qwen3:8b": True,
    "nomic-embed-text": True,
    "pic-image": False,
    "qwen3-8b-web": True,
    "custom": True,
    "local-image-x": False,
}


def test_status_before(ws_env):
    before = copy.deepcopy(ws_env.ui.state)
    assert ws(ws_env, "status") == 0
    out = ws_env.out
    assert "global default defaultFeatureIds: None" in out
    assert "not as wanted (3): qwen3:4b-instruct, nomic-embed-text, custom" in out
    assert "custom" in out and "code_interpreter" in out
    assert ws_env.ui.writes() == ["/api/v1/auths/signin"]
    assert ws_env.ui.state == before


def test_status_json(ws_env):
    assert ws(ws_env, "status", "--json") == 0
    r = json.loads(ws_env.out)
    assert r["default_metadata"] == {}
    rows = {m["id"]: m for m in r["models"]}
    assert rows["pic-image"]["excluded"] and rows["pic-image"]["starts"] == "off"
    assert rows["qwen3:4b-instruct"]["own"] == "-"


def test_dry_run_writes_nothing(ws_env):
    before = copy.deepcopy(ws_env.ui.state)
    assert ws(ws_env, "on", "--dry-run") == 0
    assert "DEFAULT_MODEL_METADATA.defaultFeatureIds: None -> ['web_search']" in ws_env.out
    assert "model[custom].defaultFeatureIds" in ws_env.out
    assert "dry run: nothing written" in ws_env.out
    assert ws_env.ui.state == before
    assert not ws_env.snapshots()


def test_on_noop_off_on_remove(ws_env):
    ui = ws_env.ui
    before = copy.deepcopy(ui.state)
    assert starts(ws_env) != WANT_ON

    assert ws(ws_env, "on") == 0, ws_env.err
    assert starts(ws_env) == WANT_ON
    cfg = ui.state["models_config"]
    assert cfg["DEFAULT_MODEL_METADATA"] == {"defaultFeatureIds": ["web_search"]}
    for f in (
        "DEFAULT_MODELS",
        "DEFAULT_PINNED_MODELS",
        "MODEL_ORDER_LIST",
        "DEFAULT_MODEL_PARAMS",
    ):
        assert cfg[f] == before["models_config"][f]
    assert ui.state["rows"]["custom"]["meta"] == {
        "defaultFeatureIds": ["code_interpreter", "web_search"],
        "x": 1,
    }
    # Image models and models already right are never written.
    updates = [json.loads(r["body"])["id"] for r in ui.requests if r["path"].endswith("/update")]
    assert updates == ["custom"]
    assert ui.state["rows"]["pic-image"] == before["rows"]["pic-image"]
    snaps = ws_env.snapshots()
    assert len(snaps) == 1 and stat.S_IMODE(snaps[0].stat().st_mode) == 0o600
    s = ws_env.snapshot()
    assert s["kind"] == "web_search" and s["webui_url"] == ui.url
    assert s["before"] == {
        "default_metadata": {},
        "models": {"custom": {"defaultFeatureIds": ["code_interpreter"], "x": 1}},
    }
    assert "web-search ok" in ws_env.log

    # A model pulled into Ollama later starts on with no re-run.
    ui.local_models.append("new-model:latest")
    assert starts(ws_env)["new-model:latest"] is True

    state_on = copy.deepcopy(ui.state)
    n = len(ui.requests)
    assert ws(ws_env, "on") == 0
    assert "already on by default; nothing written" in ws_env.out
    assert [r["path"] for r in ui.requests[n:] if r["method"] == "POST"] == ["/api/v1/auths/signin"]
    assert ui.state == state_on and len(ws_env.snapshots()) == 1

    assert ws(ws_env, "off") == 0, ws_env.err
    assert ui.state["models_config"] == before["models_config"]
    assert ui.state["rows"] == before["rows"]
    assert "web-search defaults restored" in ws_env.out
    assert ws(ws_env, "off") == 0 and "nothing to restore" in ws_env.out

    assert ws(ws_env, "on") == 0
    assert len(ws_env.snapshots()) == 2
    assert ws_env.run("remove") == 0, ws_env.err
    assert "web-search defaults restored" in ws_env.out
    assert ui.state["models_config"] == before["models_config"]
    assert ui.state["rows"] == before["rows"]


def test_remove_after_apply_and_web_search(ws_env):
    ws_env.store_key()
    ui = ws_env.ui
    before = copy.deepcopy(ui.state)
    assert ws_env.run("apply") == 0, ws_env.err
    assert ws(ws_env, "on") == 0, ws_env.err
    assert starts(ws_env)["OR.vendor/model-a"] is True
    assert ws_env.run("remove") == 0, ws_env.err
    out = ws_env.out
    # Phase 07b order: Suno first, then web search, then the connection (ADR-0029).
    assert out.index("restoring the web-search") < out.index("restoring the connection")
    assert ui.state == before


def test_off_without_snapshot_refuses(ws_env):
    assert ws(ws_env, "off") == 3
    assert "no web-search snapshot" in ws_env.err


def test_remove_without_any_snapshot_refuses(ws_env):
    assert ws_env.run("remove") == 3
    assert "nothing to restore" in ws_env.err


def test_remove_rejects_a_web_search_snapshot_as_apply_snapshot(ws_env):
    assert ws(ws_env, "on") == 0
    path = ws_env.snapshots()[0]
    assert ws_env.run("remove", "--snapshot", str(path)) == 1
    assert "is a web-search snapshot" in ws_env.err


def test_snapshot_of_another_webui_is_not_used(ws_env):
    assert ws(ws_env, "on") == 0
    p = ws_env.snapshots()[0]
    data = json.loads(p.read_text())
    data["webui_url"] = "http://127.0.0.1:18080"
    p.write_text(json.dumps(data))
    assert ws(ws_env, "off") == 3


def test_on_fails_cleanly_when_the_config_write_fails(ws_env):
    before = copy.deepcopy(ws_env.ui.state)
    ws_env.ui.fail[("POST", "/api/v1/configs/models")] = 500
    assert ws(ws_env, "on") == 4
    assert "nothing changed" in ws_env.err
    assert ws_env.ui.state == before


def test_on_partial_failure_is_exit_5_and_off_restores(ws_env):
    before = copy.deepcopy(ws_env.ui.state)
    ws_env.ui.fail[("POST", "/api/v1/models/model/update")] = 500
    assert ws(ws_env, "on") == 5
    assert "web-search off" in ws_env.err
    del ws_env.ui.fail[("POST", "/api/v1/models/model/update")]
    assert ws(ws_env, "off") == 0
    assert ws_env.ui.state["models_config"] == before["models_config"]
    assert ws_env.ui.state["rows"] == before["rows"]


def test_on_verification_catches_an_unexpected_result(ws_env, monkeypatch):
    # The server accepts the write but keeps the old value (as a broken upgrade might).
    orig = ws_env.ui.route

    def ignore_config_posts(method, path, body, req):
        if method == "POST" and path == "/api/v1/configs/models":
            return 200, ws_env.ui.state["models_config"]
        return orig(method, path, body, req)

    monkeypatch.setattr(ws_env.ui, "route", ignore_config_posts)
    assert ws(ws_env, "on") == 5
    assert "does not show the expected result" in ws_env.err
    assert "DEFAULT_MODEL_METADATA is {}" in ws_env.err


def test_missing_exclusion_file(ws_env, tmp_path):
    assert ws_env.run("web-search", "status", "--exclude", str(tmp_path / "nope")) == 1
    assert "exclusion list" in ws_env.err


def test_wrong_password(ws_env):
    ws_env.answers["password"] = "nope"
    assert ws(ws_env, "on") == 4
    assert "wrong e-mail or password" in ws_env.err
    assert ADMIN_PASSWORD not in "".join(ws_env.all_output)


def test_usage():
    with pytest.raises(SystemExit) as e:
        cli.main(["web-search", "maybe"])
    assert e.value.code == 2
    a = cli.build_parser().parse_args(["web-search", "on", "--dry-run", "--email", "x"])
    assert (a.action, a.dry_run, a.email) == ("on", True, "x")


# --- the client calls ------------------------------------------------------------------------


def test_update_models_config_refuses_a_partial_body():
    with pytest.raises(ValueError, match="DEFAULT_PINNED_MODELS"):
        webui.WebUI("http://127.0.0.1:1").update_models_config(
            {"DEFAULT_MODELS": "", "MODEL_ORDER_LIST": [], "DEFAULT_MODEL_METADATA": {}}
        )


def test_client_against_the_fake(ws_env):
    ui = webui.WebUI(ws_env.ui.url, 5)
    ui.signin(ws_env.ui.email, ADMIN_PASSWORD)
    cfg = ui.get_models_config()
    assert cfg["DEFAULT_PINNED_MODELS"] == "pinned-model"
    assert ui.get_model("nope") is None
    row = ui.get_model("pic-image")
    assert row["params"] == {"system": "keep me"}
    ui.update_model(row, {"capabilities": {"web_search": False}, "d": 1})
    assert ws_env.ui.state["rows"]["pic-image"]["params"] == {"system": "keep me"}
    assert ws_env.ui.state["rows"]["pic-image"]["meta"]["d"] == 1
    sent = json.loads(ws_env.ui.requests[-1]["body"])
    assert set(sent) == {"id", "base_model_id", "name", "meta", "params"}  # no is_active
    from owh_openrouter import net

    with pytest.raises(net.HttpError, match="no write access"):
        ui.update_model({**row, "write_access": False}, {})
    ws_env.ui.state["models_config"].pop("MODEL_ORDER_LIST")
    with pytest.raises(net.HttpError, match="missing fields"):
        ui.get_models_config()
