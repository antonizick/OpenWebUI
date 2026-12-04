"""Fake Open WebUI 0.13.3 and fake OpenRouter on http.server, for tests.

Shapes follow docs/OWH_FINDINGS.md (Phase 03): the OpenAI config update pads/truncates keys,
keeps only string-index configs and stores a missing ENABLE_OPENAI_API as null; the task
update needs every required field (422 otherwise); OpenRouter errors are
`{"error": {"code", "message"}}` and `/models` ignores auth.

Phase 07a adds the v0.13.5 models config (`/api/v1/configs/models`, which stores every field
it is sent, null included), model rows (`/api/v1/models/model`, `/model/update` with a full
ModelForm) and the global `default_metadata` merge in `/api/models` (findings §9).

Phase 07b adds Functions (`/api/v1/functions/...`; a missing ID answers 401, toggles flip),
model create/delete, and a chat-completions log of `input_audio` parts on the fake OpenRouter
that keeps only their format and size, never the base64 data (findings §10).
"""

from __future__ import annotations

import copy
import json
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# A well-formed key, built at runtime so no 40+ hex literal sits in the source (gitleaks).
FAKE_KEY = "sk-or-v1-" + "0" * 64
ADMIN_EMAIL = "admin@localhost"
ADMIN_PASSWORD = "fake-admin-password"
TOKEN = "fake-session-token-123"

# The 19 fields of GET /api/v1/tasks/config in v0.13.3 (routers/tasks.py TASK_CONFIG_KEYS).
TASK_CONFIG = {
    "TASK_MODEL": "",
    "TASK_MODEL_EXTERNAL": "",
    "TASK_MODEL_PARAMS": {},
    "TITLE_GENERATION_PROMPT_TEMPLATE": "",
    "IMAGE_PROMPT_GENERATION_PROMPT_TEMPLATE": "",
    "ENABLE_AUTOCOMPLETE_GENERATION": False,
    "AUTOCOMPLETE_GENERATION_INPUT_MAX_LENGTH": -1,
    "AUTOCOMPLETE_GENERATION_PROMPT_TEMPLATE": "",
    "TAGS_GENERATION_PROMPT_TEMPLATE": "",
    "FOLLOW_UP_GENERATION_PROMPT_TEMPLATE": "",
    "ENABLE_FOLLOW_UP_GENERATION": True,
    "ENABLE_TAGS_GENERATION": True,
    "ENABLE_TITLE_GENERATION": True,
    "ENABLE_SEARCH_QUERY_GENERATION": True,
    "ENABLE_RETRIEVAL_QUERY_GENERATION": True,
    "QUERY_GENERATION_PROMPT_TEMPLATE": "",
    "TOOLS_FUNCTION_CALLING_PROMPT_TEMPLATE": "",
    "ENABLE_VOICE_MODE_PROMPT": False,
    "VOICE_MODE_PROMPT_TEMPLATE": None,
}
# TaskConfigForm fields that have no default (a body without one of them is a 422).
TASK_REQUIRED = set(TASK_CONFIG) - {"TASK_MODEL_PARAMS", "AUTOCOMPLETE_GENERATION_INPUT_MAX_LENGTH"}


