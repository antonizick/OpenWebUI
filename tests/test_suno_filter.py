"""The audio-passthrough Filter Function (functions/owh_suno_audio.py) with fake Files/Storage.

Open WebUI provides pydantic; OWH's dev environment does not, so a tiny stand-in is injected
(no new dependency). The filter's Open WebUI imports are behind `_files()`/`_storage()`.
"""

from __future__ import annotations

import asyncio
import base64
import importlib.util
import logging
import sys
import types
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "functions" / "owh_suno_audio.py"


def _pydantic_stub() -> types.ModuleType:
    mod = types.ModuleType("pydantic")

    class BaseModel:
        def __init__(self, **kw):
            for k in type(self).__annotations__:
                setattr(self, k, kw.get(k, getattr(type(self), k)))

    def Field(default=None, **_):  # noqa: N802 - pydantic's name
        return default

    mod.BaseModel, mod.Field = BaseModel, Field
    return mod


@pytest.fixture
def mod(monkeypatch):
    if importlib.util.find_spec("pydantic") is None:
        monkeypatch.setitem(sys.modules, "pydantic", _pydantic_stub())
    spec = importlib.util.spec_from_file_location("owh_suno_audio_under_test", SOURCE)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class FakeFiles:
    def __init__(self, records: dict):
        self.records = records

    async def get_file_by_id(self, fid):
        return self.records.get(fid)


class FakeStorage:
    def get_file(self, path):
        return path


@pytest.fixture
def make(mod, tmp_path):
    """Build a filter whose storage holds the given {id: (name, bytes, owner)} files."""

    def _make(files: dict, **valves):
        records = {}
        for fid, (name, data, owner) in files.items():
            p = tmp_path / f"{fid}_{name}"
            p.write_bytes(data)
            ctype = "audio/mpeg" if name.endswith(".mp3") else "application/octet-stream"
            records[fid] = SimpleNamespace(
                id=fid,
                user_id=owner,
                path=str(p),
                filename=name,
                meta={"name": name, "content_type": ctype},
            )
        f = mod.Filter()
        for k, v in valves.items():
            setattr(f.valves, k, v)
        f._files = lambda: FakeFiles(records)
        f._storage = lambda: FakeStorage()
        return f

    return _make


USER = {"id": "u1", "role": "user"}


def item(fid: str, name: str, ctype: str = "audio/mpeg") -> dict:
    # The shape Open WebUI's chat input sends for an uploaded file.
    return {
        "type": "file",
        "id": fid,
        "name": name,
        "url": f"/api/v1/files/{fid}",
        "status": "uploaded",
        "content_type": ctype,
        "file": {"id": fid, "filename": name, "meta": {"name": name, "content_type": ctype}},
    }


def run(f, body, metadata=None, user=USER):
    return asyncio.run(f.inlet(body, __user__=user, __metadata__=metadata))


def test_mp3_becomes_input_audio_and_leaves_the_files_lists(make):
    data = b"ID3fake-mp3-bytes"
    f = make({"a1": ("song.mp3", data, "u1")})
    files = [item("a1", "song.mp3")]
    meta = {"files": list(files)}
    body = {"messages": [{"role": "user", "content": "what style?"}], "files": list(files)}
    out = run(f, body, meta)
    content = out["messages"][-1]["content"]
    assert content[0] == {"type": "text", "text": "what style?"}
    assert content[1] == {
        "type": "input_audio",
        "input_audio": {"data": base64.b64encode(data).decode(), "format": "mp3"},
    }
    assert out["files"] == [] and meta["files"] == []


def test_ui_path_uses_only_the_current_messages_files(make):
    # The UI sends user_message with this turn's files; earlier audio is not re-sent.
    f = make({"old": ("old.mp3", b"o", "u1"), "new": ("new.wav", b"n", "u1")})
    body = {
        "messages": [
            {"role": "user", "content": "first"},
            {"role": "assistant", "content": "analysis"},
            {"role": "user", "content": "second"},
        ],
        "files": [item("old", "old.mp3"), item("new", "new.wav", "audio/wav")],
    }
    meta = {"user_message": {"id": "m2", "files": [item("new", "new.wav", "audio/wav")]}}
    out = run(f, body, meta)
    parts = [p for p in out["messages"][-1]["content"] if p["type"] == "input_audio"]
    assert [p["input_audio"]["format"] for p in parts] == ["wav"]
    assert out["messages"][0]["content"] == "first"
    assert out["files"] == []  # the old audio's transcript is kept out too


def test_follow_up_without_attachment_sends_no_audio(make):
    f = make({"old": ("old.mp3", b"o", "u1")})
    body = {
        "messages": [{"role": "user", "content": "make it darker"}],
        "files": [item("old", "old.mp3")],
    }
    out = run(f, body, {"user_message": {"id": "m3", "files": []}})
    assert out["messages"][-1]["content"] == "make it darker"
    assert out["files"] == []


def test_several_audio_files_and_a_non_audio_file(make):
    f = make(
        {
            "a": ("a.mp3", b"aa", "u1"),
            "b": ("b.flac", b"bb", "u1"),
            "d": ("notes.pdf", b"%PDF", "u1"),
        }
    )
    pdf = item("d", "notes.pdf", "application/pdf")
    body = {
        "messages": [{"role": "user", "content": [{"type": "text", "text": "blend"}]}],
        "files": [item("a", "a.mp3"), item("b", "b.flac", "audio/flac"), pdf],
    }
    out = run(f, body)
    content = out["messages"][-1]["content"]
    assert content[0] == {"type": "text", "text": "blend"}
    assert [p["input_audio"]["format"] for p in content[1:]] == ["mp3", "flac"]
    assert out["files"] == [pdf]


