"""Phase 07a rehearsal on the throwaway testbed (the live image, v0.13.5 on 2026-12-02).

`web-search on` -> no-op re-run -> `status` -> a model added afterwards inherits it ->
`off` restores byte-for-byte -> `on` again -> `remove` restores everything. Runs only with
OWH_TESTBED=1 (`make test-testbed`); always removes the testbed at the end.
"""

from __future__ import annotations

import getpass
import json
import os
import subprocess

import pytest

from owh_openrouter import cli, net, websearch
from tests.integration.test_testbed import ADMIN, CONTAINER, PASS_FILE, ROOT, URL, run_testbed

pytestmark = [
    pytest.mark.testbed,
    pytest.mark.skipif(os.environ.get("OWH_TESTBED") != "1", reason="set OWH_TESTBED=1"),
]
EXCLUDE = ROOT / "config" / "web-search-exclude.txt"
ROWS_SQL = (
    "import json, sqlite3; "
    "c = sqlite3.connect('file:/app/backend/data/webui.db?mode=ro', uri=True); "
    "print(json.dumps({"
    "'config': c.execute('SELECT key, value FROM config ORDER BY key').fetchall(),"
    " 'model': c.execute('SELECT id, base_model_id, name, meta, params, is_active, user_id"
    " FROM model ORDER BY id').fetchall(),"
    " 'grants': c.execute(\"SELECT * FROM access_grant WHERE resource_type = 'model'"
    ' ORDER BY resource_id").fetchall()}))'
)
WS_KEYS = (websearch.DFI, websearch.CAPS)


def db() -> dict:
    out = subprocess.run(
        ["docker", "exec", CONTAINER, "python3", "-c", ROWS_SQL],
        check=True,
        capture_output=True,
        text=True,
        timeout=60,
    ).stdout
    data = json.loads(out)
    data["config"] = dict(data["config"])
    return data


def ws_view(data: dict) -> dict:
    """Per model, what `on`/`off` may change, plus everything they must never change."""
    out = {}
    for mid, base, name, meta, params, active, user in data["model"]:
        m = json.loads(meta or "{}")
        caps = m.get(websearch.CAPS) or {}
        out[mid] = {
            "dfi": m.get(websearch.DFI),
            "cap": caps.get(websearch.FEATURE),
            "other_caps": {k: v for k, v in caps.items() if k != websearch.FEATURE},
            "other_meta": {k: v for k, v in m.items() if k not in WS_KEYS and v is not None},
            "base": base,
            "name": name,
            "params": json.loads(params or "{}"),
            "active": active,
            "user": user,
        }
    return out


@pytest.fixture(scope="module")
def bed():
    exists = subprocess.run(["docker", "container", "inspect", CONTAINER], capture_output=True)
    if exists.returncode == 0:
        pytest.fail(f"{CONTAINER} already exists; run `scripts/owh-testbed.sh down` first")
    try:
        run_testbed("up")
        yield
    finally:
        run_testbed("down")