class FakeServer:
    """A JSON server on 127.0.0.1:0 with in-memory state and a request log."""

    def __init__(self) -> None:
        self.state: dict = {}
        self.requests: list[dict] = []  # {"method", "path", "headers", "body"}
        self.fail: dict[tuple[str, str], int] = {}  # (method, path) -> status to answer
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args: object) -> None:
                pass

            def _handle(self) -> None:
                n = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(n).decode() if n else ""
                req = {
                    "method": self.command,
                    "path": self.path,
                    "headers": dict(self.headers),
                    "body": raw,
                }
                outer.requests.append(req)
                forced = outer.fail.get((self.command, self.path))
                if forced:
                    status, payload = forced, {"detail": "forced failure"}
                else:
                    status, payload = outer.route(
                        self.command, self.path, json.loads(raw) if raw else None, req
                    )
                data = json.dumps(payload).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            do_GET = do_POST = do_DELETE = _handle

        self._httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._thread = threading.Thread(target=self._httpd.serve_forever, args=(0.05,), daemon=True)

    def route(self, method: str, path: str, body, req: dict) -> tuple[int, object]:
        return 404, {"detail": "Not Found"}

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self._httpd.server_port}"

    def __enter__(self) -> FakeServer:
        self._thread.start()
        return self

    def __exit__(self, *exc: object) -> None:
        self._httpd.shutdown()
        self._httpd.server_close()

    def saw(self, needle: str) -> bool:
        """True if `needle` appears anywhere in any logged request."""
        return any(needle in json.dumps(r) for r in self.requests)

    def paths_with(self, needle: str) -> set[str]:
        """The (method, path) of every logged request that contains `needle`."""
        return {f"{r['method']} {r['path']}" for r in self.requests if needle in json.dumps(r)}

    def writes(self) -> list[str]:
        return [r["path"] for r in self.requests if r["method"] == "POST"]


class FakeOpenRouter(FakeServer):
    """Serves `/api/v1/key`, `/api/v1/models` and `/api/v1/chat/completions`."""

    def __init__(self, valid_key: str = FAKE_KEY) -> None:
        super().__init__()
        self.valid_key = valid_key
        self.key_status = 200  # set to 402/429 to simulate those answers
        self.expires_at: str | None = "2099-01-01T00:00:00.000Z"
        self.chat_status = 200  # 402 simulates an exhausted key limit or account credit
        self.chats: list[dict] = []  # summarize_chat() of every chat request
        self.models = [
            {
                "id": "vendor/model-a",
                "name": "Vendor: Model A",
                "context_length": 1_000_000,
                "pricing": {"prompt": "0.000002", "completion": "0.00001"},
            },
            {
                "id": "vendor/model-b:free",
                "name": "Vendor: Model B (free)",
                "context_length": 262_144,
                "pricing": {"prompt": "0", "completion": "0"},
            },
            {
                "id": "openrouter/auto",
                "name": "Auto Router",
                "context_length": 2_000_000,
                "pricing": {"prompt": "-1", "completion": "-1"},
            },
        ]

    @staticmethod
    def _err(code: int, message: str) -> tuple[int, dict]:
        return code, {"error": {"code": code, "message": message}}

    def route(self, method, path, body, req):
        auth = req["headers"].get("Authorization", "")
        if path == "/api/v1/key" and method == "GET":
            if not auth:
                return self._err(401, "No cookie auth credentials found")
            if auth != f"Bearer {self.valid_key}":
                return self._err(401, "User not found.")
            if self.key_status != 200:
                return self._err(self.key_status, "simulated")
            return 200, {
                "data": {
                    "label": "owh-test",
                    "limit": 20,
                    "limit_remaining": 19.5,
                    "limit_reset": "monthly",
                    "usage": 0.5,
                    "expires_at": self.expires_at,
                }
            }
        if path == "/api/v1/models" and method == "GET":
            return 200, {"data": self.models, "total_count": len(self.models)}
        if path == "/api/v1/chat/completions" and method == "POST":
            self.chats.append(summarize_chat(body or {}))
            req["body"] = json.dumps(self.chats[-1])  # never keep the base64 audio in the log
            if auth != f"Bearer {self.valid_key}":
                return self._err(401, "User not found.")
            if self.chat_status != 200:
                return self._err(self.chat_status, "simulated: insufficient credits")
            return 200, {
                "id": "gen-fake",
                "object": "chat.completion",
                "created": 0,
                "model": body.get("model"),
                "choices": [
                    {
                        "index": 0,
                        "message": {"role": "assistant", "content": "hello from the fake"},
                        "finish_reason": "stop",
                    }
                ],
                "usage": {"prompt_tokens": 1, "completion_tokens": 4, "total_tokens": 5},
            }
        return 404, {"error": {"code": 404, "message": "Not Found"}}


