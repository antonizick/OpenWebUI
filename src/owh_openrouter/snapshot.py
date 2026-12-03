"""Snapshots of the prior values, written before `apply` changes anything; read by `remove`.

A snapshot holds the whole OpenAI connection config (with keys, so the file is 0600 in a 0700
directory) and the whole task config as Open WebUI returned them, plus where OWH put its
connection (`slot`, `mode`) and which Open WebUI it was (`webui_url`), so a testbed
rehearsal's snapshot is never used to "restore" the live instance.

`web-search on` writes snapshots of `kind` "web_search" (Phase 07a): the prior global
`DEFAULT_MODEL_METADATA` and the prior `meta` of every model it edits. Older snapshots have no
`kind` and are `apply` snapshots.

`suno install` writes snapshots of `kind` "suno" (Phase 07b): the prior Suno function (with its
code and valves) and the prior Suno model, or null where they did not exist. Since Phase 07c
`before` also has `lyric_model` (the prior Suno Lyric Writer); a 07b-era snapshot without that
key is still valid and means the Lyric Writer did not exist.
"""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from pathlib import Path

from .paths import check_private, ensure_private_dir

VERSION = 1
APPLY = "apply"
WEB_SEARCH = "web_search"
SUNO = "suno"


def directory(state_dir: Path) -> Path:
    return state_dir / "snapshots"


def save(state_dir: Path, data: dict) -> Path:
    d = ensure_private_dir(directory(state_dir))
    ensure_private_dir(state_dir)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S.%fZ")
    path = d / f"{stamp}.json"
    payload = {"version": VERSION, "created": stamp, **data}
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, sort_keys=True)
        fh.write("\n")
        fh.flush()
        os.fsync(fh.fileno())
    return path


def all_paths(state_dir: Path, webui_url: str | None = None, kind: str | None = None) -> list[Path]:
    """Snapshots, oldest first; filtered by the Open WebUI they were taken of and by kind."""
    d = directory(state_dir)
    paths = sorted(d.glob("*.json")) if d.is_dir() else []
    out = []
    for p in paths:
        url, k = _header(p)
        if webui_url is not None and url != webui_url.rstrip("/"):
            continue
        if kind is not None and k != kind:
            continue
        out.append(p)
    return out


def earliest(state_dir: Path, webui_url: str | None = None, kind: str = APPLY) -> Path | None:
    paths = all_paths(state_dir, webui_url, kind)
    return paths[0] if paths else None


def kind_of(data: dict) -> str:
    return str(data.get("kind") or APPLY)


def _header(path: Path) -> tuple[str | None, str | None]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return str(data.get("webui_url", "")).rstrip("/"), kind_of(data)
    except (OSError, ValueError, AttributeError):
        return None, None


def load(path: Path) -> dict:
    check_private(path)
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("version") != VERSION or "before" not in data:
        raise ValueError(f"{path} is not an OWH snapshot")
    before = data["before"]
    if kind_of(data) == WEB_SEARCH and not (
        isinstance(before, dict) and "default_metadata" in before and "models" in before
    ):
        raise ValueError(f"{path} is not a complete web-search snapshot")
    if kind_of(data) == SUNO and not (
        isinstance(before, dict) and "function" in before and "model" in before
    ):
        raise ValueError(f"{path} is not a complete suno snapshot")
    return data
