"""Open WebUI admin API client (endpoints in docs/OWH_FINDINGS.md §2, §4, §9 and §10).

Built on 0.13.3; the models-config and per-model calls were verified on 0.13.5 (Phase 07a),
the Functions and model create/delete calls on 0.13.5 (Phase 07b).
"""

from __future__ import annotations

from urllib.parse import quote, urlencode

from . import net
from .secrets import register

DEFAULT_URL = "http://127.0.0.1:8080"
OPENAI_FIELDS = (
    "ENABLE_OPENAI_API",
    "OPENAI_API_BASE_URLS",
    "OPENAI_API_KEYS",
    "OPENAI_API_CONFIGS",
)
# POST /api/v1/configs/models writes every field it is given, including null, so the body
# always carries all five as read (findings §9.2): a missing DEFAULT_PINNED_MODELS is wiped.
MODELS_CONFIG_FIELDS = (
    "DEFAULT_MODELS",
    "DEFAULT_PINNED_MODELS",
    "MODEL_ORDER_LIST",
    "DEFAULT_MODEL_METADATA",
    "DEFAULT_MODEL_PARAMS",
)
# ModelForm fields sent back on a per-model update (findings §9.3). `is_active` and
# `access_grants` are left out on purpose: omitted, Open WebUI keeps the stored values.
MODEL_FORM_FIELDS = ("id", "base_model_id", "name", "meta", "params")