class FakeOpenWebUI(FakeServer):
    """The admin endpoints OWH uses, with v0.13.3's quirks (findings §2, §4)."""

    def __init__(self) -> None:
        super().__init__()
        self.email, self.password, self.role = ADMIN_EMAIL, ADMIN_PASSWORD, "admin"
        self.local_models = ["qwen3:4b-instruct", "qwen3:8b", "gemma2:9b"]
        self.state = {
            # Pristine: the dead default entry, as on the live instance (findings §1, §2.5).
            "openai": {
                "ENABLE_OPENAI_API": True,
                "OPENAI_API_BASE_URLS": ["https://api.openai.com/v1"],
                "OPENAI_API_KEYS": [""],
                "OPENAI_API_CONFIGS": {},
            },
            "tasks": copy.deepcopy(TASK_CONFIG),
            "models_config": {
                "DEFAULT_MODELS": "",
                "DEFAULT_PINNED_MODELS": "pinned-model",
                "MODEL_ORDER_LIST": [],
                "DEFAULT_MODEL_METADATA": {},
                "DEFAULT_MODEL_PARAMS": {},
            },
            # Model rows: id -> {id, base_model_id, name, meta, params, is_active, user_id}.
            # A row with a base_model_id is a workspace model and shows up as its own entry.
            "rows": {},
            # Functions: id -> FunctionModel fields; valves: id -> dict.
            "functions": {},
            "valves": {},
        }

    def _authed(self, req: dict) -> bool:
        return req["headers"].get("Authorization") == f"Bearer {TOKEN}"

    def _openai_models(self) -> list[dict]:
        o = self.state["openai"]
        if not o["ENABLE_OPENAI_API"]:
            return []
        out = []
        for i, _url in enumerate(o["OPENAI_API_BASE_URLS"]):
            c = o["OPENAI_API_CONFIGS"].get(str(i), {})
            if not c.get("enable", True):
                continue
            pre = c.get("prefix_id")
            for mid in c.get("model_ids") or []:
                full = f"{pre}.{mid}" if pre else mid
                out.append({"id": full, "name": full, "owned_by": "openai", "urlIdx": i})
        return out

    def route(self, method, path, body, req):
        if path == "/api/version" and method == "GET":
            return 200, {"version": "0.13.3"}
        if path == "/api/v1/auths/signin" and method == "POST":
            if (body or {}).get("email") == self.email and body.get("password") == self.password:
                return 200, {"token": TOKEN, "token_type": "Bearer", "role": self.role}
            return 400, {"detail": "The email or password provided is incorrect."}
        if not self._authed(req):
            return 401, {"detail": "Not authenticated"}
        if path == "/openai/config" and method == "GET":
            return 200, self.state["openai"]
        if path == "/openai/config/update" and method == "POST":
            urls = body["OPENAI_API_BASE_URLS"]
            keys = (body["OPENAI_API_KEYS"] + [""] * len(urls))[: len(urls)]
            valid = {str(i) for i in range(len(urls))}
            configs = {k: v for k, v in body["OPENAI_API_CONFIGS"].items() if k in valid}
            self.state["openai"] = {
                "ENABLE_OPENAI_API": body.get("ENABLE_OPENAI_API"),  # missing -> null
                "OPENAI_API_BASE_URLS": urls,
                "OPENAI_API_KEYS": keys,
                "OPENAI_API_CONFIGS": configs,
            }
            return 200, self.state["openai"]
        if path == "/api/v1/tasks/config" and method == "GET":
            return 200, self.state["tasks"]
        if path == "/api/v1/tasks/config/update" and method == "POST":
            missing = sorted(TASK_REQUIRED - set(body or {}))
            if missing:
                return 422, {
                    "detail": [{"loc": ["body", f], "msg": "Field required"} for f in missing]
                }
            data = {k: body.get(k, TASK_CONFIG[k]) for k in TASK_CONFIG}
            if data["AUTOCOMPLETE_GENERATION_INPUT_MAX_LENGTH"] is None:
                data["AUTOCOMPLETE_GENERATION_INPUT_MAX_LENGTH"] = -1
            self.state["tasks"] = data
            return 200, data
        if path == "/api/models" and method == "GET":
            return 200, {"data": self._models()}
        if path == "/api/v1/configs/models" and method == "GET":
            return 200, self.state["models_config"]
        if path == "/api/v1/configs/models" and method == "POST":
            fields = list(self.state["models_config"])
            missing = [f for f in fields[:3] if f not in (body or {})]
            if missing:
                return 422, {
                    "detail": [{"loc": ["body", f], "msg": "Field required"} for f in missing]
                }
            # Every field is written, null included (v0.13.5 Config.upsert of model_dump()).
            self.state["models_config"] = {f: body.get(f) for f in fields}
            return 200, self.state["models_config"]
        url = urllib.parse.urlsplit(path)
        if url.path == "/api/v1/models/model" and method == "GET":
            mid = urllib.parse.parse_qs(url.query).get("id", [""])[0]
            row = self.state["rows"].get(mid)
            if row is None:
                return 404, {"detail": "We could not find what you're looking for :/"}
            return 200, {**copy.deepcopy(row), "write_access": True}
        if path == "/api/v1/models/model/update" and method == "POST":
            row = self.state["rows"].get((body or {}).get("id"))
            if row is None:
                return 401, {"detail": "We could not find what you're looking for :/"}
            if any(f not in body for f in ("id", "name", "meta", "params")):
                return 422, {"detail": "ModelForm needs id, name, meta and params"}
            for f in ("base_model_id", "name", "meta", "params"):
                if f in body:
                    row[f] = copy.deepcopy(body[f])
            if "is_active" in body:
                row["is_active"] = body["is_active"]
            return 200, copy.deepcopy(row)
        if path == "/api/v1/models/create" and method == "POST":
            if (body or {}).get("id") in self.state["rows"]:
                return 401, {"detail": "Uh-oh! This id is already registered."}
            self.add_row(
                body["id"],
                body.get("meta") or {},
                body.get("base_model_id"),
                name=body["name"],
                params=body.get("params") or {},
                is_active=body.get("is_active", True),
            )
            return 200, copy.deepcopy(self.state["rows"][body["id"]])
        if path == "/api/v1/models/model/delete" and method == "POST":
            if self.state["rows"].pop((body or {}).get("id"), None) is None:
                return 401, {"detail": "We could not find what you're looking for :/"}
            return 200, True
        if url.path.startswith("/api/v1/functions/"):
            return self._functions(method, url.path.removeprefix("/api/v1/functions/"), body)
        return 404, {"detail": "Not Found"}

    def _functions(self, method: str, rest: str, body) -> tuple[int, object]:
        fns, not_found = self.state["functions"], (401, {"detail": "Not found"})
        if rest == "" and method == "GET":
            return 200, [{k: v for k, v in f.items() if k != "content"} for f in fns.values()]
        if rest == "create" and method == "POST":
            fid = str(body.get("id", ""))
            if not fid.isidentifier():
                return 400, {"detail": "Only alphanumeric characters and underscores"}
            if fid.lower() in fns:
                return 400, {"detail": "Uh-oh! This id is already registered."}
            fns[fid.lower()] = {
                "id": fid.lower(),
                "user_id": "admin-id",
                "name": body["name"],
                "type": "filter" if "class Filter" in body["content"] else "pipe",
                "content": body["content"],
                "meta": {**body["meta"], "manifest": frontmatter(body["content"]), "toggle": False},
                "is_active": False,
                "is_global": False,
                "updated_at": 1,
                "created_at": 1,
            }
            return 200, {k: v for k, v in fns[fid.lower()].items() if k != "content"}
        parts = rest.split("/")
        if len(parts) < 2 or parts[0] != "id":
            return 404, {"detail": "Not Found"}
        fid, action = parts[1], "/".join(parts[2:])
        fn = fns.get(fid)
        if fn is None:
            return not_found
        if action == "" and method == "GET":
            return 200, copy.deepcopy(fn)
        if action == "update" and method == "POST":
            fn.update(
                name=body["name"],
                content=body["content"],
                meta={**body["meta"], "manifest": frontmatter(body["content"]), "toggle": False},
            )
            return 200, copy.deepcopy(fn)
        if action == "toggle" and method == "POST":
            fn["is_active"] = not fn["is_active"]
            return 200, copy.deepcopy(fn)
        if action == "toggle/global" and method == "POST":
            fn["is_global"] = not fn["is_global"]
            return 200, copy.deepcopy(fn)
        if action == "valves" and method == "GET":
            return 200, copy.deepcopy(self.state["valves"].get(fid))
        if action == "valves/update" and method == "POST":
            self.state["valves"][fid] = {k: v for k, v in (body or {}).items() if v is not None}
            return 200, copy.deepcopy(self.state["valves"][fid])
        if action == "delete" and method == "DELETE":
            del fns[fid]
            self.state["valves"].pop(fid, None)
            return 200, True
        return 404, {"detail": "Not Found"}

    def add_row(self, mid: str, meta: dict, base_model_id: str | None = None, **kw) -> None:
        self.state["rows"][mid] = {
            "id": mid,
            "user_id": "admin-id",
            "base_model_id": base_model_id,
            "name": kw.get("name", mid),
            "meta": copy.deepcopy(meta),
            "params": kw.get("params", {}),
            "is_active": kw.get("is_active", True),
        }

    def _models(self) -> list[dict]:
        local = [
            {"id": m, "name": m, "owned_by": "ollama", "connection_type": "local"}
            for m in self.local_models
        ]
        models = self._openai_models() + local
        rows = self.state["rows"]
        known = {m["id"] for m in models}
        models += [
            {"id": r["id"], "name": r["name"], "owned_by": "ollama", "connection_type": "local"}
            for r in rows.values()
            if r["base_model_id"] and r["id"] not in known
        ]
        default = self.state["models_config"].get("DEFAULT_MODEL_METADATA") or {}
        out = []
        for m in models:
            row = rows.get(m["id"])
            if row is not None and not row["is_active"]:
                continue
            m = copy.deepcopy(m)
            if row is not None:
                m["info"] = copy.deepcopy(row)
            # The v0.13.5 merge (utils/models.py ~l. 369), written out independently.
            if default:
                if "info" not in m:
                    m["info"] = {"meta": copy.deepcopy(default)}
                else:
                    meta = m["info"].setdefault("meta", {})
                    for k, v in default.items():
                        if k == "capabilities":
                            meta[k] = {**v, **(meta.get(k) or {})}
                        elif meta.get(k) is None:
                            meta[k] = copy.deepcopy(v)
            out.append(m)
        return out