def test_extension_decides_when_the_content_type_is_generic(make):
    f = make({"a": ("take.m4a", b"m4", "u1")})
    body = {
        "messages": [{"role": "user", "content": ""}],
        "files": [item("a", "take.m4a", "application/octet-stream")],
    }
    content = run(f, body)["messages"][-1]["content"]
    assert content == [{"type": "input_audio", "input_audio": {"data": "bTQ=", "format": "m4a"}}]


def test_content_type_decides_without_an_extension(make):
    f = make({"a": ("recording", b"x", "u1")})
    body = {"messages": [{"role": "user", "content": "hi"}], "files": [item("a", "recording")]}
    assert run(f, body)["messages"][-1]["content"][1]["input_audio"]["format"] == "mp3"


def test_duplicate_entries_send_the_audio_once(make):
    f = make({"a": ("a.mp3", b"a", "u1")})
    body = {
        "messages": [{"role": "user", "content": "x"}],
        "files": [item("a", "a.mp3"), item("a", "a.mp3")],
    }
    assert len(run(f, body)["messages"][-1]["content"]) == 2


def test_oversized_file_is_a_clear_error(mod, make):
    f = make({"a": ("big.mp3", b"x" * 2048, "u1")}, max_mb=0.001)
    body = {"messages": [{"role": "user", "content": "x"}], "files": [item("a", "big.mp3")]}
    with pytest.raises(mod.AudioError, match=r"limit is 0\.001 MB.*lower-bitrate MP3"):
        run(f, body)
    assert body["files"]  # nothing was half-changed: the request fails as a whole


def test_unsupported_audio_format_is_a_clear_error(mod, make):
    f = make({"a": ("voice.opus", b"x", "u1")})
    body = {
        "messages": [{"role": "user", "content": "x"}],
        "files": [item("a", "voice.opus", "audio/opus")],
    }
    with pytest.raises(mod.AudioError, match="Convert it to MP3"):
        run(f, body)


def test_missing_and_foreign_files(mod, make):
    f = make({"a": ("a.mp3", b"a", "someone-else")})
    body = {"messages": [{"role": "user", "content": "x"}], "files": [item("gone", "g.mp3")]}
    with pytest.raises(mod.AudioError, match="gone"):
        run(f, body)
    body = {"messages": [{"role": "user", "content": "x"}], "files": [item("a", "a.mp3")]}
    with pytest.raises(mod.AudioError, match="not your file"):
        run(f, body)
    # An admin may use any file (Open WebUI's own rule for admins).
    out = run(f, body, user={"id": "u1", "role": "admin"})
    assert out["messages"][-1]["content"][1]["type"] == "input_audio"


def test_no_user_message_is_an_error(mod, make):
    f = make({"a": ("a.mp3", b"a", "u1")})
    with pytest.raises(mod.AudioError, match="No user message"):
        run(f, {"messages": [{"role": "system", "content": "s"}], "files": [item("a", "a.mp3")]})


def test_no_files_changes_nothing(make):
    f = make({})
    body = {"messages": [{"role": "user", "content": "hello"}]}
    assert run(f, dict(body)) == body


def test_knowledge_collections_are_not_audio(make):
    f = make({})
    coll = {"type": "collection", "id": "k", "name": "songs.mp3"}
    body = {"messages": [{"role": "user", "content": "x"}], "files": [coll]}
    assert run(f, body)["files"] == [coll]


def test_no_base64_in_any_log_line(make, caplog):
    data = b"unique-audio-payload-123"
    f = make({"a": ("a.mp3", data, "u1")})
    body = {"messages": [{"role": "user", "content": "x"}], "files": [item("a", "a.mp3")]}
    with caplog.at_level(logging.DEBUG):
        run(f, body)
    b64 = base64.b64encode(data).decode()
    assert b64 not in caplog.text and "unique-audio" not in caplog.text


def test_source_has_no_network_or_write_calls():
    src = SOURCE.read_text()
    for banned in ("requests", "urllib", "aiohttp", "httpx", "socket", "logging", "print("):
        assert banned not in src, banned
    assert src.count("open(") == 1 and 'open(path, "rb")' in src
    assert src.startswith('"""\ntitle: OWH Suno audio passthrough\n')


def test_valves_defaults(mod):
    v = mod.Filter().valves
    assert v.max_mb == 20.0 and v.formats == "mp3,wav,flac,m4a,ogg,aac"


def test_bare_file_entry_is_looked_up(make):
    # API callers may send only {"type": "file", "id": ...}; the record says what it is.
    f = make({"a": ("clip.mp3", b"c", "u1"), "t": ("notes.txt", b"t", "u1")})
    body = {
        "messages": [{"role": "user", "content": "x"}],
        "files": [{"type": "file", "id": "a"}, {"type": "file", "id": "t"}],
    }
    out = run(f, body)
    assert out["messages"][-1]["content"][1]["input_audio"]["format"] == "mp3"
    assert out["files"] == [{"type": "file", "id": "t"}]


def test_ui_follow_up_without_files_key_does_not_resend_chat_audio(make):
    # Live 2026-12-02: the UI's follow-up user_message has no "files" key, while body["files"]
    # still lists the MP3 attached earlier in the chat. The audio must not be sent again.
    f = make({"old": ("song.mp3", b"o", "u1")})
    body = {
        "messages": [{"role": "user", "content": "give me a darker variation"}],
        "files": [item("old", "song.mp3")],
    }
    out = run(f, body, {"user_message": {"id": "m2", "content": "give me a darker variation"}})
    assert out["messages"][-1]["content"] == "give me a darker variation"
    assert out["files"] == []