def test_web_search_on_noop_off_on_remove(bed, tmp_path, monkeypatch, capsys):
    password = PASS_FILE.read_text().strip()
    monkeypatch.setattr(getpass, "getpass", lambda prompt="": password)
    token = net.request(
        "POST", URL + "/api/v1/auths/signin", body={"email": ADMIN, "password": password}
    )["token"]

    def api(method: str, path: str, body: object | None = None) -> object:
        return net.request(method, URL + path, body=body, token=token, timeout=60)

    def starts() -> dict[str, bool]:
        models = api("GET", "/api/models")["data"]
        return {m["id"]: websearch.starts_on(websearch.effective_meta(m)) for m in models}

    base = ["--webui-url", URL, "--state-dir", str(tmp_path / "state")]

    def run(*args: str) -> tuple[int, str]:
        code = cli.main([*base, *args, "--email", ADMIN] if args[0] == "remove" else [*base, *args])
        cap = capsys.readouterr()
        return code, cap.out + cap.err

    def ws(action: str) -> tuple[int, str]:
        return run("web-search", action, "--email", ADMIN, "--exclude", str(EXCLUDE))

    # The live instance's shape: pinned models set, a model with its own list lacking
    # web_search, a text model with its capability switched off, an image model.
    cfg = api("GET", "/api/v1/configs/models")
    api("POST", "/api/v1/configs/models", {**cfg, "DEFAULT_PINNED_MODELS": "qwen3:8b"})
    local = [m["id"] for m in api("GET", "/api/models")["data"]]
    assert "qwen3:8b" in local and "qwen3:4b-instruct" in local, local

    def create(mid: str, meta: dict, base_id: str | None, params: dict | None = None) -> None:
        form = {"id": mid, "name": mid, "meta": meta, "params": params or {}}
        if base_id:
            form["base_model_id"] = base_id
        api("POST", "/api/v1/models/create", form)

    create("owh-custom", {"defaultFeatureIds": ["code_interpreter"]}, "qwen3:8b", {"system": "k"})
    create("qwen3:8b", {"capabilities": {"web_search": False, "vision": True}}, None)
    create(
        "local-image-test",
        {"defaultFeatureIds": ["image_generation"], "capabilities": {"web_search": False}},
        "qwen3:4b-instruct",
    )
    before = db()
    s0 = starts()
    assert not s0["owh-custom"] and not s0["qwen3:8b"] and not s0["qwen3:4b-instruct"]

    code, out = ws("on")
    assert code == 0, out
    s1 = starts()
    assert s1.pop("local-image-test") is False
    assert all(s1.values()), s1
    on = db()
    cfg_on = api("GET", "/api/v1/configs/models")
    assert cfg_on["DEFAULT_MODEL_METADATA"] == {"defaultFeatureIds": ["web_search"]}
    assert cfg_on["DEFAULT_PINNED_MODELS"] == "qwen3:8b"
    assert {k: v for k, v in cfg_on.items() if k != "DEFAULT_MODEL_METADATA"} == {
        k: v for k, v in cfg.items() if k != "DEFAULT_MODEL_METADATA"
    } | {"DEFAULT_PINNED_MODELS": "qwen3:8b"}
    v0, v1 = ws_view(before), ws_view(on)
    assert v1["owh-custom"]["dfi"] == ["code_interpreter", "web_search"]
    assert v1["qwen3:8b"]["cap"] is True and v1["qwen3:8b"]["other_caps"] == {"vision": True}
    assert v1["local-image-test"] == v0["local-image-test"]
    for mid in v0:
        for k in ("other_caps", "other_meta", "base", "name", "params", "active", "user"):
            assert v1[mid][k] == v0[mid][k], (mid, k)
    assert on["grants"] == before["grants"]

    code, out = ws("on")
    assert code == 0 and "nothing written" in out, out
    assert db() == on

    code, out = run("web-search", "status", "--json", "--email", ADMIN)
    assert code == 0, out
    assert json.loads(out)["not_as_wanted"] == []

    # A model added after `on` inherits the default with no re-run.
    create("owh-later", {"description": "added after on"}, "qwen3:4b-instruct")
    assert starts()["owh-later"] is True
    api("POST", "/api/v1/models/model/delete", {"id": "owh-later"})
    assert db() == on

    code, out = ws("off")
    assert code == 0, out
    off = db()
    assert off["config"] == before["config"], {
        k: (before["config"].get(k), off["config"].get(k))
        for k in before["config"].keys() | off["config"].keys()
        if before["config"].get(k) != off["config"].get(k)
    }
    assert ws_view(off) == ws_view(before)
    assert off["grants"] == before["grants"]
    assert starts() == s0

    code, out = ws("on")
    assert code == 0, out
    code, out = run("remove")
    assert code == 0 and "web-search defaults restored" in out, out
    final = db()
    assert final["config"] == before["config"]
    assert ws_view(final) == ws_view(before)
    print(
        f"web-search rehearsal: {len(s1) + 1} models, on/no-op/off/on/remove; "
        f"{len(before['config'])} config rows restored byte-for-byte"
    )
