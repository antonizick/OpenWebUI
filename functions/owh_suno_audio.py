"""
title: OWH Suno audio passthrough
author: OWH
version: 1.0.1
license: MIT
description: Sends audio attached to this message to the model as input_audio parts instead of the local Whisper transcript. Attached only to the Suno Style Writer model (OWH ADR-0029).
"""

# Open WebUI Filter Function (v0.13.5), installed by `owh-openrouter suno install`.
# Source of truth: functions/owh_suno_audio.py in the OWH repo; edit there, then re-run
# `suno install`. Edits made in the Open WebUI admin UI are overwritten (or refused, if the
# stored copy no longer carries OWH's marker).
#
# What it does, per request to the model it is attached to:
#   1. finds the audio files attached to the current user message;
#   2. reads each file's original bytes from Open WebUI's storage (size checked first);
#   3. appends {"type": "input_audio", "input_audio": {"data": <base64>, "format": <ext>}}
#      to the last user message (the OpenRouter chat-completions audio shape);
#   4. removes every audio file from body["files"] and metadata["files"], so Open WebUI does
#      not add the Whisper transcript to the prompt.
# It makes no network calls, writes nothing and logs nothing about the files.

from __future__ import annotations

import base64
import inspect
import os

from pydantic import BaseModel, Field

# Content types Open WebUI or browsers give audio files, mapped to an OpenRouter format.
CONTENT_TYPES = {
    "audio/mpeg": "mp3",
    "audio/mp3": "mp3",
    "audio/wav": "wav",
    "audio/x-wav": "wav",
    "audio/wave": "wav",
    "audio/flac": "flac",
    "audio/x-flac": "flac",
    "audio/mp4": "m4a",
    "audio/x-m4a": "m4a",
    "audio/m4a": "m4a",
    "audio/ogg": "ogg",
    "audio/aac": "aac",
}


class AudioError(Exception):
    """Shown to the user in the chat by Open WebUI; says what to do."""


def _ext(name: str) -> str:
    _, dot, ext = (name or "").rpartition(".")
    return ext.lower() if dot else ""


def _file_info(item: dict) -> tuple[str, str, str]:
    """(id, name, content_type) of one entry of Open WebUI's `files` list."""
    f = item.get("file") if isinstance(item.get("file"), dict) else {}
    meta = f.get("meta") if isinstance(f.get("meta"), dict) else {}
    fid = str(item.get("id") or f.get("id") or "")
    name = str(item.get("name") or meta.get("name") or f.get("filename") or "")
    ctype = str(item.get("content_type") or meta.get("content_type") or "").lower()
    return fid, name, ctype


class Filter:
    class Valves(BaseModel):
        max_mb: float = Field(
            default=20.0, description="Largest audio file sent to the model, in MB."
        )
        formats: str = Field(
            default="mp3,wav,flac,m4a,ogg,aac",
            description="File extensions treated as audio, comma-separated.",
        )

    def __init__(self) -> None:
        self.valves = self.Valves()

    # --- seams for tests: Open WebUI's own modules, imported only inside Open WebUI ---
    def _files(self):  # pragma: no cover - replaced in tests
        from open_webui.models.files import Files

        return Files

    def _storage(self):  # pragma: no cover - replaced in tests
        from open_webui.storage.provider import Storage

        return Storage

    def _formats(self) -> set[str]:
        return {f.strip().lower().lstrip(".") for f in self.valves.formats.split(",") if f.strip()}

    async def _record(self, fid: str):
        record = self._files().get_file_by_id(fid)
        return await record if inspect.isawaitable(record) else record

    async def _describe(self, item: dict) -> tuple[str, str, str] | None:
        """(id, name, content_type) of an uploaded file; None for collections, notes, chats."""
        if not isinstance(item, dict) or item.get("type") in ("collection", "chat", "note"):
            return None
        fid, name, ctype = _file_info(item)
        if fid and not name and not ctype:
            # A bare {"type": "file", "id": ...} (API callers): ask Open WebUI what it is.
            record = await self._record(fid)
            meta = (getattr(record, "meta", None) or {}) if record is not None else {}
            name = str(meta.get("name") or getattr(record, "filename", "") or "")
            ctype = str(meta.get("content_type") or "").lower()
        return fid, name, ctype

    def _audio(self, info: tuple[str, str, str] | None) -> bool:
        return info is not None and (
            info[2].startswith("audio/") or _ext(info[1]) in self._formats()
        )

    def _format(self, name: str, ctype: str) -> str:
        ext = _ext(name)
        fmt = ext if ext in self._formats() else CONTENT_TYPES.get(ctype.split(";")[0], "")
        if not fmt:
            raise AudioError(
                f"Suno Style Writer can't send {name or 'this file'} ({ctype or 'unknown type'}). "
                f"Convert it to MP3 and attach it again (supported: {self.valves.formats})."
            )
        return fmt

    async def _read(self, fid: str, name: str, user: dict | None) -> bytes:
        record = await self._record(fid)
        if record is None:
            raise AudioError(f"{name or fid}: the uploaded file is gone; attach it again.")
        uid = (user or {}).get("id")
        if uid and getattr(record, "user_id", uid) != uid and (user or {}).get("role") != "admin":
            raise AudioError(f"{name or fid}: not your file.")
        path = self._storage().get_file(record.path)
        limit = int(self.valves.max_mb * 1024 * 1024)
        size = os.path.getsize(path)
        if size > limit:
            raise AudioError(
                f"{name or fid} is {size / 1048576:.1f} MB; the limit is "
                f"{self.valves.max_mb:g} MB. Trim it or export a lower-bitrate MP3 "
                "(128 kbps is plenty), then attach it again."
            )
        with open(path, "rb") as fh:
            return fh.read(limit + 1)

    async def inlet(
        self, body: dict, __user__: dict | None = None, __metadata__: dict | None = None
    ) -> dict:
        metadata = __metadata__ if isinstance(__metadata__, dict) else {}
        user_message = metadata.get("user_message")
        if isinstance(user_message, dict):
            # The UI: only the files of the message being sent. A follow-up without an
            # attachment has no "files" key at all, while body["files"] still lists every
            # file of the chat (measured live, findings §10.7), so never fall back to it.
            current = user_message.get("files") or []
        else:
            current = body.get("files") or []  # API callers: the request's files
        parts = []
        seen = set()
        for item in current:
            info = await self._describe(item)
            if not self._audio(info):
                continue
            fid, name, ctype = info
            if not fid or fid in seen:
                continue
            seen.add(fid)
            fmt = self._format(name, ctype)
            data = await self._read(fid, name, __user__)
            parts.append(
                {
                    "type": "input_audio",
                    "input_audio": {"data": base64.b64encode(data).decode("ascii"), "format": fmt},
                }
            )

        if parts:
            messages = body.get("messages") or []
            target = next((m for m in reversed(messages) if m.get("role") == "user"), None)
            if target is None:
                raise AudioError("No user message to attach the audio to.")
            content = target.get("content")
            if isinstance(content, list):
                target["content"] = [*content, *parts]
            else:
                text = [{"type": "text", "text": content}] if content else []
                target["content"] = [*text, *parts]

        # Never let the Whisper transcript in: drop audio from every files list.
        for holder in (body, metadata):
            files = holder.get("files")
            if isinstance(files, list):
                holder["files"] = [f for f in files if not self._audio(await self._describe(f))]
        return body