class WebUI:
    def __init__(self, base_url: str, timeout: float = 15.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._token: str | None = None

    def _call(self, method: str, path: str, body: object | None = None) -> object:
        return net.request(
            method, self.base_url + path, body=body, token=self._token, timeout=self.timeout
        )

    def version(self) -> str:
        body = self._call("GET", "/api/version")
        return str(body.get("version", "?")) if isinstance(body, dict) else "?"

    def signin(self, email: str, password: str) -> str:
        """Sign in and keep the token in memory. Returns the account's role."""
        register(password)
        body = self._call("POST", "/api/v1/auths/signin", {"email": email, "password": password})
        if not isinstance(body, dict) or not body.get("token"):
            raise net.HttpError(self.base_url, 200, "sign-in answer had no token")
        self._token = body["token"]
        register(self._token)
        return str(body.get("role", ""))

    def get_connection_config(self) -> dict:
        body = self._call("GET", "/openai/config")
        return normalize_openai(body if isinstance(body, dict) else {})

    def update_connection_config(self, config: dict) -> dict:
        # All four fields, always: a missing ENABLE_OPENAI_API is stored as null and silently
        # disables every OpenAI connection (findings §2.2).
        body = {k: config[k] for k in OPENAI_FIELDS}
        return normalize_openai(self._call("POST", "/openai/config/update", body))  # type: ignore[arg-type]

    def get_task_config(self) -> dict:
        body = self._call("GET", "/api/v1/tasks/config")
        return dict(body) if isinstance(body, dict) else {}

    def update_task_config(self, config: dict) -> dict:
        # The whole object: a partial body is a 422 (findings §4).
        body = self._call("POST", "/api/v1/tasks/config/update", config)
        return dict(body) if isinstance(body, dict) else {}

    def get_models_config(self) -> dict:
        body = self._call("GET", "/api/v1/configs/models")
        if not isinstance(body, dict) or any(f not in body for f in MODELS_CONFIG_FIELDS):
            raise net.HttpError(self.base_url, 200, "models config answer is missing fields")
        return {f: body[f] for f in MODELS_CONFIG_FIELDS}

    def update_models_config(self, config: dict) -> dict:
        missing = [f for f in MODELS_CONFIG_FIELDS if f not in config]
        if missing:
            # A partial body would null the missing fields (the pinned models, the order).
            raise ValueError(f"models config body is missing {', '.join(missing)}")
        body = self._call(
            "POST", "/api/v1/configs/models", {f: config[f] for f in MODELS_CONFIG_FIELDS}
        )
        return dict(body) if isinstance(body, dict) else {}

    def get_model(self, model_id: str) -> dict | None:
        """The model's own row (workspace model or base-model override), or None if it has none."""
        try:
            body = self._call("GET", "/api/v1/models/model?" + urlencode({"id": model_id}))
        except net.HttpError as e:
            if e.status == 404:
                return None
            raise
        return dict(body) if isinstance(body, dict) else None

    def update_model(self, row: dict, meta: dict) -> dict:
        """Write `meta` to a model's row, sending the rest of its form back unchanged."""
        if row.get("write_access") is False:
            # Without write access the GET strips `params`; sending that back would wipe them.
            raise net.HttpError(self.base_url, 403, f"no write access to model {row.get('id')}")
        form = {f: row.get(f) for f in MODEL_FORM_FIELDS}
        form["meta"] = meta
        form["params"] = form["params"] or {}
        body = self._call("POST", "/api/v1/models/model/update", form)
        return dict(body) if isinstance(body, dict) else {}

    def create_model(self, form: dict) -> dict:
        body = self._call("POST", "/api/v1/models/create", form)
        return dict(body) if isinstance(body, dict) else {}

    def update_model_form(self, form: dict) -> dict:
        """Write a whole ModelForm (`id`, `base_model_id`, `name`, `meta`, `params`, ...)."""
        body = self._call("POST", "/api/v1/models/model/update", form)
        return dict(body) if isinstance(body, dict) else {}

    def delete_model(self, model_id: str) -> bool:
        return bool(self._call("POST", "/api/v1/models/model/delete", {"id": model_id}))

    # --- Functions (findings §10; admin only). A missing ID answers 401 "not found", so
    # existence is checked through the list. ---

    def list_functions(self) -> list[dict]:
        body = self._call("GET", "/api/v1/functions/")
        return [f for f in body or [] if isinstance(f, dict)] if isinstance(body, list) else []

    def get_function(self, function_id: str) -> dict | None:
        """The whole function (content included), or None if there is no such ID."""
        if not any(f.get("id") == function_id for f in self.list_functions()):
            return None
        body = self._call("GET", f"/api/v1/functions/id/{quote(function_id)}")
        return dict(body) if isinstance(body, dict) else None

    def create_function(self, form: dict) -> dict:
        body = self._call("POST", "/api/v1/functions/create", form)
        return dict(body) if isinstance(body, dict) else {}

    def update_function(self, function_id: str, form: dict) -> dict:
        body = self._call("POST", f"/api/v1/functions/id/{quote(function_id)}/update", form)
        return dict(body) if isinstance(body, dict) else {}

    def toggle_function(self, function_id: str) -> dict:
        """Flip `is_active` (Open WebUI has no "set")."""
        body = self._call("POST", f"/api/v1/functions/id/{quote(function_id)}/toggle")
        return dict(body) if isinstance(body, dict) else {}

    def toggle_function_global(self, function_id: str) -> dict:
        """Flip `is_global`."""
        body = self._call("POST", f"/api/v1/functions/id/{quote(function_id)}/toggle/global")
        return dict(body) if isinstance(body, dict) else {}

    def get_function_valves(self, function_id: str) -> dict:
        body = self._call("GET", f"/api/v1/functions/id/{quote(function_id)}/valves")
        return dict(body) if isinstance(body, dict) else {}

    def update_function_valves(self, function_id: str, valves: dict) -> dict:
        body = self._call(
            "POST", f"/api/v1/functions/id/{quote(function_id)}/valves/update", valves
        )
        return dict(body) if isinstance(body, dict) else {}

    def delete_function(self, function_id: str) -> bool:
        return bool(self._call("DELETE", f"/api/v1/functions/id/{quote(function_id)}/delete"))

    def list_models(self) -> list[dict]:
        body = self._call("GET", "/api/models")
        data = body.get("data") if isinstance(body, dict) else body
        return [m for m in data or [] if isinstance(m, dict)]


def normalize_openai(cfg: dict) -> dict:
    urls = list(cfg.get("OPENAI_API_BASE_URLS") or [])
    keys = list(cfg.get("OPENAI_API_KEYS") or [])
    keys = (keys + [""] * len(urls))[: len(urls)]
    configs = cfg.get("OPENAI_API_CONFIGS") or {}
    return {
        "ENABLE_OPENAI_API": cfg.get("ENABLE_OPENAI_API"),
        "OPENAI_API_BASE_URLS": urls,
        "OPENAI_API_KEYS": keys,
        "OPENAI_API_CONFIGS": {str(k): v for k, v in configs.items()},
    }


def is_local_model(m: dict) -> bool:
    return m.get("connection_type") == "local" or m.get("owned_by") == "ollama"
