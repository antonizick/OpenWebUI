"""Phase 07b/07c rehearsal on the throwaway testbed (the live image, v0.13.5 on 2026-12-02).

`apply` (the shipped 12-ID allowlist, fake OpenRouter) -> an MP3 attached to a plain
`OR.google/gemini-4-hydrogen` chat (the "before": no audio reaches the model) -> `suno install`
-> no-op -> `status` -> the same MP3 attached to Suno Style Writer (exactly one input_audio
part, mp3, no transcript) -> a follow-up turn (no audio) -> the same chat switched to Suno
Lyric Writer in the UI's follow-up shape (its prompt and the earlier answer, no audio, no
transcript, no <source>/<attached_files>, no tools; a plain DeepSeek chat as the control)
-> `suno remove` (rows back byte-for-byte) -> `install` -> the global `remove` (everything
back) -> a 07b-era install and snapshot upgraded and undone to pristine. Runs only with
OWH_TESTBED=1 (`make test-testbed`); always removes the testbed. The one real Carbon call is
manual (findings §10).
"""

from __future__ import annotations

import base64
import getpass
import json
import os
import subprocess
import time
import urllib.request
import uuid

import pytest

from owh_openrouter import allowlist, cli, net, suno
from tests.fakes.server import FAKE_KEY, FakeOpenRouter
from tests.integration.test_testbed import ADMIN, CONTAINER, PASS_FILE, URL, run_testbed

pytestmark = [
    pytest.mark.testbed,
    pytest.mark.skipif(os.environ.get("OWH_TESTBED") != "1", reason="set OWH_TESTBED=1"),
]
ROWS_SQL = (
    "import json, sqlite3; "
    "c = sqlite3.connect('file:/app/backend/data/webui.db?mode=ro', uri=True); "
    "print(json.dumps({"
    "'config': c.execute('SELECT key, value FROM config ORDER BY key').fetchall(),"
    " 'model': c.execute('SELECT id, base_model_id, name, meta, params, is_active, user_id"
    " FROM model ORDER BY id').fetchall(),"
    " 'function': c.execute('SELECT id, name, type, content, meta, valves, is_active,"
    " is_global FROM function ORDER BY id').fetchall()}))"
)
EVIDENCE = os.environ.get("OWH_SUNO_EVIDENCE")  # optional path: write the measured facts


def db() -> dict:
    out = subprocess.run(
        ["docker", "exec", CONTAINER, "python3", "-c", ROWS_SQL],
        check=True,
        capture_output=True,
        text=True,
        timeout=60,
    ).stdout
    return json.loads(out)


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


def make_tone(tmp_path) -> bytes:
    """A 5-second 440 Hz MP3, made with the ffmpeg that ships in the Open WebUI image."""
    subprocess.run(
        ["docker", "exec", CONTAINER, "ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi",
         "-i", "sine=frequency=440:duration=5", "-b:a", "64k", "/tmp/owh-tone.mp3"],
        check=True,
        timeout=60,
    )  # fmt: skip
    dest = tmp_path / "owh-tone.mp3"
    subprocess.run(["docker", "cp", f"{CONTAINER}:/tmp/owh-tone.mp3", str(dest)], check=True)
    subprocess.run(["docker", "exec", CONTAINER, "rm", "-f", "/tmp/owh-tone.mp3"], check=True)
    return dest.read_bytes()


def upload(token: str, name: str, data: bytes, ctype: str) -> dict:
    boundary = uuid.uuid4().hex
    body = (
        (
            f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{name}"\r\n'
            f"Content-Type: {ctype}\r\n\r\n"
        ).encode()
        + data
        + f"\r\n--{boundary}--\r\n".encode()
    )
    req = urllib.request.Request(URL + "/api/v1/files/", data=body, method="POST")
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(req, timeout=300) as resp:
        return json.loads(resp.read())