def frontmatter(content: str) -> dict:
    """The `key: value` lines of the leading docstring (Open WebUI's extract_frontmatter)."""
    out = {}
    lines = content.splitlines()
    if not lines or lines[0].strip() != '"""':
        return out
    for line in lines[1:]:
        if line.strip() == '"""':
            break
        k, sep, v = line.partition(":")
        if sep and k.strip().replace("_", "").isalpha():
            out[k.strip()] = v.strip()
    return out


def summarize_chat(body: dict) -> dict:
    """A chat request with each input_audio part's data replaced by its length, plus the names
    of any tools offered to the model (Phase 07c: the Lyric Writer must get none)."""
    msgs = []
    audio = []
    for m in body.get("messages") or []:
        content = m.get("content")
        if isinstance(content, list):
            parts = []
            for part in content:
                if isinstance(part, dict) and part.get("type") == "input_audio":
                    ia = part.get("input_audio") or {}
                    info = {"format": ia.get("format"), "b64_len": len(ia.get("data") or "")}
                    audio.append({"role": m.get("role"), **info})
                    parts.append({"type": "input_audio", "input_audio": info})
                else:
                    parts.append(part)
            content = parts
        msgs.append({"role": m.get("role"), "content": content})
    tools = [((t or {}).get("function") or {}).get("name") for t in body.get("tools") or []]
    return {"model": body.get("model"), "messages": msgs, "audio": audio, "tools": tools}