def test_suno_rehearsal(bed, tmp_path, monkeypatch, capsys):
    password = PASS_FILE.read_text().strip()
    monkeypatch.setattr(getpass, "getpass", lambda prompt="": password)
    token = net.request(
        "POST", URL + "/api/v1/auths/signin", body={"email": ADMIN, "password": password}
    )["token"]

    def api(method: str, path: str, body: object | None = None) -> object:
        return net.request(method, URL + path, body=body, token=token, timeout=300)

    config = tmp_path / "config"
    config.mkdir(mode=0o700)
    (config / "openrouter.key").write_text(FAKE_KEY + "\n")
    (config / "openrouter.key").chmod(0o600)
    ids = allowlist.load(cli.REPO_ALLOWLIST)
    assert len(ids) == 12 and suno.CARBON in ids and suno.LYRIC_UPSTREAM in ids
    evidence: dict = {}

    with FakeOpenRouter() as orr:
        orr.models = [
            {"id": i, "name": i, "context_length": 1000, "pricing": {"prompt": "0"}} for i in ids
        ]
        base = ["--webui-url", URL, "--openrouter-url", orr.url + "/api/v1",
                "--state-dir", str(tmp_path / "state"), "--config-dir", str(config)]  # fmt: skip

        def run(*args: str) -> tuple[int, str]:
            code = cli.main([*base, *args, "--email", ADMIN])
            cap = capsys.readouterr()
            return code, cap.out + cap.err

        pristine = db()
        assert pristine["function"] == []
        code, out = run("apply")
        assert code == 0, out
        listed = {m["id"] for m in api("GET", "/api/models")["data"]}
        assert suno.BASE_MODEL in listed and suno.LYRIC_BASE in listed

        # --- an MP3 upload goes through the local Whisper; wait for its processing ---
        tone = make_tone(tmp_path)
        f = upload(token, "owh-tone.mp3", tone, "audio/mpeg")
        t0 = time.monotonic()
        while True:
            rec = api("GET", f"/api/v1/files/{f['id']}")
            status = (rec.get("data") or {}).get("status")
            if status in ("completed", "failed") or time.monotonic() - t0 > 300:
                break
            time.sleep(2)
        evidence["upload_processing_s"] = round(time.monotonic() - t0, 1)
        evidence["upload_status"] = status
        evidence["transcript"] = (rec.get("data") or {}).get("content")
        evidence["file_meta"] = rec.get("meta")
        item = {
            "type": "file",
            "id": f["id"],
            "name": "owh-tone.mp3",
            "content_type": "audio/mpeg",
            "file": f,
        }

        def chat(model: str, messages: list[dict], files: list[dict] | None = None) -> dict:
            body = {"model": model, "messages": messages, "stream": False}
            if files is not None:
                body["files"] = files
            api("POST", "/api/chat/completions", body)
            return orr.chats[-1]

        # --- before: a plain OR. chat with the MP3 attached gets no audio ---
        n = len(orr.chats)
        before = chat("OR.google/gemini-4-hydrogen", [{"role": "user", "content": "What style?"}],
                      [item])  # fmt: skip
        assert len(orr.chats) == n + 1 and before["audio"] == []
        evidence["before_hydrogen"] = before

        # --- install, no-op, status ---
        rows_before_install = db()
        code, out = run("suno", "install")
        assert code == 0, out
        rows_installed = db()
        code, out = run("suno", "install")
        assert code == 0 and "nothing written" in out, out
        assert db() == rows_installed
        code, out = run("suno", "status", "--json")
        assert code == 0, out
        report = json.loads(out)
        assert report["problems"] == [], report["problems"]
        (fn_row,) = rows_installed["function"]
        assert fn_row[0] == suno.FUNCTION_ID and fn_row[2] == "filter"
        assert fn_row[6] == 1 and fn_row[7] == 0  # active, not global

        # --- the Suno model receives the audio itself, once, and no transcript ---
        msgs = [{"role": "user", "content": "Write the Suno style."}]
        got = chat(suno.MODEL_ID, msgs, [item])
        assert got["model"] == suno.CARBON
        assert got["audio"] == [
            {"role": "user", "format": "mp3", "b64_len": len(base64.b64encode(tone))}
        ]
        texts = json.dumps([m["content"] for m in got["messages"]])
        transcript = (evidence["transcript"] or "").strip()
        if transcript:
            assert transcript not in texts
        assert "<source" not in texts and "<attached_files>" not in texts
        system = [m for m in got["messages"] if m["role"] == "system"]
        assert system and "Suno" in json.dumps(system[0]["content"])
        evidence["suno_turn1"] = got

        # --- follow-up turn: text only ---
        msgs += [
            {"role": "assistant", "content": "hello from the fake"},
            {"role": "user", "content": "Make it darker."},
        ]
        got2 = chat(suno.MODEL_ID, msgs)
        assert got2["audio"] == []
        evidence["suno_followup"] = got2

        # --- the UI's follow-up shape (live, findings §10.7): user_message without a "files"
        # key, while the request's files still list the chat's earlier MP3 -> no audio ---
        api(
            "POST",
            "/api/chat/completions",
            {
                "model": suno.MODEL_ID,
                "stream": False,
                "messages": msgs,
                "files": [item],
                "user_message": {
                    "id": str(uuid.uuid4()),
                    "role": "user",
                    "content": msgs[-1]["content"],
                },
            },
        )
        assert orr.chats[-1]["audio"] == [], orr.chats[-1]["audio"]

        # --- Phase 07c: the same chat switched to Suno Lyric Writer (findings §11.1). The
        # history holds Style Writer's answer; the request's files still list the MP3. ---
        style_answer = (
            "**Analysis**\n- Vocal phrasing: 11 to 13 syllables per bar\n\n**Style**\n"
            "```\nslow folk rock, 74 BPM, warm baritone\n```"
        )
        switch = [
            {"role": "user", "content": "Write the Suno style."},
            {"role": "assistant", "content": style_answer},
            {"role": "user", "content": "Now let's write the lyric."},
        ]

        def follow_up(model: str) -> dict:
            api(
                "POST",
                "/api/chat/completions",
                {
                    "model": model,
                    "stream": False,
                    "messages": switch,
                    "files": [item],
                    "user_message": {
                        "id": str(uuid.uuid4()),
                        "role": "user",
                        "content": switch[-1]["content"],
                    },
                },
            )
            return orr.chats[-1]

        lyr = follow_up(suno.LYRIC_ID)
        assert lyr["model"] == suno.LYRIC_UPSTREAM
        assert lyr["audio"] == [] and lyr["tools"] == []
        texts = json.dumps([m["content"] for m in lyr["messages"]])
        assert "<source" not in texts and "<attached_files>" not in texts
        assert "owh-tone.mp3" not in texts
        if transcript:
            assert transcript not in texts
        system = [m for m in lyr["messages"] if m["role"] == "system"]
        assert system and "Stage 0" in json.dumps(system[0]["content"])
        assert "11 to 13 syllables per bar" in texts  # Style Writer's answer is in the history
        evidence["lyric_switch"] = lyr
        # The control: the same request on the plain base model (default capabilities).
        ctrl = follow_up(suno.LYRIC_BASE)
        ctrl_texts = json.dumps([m["content"] for m in ctrl["messages"]])
        evidence["control_plain_deepseek"] = {
            "tools": ctrl["tools"],
            "attached_files_tag": "<attached_files>" in ctrl_texts,
            "source_tag": "<source" in ctrl_texts,
            "file_name": "owh-tone.mp3" in ctrl_texts,
        }

        # --- no attachment at all: the request carries no audio (the prompt says so) ---
        got3 = chat(suno.MODEL_ID, [{"role": "user", "content": "Style please."}])
        assert got3["audio"] == []

        # --- suno remove restores the rows exactly; install again; global remove ---
        code, out = run("suno", "remove")
        assert code == 0, out
        after = db()
        assert after["function"] == rows_before_install["function"] == []
        assert after["model"] == rows_before_install["model"]
        assert after["config"] == rows_before_install["config"]
        code, out = run("suno", "install")
        assert code == 0, out
        code, out = run("remove")
        assert code == 0, out
        assert out.index("model owh-suno-style-writer delete") < out.index(
            "restoring the connection"
        )
        final = db()
        assert final["function"] == pristine["function"]
        assert final["model"] == pristine["model"]
        assert dict(map(tuple, final["config"])) == dict(map(tuple, pristine["config"]))

        # --- 07b-era compatibility: one model and a snapshot without lyric_model ---
        code, out = run("apply")
        assert code == 0, out
        rows_pre_suno = db()
        code, out = run("suno", "install")
        assert code == 0, out
        api("POST", "/api/v1/models/model/delete", {"id": suno.LYRIC_ID})
        state = tmp_path / "state" / "snapshots"
        for p in state.glob("*.json"):
            data = json.loads(p.read_text())
            if data.get("kind") == "suno" and "lyric_model" in data["before"]:
                del data["before"]["lyric_model"]
                p.write_text(json.dumps(data))
        code, out = run("suno", "install")
        assert code == 0 and "model owh-suno-lyric-writer create" in out, out
        code, out = run("suno", "remove")
        assert code == 0, out
        assert db()["model"] == rows_pre_suno["model"]
        assert db()["function"] == []
        code, out = run("remove")
        assert code == 0, out
        final = db()
        assert final["function"] == pristine["function"]
        assert final["model"] == pristine["model"]
        assert dict(map(tuple, final["config"])) == dict(map(tuple, pristine["config"]))

    if EVIDENCE:
        with open(EVIDENCE, "w", encoding="utf-8") as fh:
            json.dump(evidence, fh, indent=2)
