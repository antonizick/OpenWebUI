"""Pure functions for `owh-openrouter suno` (Phase 07b, ADR-0029, findings §10).

`install` puts two objects into Open WebUI through its admin API:

- the Filter Function `owh_suno_audio` (`functions/owh_suno_audio.py`), active, never global;
- the Workspace model `owh-suno-style-writer` ("Suno Style Writer"), based on
  `OR.google/gemini-4-carbon`, with the system prompt from `config/suno/system-prompt.md` and
  the filter attached through `meta.filterIds`.

Both carry `meta.owh = {"managed": true, "sha256": ...}`. OWH only ever updates or deletes an
object with that marker; a same-ID object without it is refused.
"""

from __future__ import annotations

import copy
import hashlib
import json
from dataclasses import dataclass, field

from .plan import PREFIX

CARBON = "google/gemini-4-carbon"
BASE_MODEL = f"{PREFIX}.{CARBON}"
FUNCTION_ID = "owh_suno_audio"
FUNCTION_NAME = "OWH Suno audio passthrough"
FUNCTION_DESCRIPTION = (
    "Sends audio attached to a message to the model as input_audio instead of the Whisper "
    "transcript. Attached only to Suno Style Writer (OWH, ADR-0029)."
)
MODEL_ID = "owh-suno-style-writer"
MODEL_NAME = "Suno Style Writer"
MODEL_DESCRIPTION = (
    "Attach an MP3: Gemini 4 Carbon listens and writes a Suno Style and Exclude styles phrase."
)
VALVES = {"max_mb": 20.0, "formats": "mp3,wav,flac,m4a,ogg,aac"}
MARK = "owh"
# What the Suno model must and must not do (findings §10.3):
#   file_upload on; web search, image generation and code interpreter off (ADR-0027/0029);
#   builtin_tools off, so Open WebUI adds no <attached_files> tags or file-reading tools that
#   would lead the model to the Whisper transcript or the file name;
#   file_context on, so non-audio attachments still reach the model as text, as for any model.
CAPABILITIES = {
    "file_upload": True,
    "file_context": True,
    "builtin_tools": False,
    "web_search": False,
    "image_generation": False,
    "code_interpreter": False,
}


class Foreign(Exception):
    """A same-ID function or model exists that OWH did not make."""


def digest(*parts: object) -> str:
    h = hashlib.sha256()
    for p in parts:
        h.update(p if isinstance(p, bytes) else json.dumps(p, sort_keys=True).encode())
    return h.hexdigest()


def is_managed(obj: dict | None) -> bool:
    mark = ((obj or {}).get("meta") or {}).get(MARK)
    return isinstance(mark, dict) and mark.get("managed") is True


def function_form(content: str) -> dict:
    return {
        "id": FUNCTION_ID,
        "name": FUNCTION_NAME,
        "content": content,
        "meta": {
            "description": FUNCTION_DESCRIPTION,
            MARK: {"managed": True, "sha256": digest(content.encode())},
        },
    }


def model_form(system_prompt: str) -> dict:
    meta = {
        "description": MODEL_DESCRIPTION,
        "capabilities": dict(CAPABILITIES),
        "defaultFeatureIds": [],
        "filterIds": [FUNCTION_ID],
    }
    params = {"system": system_prompt}
    form = {
        "id": MODEL_ID,
        "base_model_id": BASE_MODEL,
        "name": MODEL_NAME,
        "meta": meta,
        "params": params,
        "is_active": True,
    }
    meta[MARK] = {"managed": True, "sha256": digest(BASE_MODEL, MODEL_NAME, meta, params)}
    return form


def function_differs(row: dict, form: dict) -> list[str]:
    """What an installed function lacks compared with the wanted form (content by hash)."""
    out = []
    want = form["meta"][MARK]["sha256"]
    have = ((row.get("meta") or {}).get(MARK) or {}).get("sha256")
    if have != want:
        out.append(f"content (sha256 {str(have)[:12]} -> {want[:12]})")
    if row.get("name") != form["name"]:
        out.append("name")
    if (row.get("meta") or {}).get("description") != form["meta"]["description"]:
        out.append("description")
    return out


def model_differs(row: dict, form: dict) -> list[str]:
    out = []
    for f in ("base_model_id", "name"):
        if row.get(f) != form[f]:
            out.append(f)
    if (row.get("params") or {}).get("system") != form["params"]["system"]:
        out.append("system prompt")
    meta = row.get("meta") or {}
    for k, v in form["meta"].items():
        if meta.get(k) != v:
            out.append(f"meta.{k}")
    if row.get("is_active") is False:
        out.append("inactive")
    return out


def valves_differ(valves: dict | None) -> bool:
    v = valves or {}
    return any(v.get(k) != want for k, want in VALVES.items())


# --- plans -------------------------------------------------------------------------------


@dataclass
class SunoPlan:
    """Ordered steps; each is (object, action, detail). Empty means nothing to do."""

    steps: list[tuple[str, str, str]] = field(default_factory=list)
    function_form: dict | None = None
    model_form: dict | None = None
    valves: dict | None = None
    notes: list[str] = field(default_factory=list)

    @property
    def changes(self) -> bool:
        return bool(self.steps)

    def lines(self) -> list[str]:
        return [
            f"{obj} {action}" + (f": {detail}" if detail else "")
            for obj, action, detail in self.steps
        ]


def plan_install(
    fn: dict | None, valves: dict | None, model: dict | None, content: str, prompt: str
) -> SunoPlan:
    """Steps that bring the function and model to the repo's versions. Raises Foreign."""
    for obj, what in ((fn, f"function {FUNCTION_ID}"), (model, f"model {MODEL_ID}")):
        if obj is not None and not is_managed(obj):
            raise Foreign(
                f"{what} already exists and was not made by OWH; rename or delete it in Open "
                "WebUI first (OWH never changes objects it did not create)"
            )
    p = SunoPlan(function_form=function_form(content), model_form=model_form(prompt))
    f = f"function {FUNCTION_ID}"
    if fn is None:
        p.steps.append((f, "create", ""))
        p.steps.append((f, "activate", ""))
        p.steps.append((f, "set valves", json.dumps(VALVES, sort_keys=True)))
    else:
        diff = function_differs(fn, p.function_form)
        if diff:
            p.steps.append((f, "update", ", ".join(diff)))
        if not fn.get("is_active"):
            p.steps.append((f, "activate", ""))
        if fn.get("is_global"):
            p.steps.append((f, "make not global", ""))
        if valves_differ(valves):
            p.steps.append((f, "set valves", json.dumps(VALVES, sort_keys=True)))
    m = f"model {MODEL_ID}"
    if model is None:
        p.steps.append((m, "create", f"base {BASE_MODEL}, filter {FUNCTION_ID}"))
    else:
        diff = model_differs(model, p.model_form)
        if diff:
            p.steps.append((m, "update", ", ".join(diff)))
    p.valves = dict(VALVES)
    return p


def plan_remove(
    fn: dict | None, valves: dict | None, model: dict | None, before: dict | None
) -> SunoPlan:
    """Steps that take the function and model back to the snapshot's `before`.

    `before` is {"function", "valves", "model"} from the earliest suno snapshot (None if
    there is none, which counts as "neither existed"). Only OWH-managed objects are touched.
    """
    before = before or {}
    p = SunoPlan()
    m, f = f"model {MODEL_ID}", f"function {FUNCTION_ID}"
    prior_model, prior_fn = before.get("model"), before.get("function")

    if model is not None and not is_managed(model):
        p.notes.append(f"{m} was not made by OWH; left alone")
    elif prior_model is None:
        if model is not None:
            p.steps.append((m, "delete", ""))
    else:
        p.model_form = form_of_model(prior_model)
        if model is None:
            p.steps.append((m, "create", "restore the prior version"))
        elif model_differs(model, p.model_form):
            p.steps.append((m, "update", "restore the prior version"))

    if fn is not None and not is_managed(fn):
        p.notes.append(f"{f} was not made by OWH; left alone")
    elif prior_fn is None:
        if fn is not None:
            p.steps.append((f, "delete", ""))
    else:
        p.function_form = form_of_function(prior_fn)
        p.valves = before.get("valves") or {}
        if fn is None:
            p.steps.append((f, "create", "restore the prior version"))
            fn = {"is_active": False, "is_global": False}
        elif function_differs(fn, p.function_form) or fn.get("content") != prior_fn.get("content"):
            p.steps.append((f, "update", "restore the prior version"))
        if bool(fn.get("is_active")) != bool(prior_fn.get("is_active")):
            p.steps.append((f, "activate" if prior_fn.get("is_active") else "deactivate", ""))
        if bool(fn.get("is_global")) != bool(prior_fn.get("is_global")):
            p.steps.append(
                (f, "make global" if prior_fn.get("is_global") else "make not global", "")
            )
        if p.valves and (valves or {}) != p.valves:
            p.steps.append((f, "set valves", "restore"))
    return p


def form_of_model(row: dict) -> dict:
    form = {k: copy.deepcopy(row.get(k)) for k in ("id", "base_model_id", "name", "meta", "params")}
    form["params"] = form["params"] or {}
    form["meta"] = form["meta"] or {}
    form["is_active"] = row.get("is_active", True) is not False
    return form


def form_of_function(row: dict) -> dict:
    return {k: copy.deepcopy(row.get(k)) for k in ("id", "name", "content", "meta")}


# --- status ------------------------------------------------------------------------------


def status_report(
    fn: dict | None,
    valves: dict | None,
    model: dict | None,
    listed: list[dict],
    content: str,
    prompt: str,
    excluded: bool,
) -> dict:
    """What `suno status` shows; `problems` is empty when everything is as `install` leaves it."""
    ids = {str(m.get("id")) for m in listed}
    r: dict = {"carbon_listed": BASE_MODEL in ids, "model_listed": MODEL_ID in ids}
    problems = []
    if not r["carbon_listed"]:
        problems.append(f"{BASE_MODEL} is not in the model list (run `apply`)")
    if fn is None:
        r["function"] = None
        problems.append(f"function {FUNCTION_ID} is not installed")
    else:
        manifest = (fn.get("meta") or {}).get("manifest") or {}
        r["function"] = {
            "managed": is_managed(fn),
            "active": bool(fn.get("is_active")),
            "global": bool(fn.get("is_global")),
            "version": manifest.get("version"),
            "matches_repo": not function_differs(fn, function_form(content)),
            "valves": valves,
        }
        f = r["function"]
        if not f["managed"]:
            problems.append(f"function {FUNCTION_ID} was not made by OWH")
        if not f["active"]:
            problems.append(f"function {FUNCTION_ID} is not active")
        if f["global"]:
            problems.append(f"function {FUNCTION_ID} is global (it must apply to one model)")
        if not f["matches_repo"]:
            problems.append(f"function {FUNCTION_ID} differs from the repo (run `suno install`)")
        if valves_differ(valves):
            problems.append(f"function {FUNCTION_ID} valves differ from {VALVES}")
    if model is None:
        r["model"] = None
        problems.append(f"model {MODEL_ID} is not installed")
    else:
        meta = model.get("meta") or {}
        r["model"] = {
            "managed": is_managed(model),
            "name": model.get("name"),
            "base": model.get("base_model_id"),
            "filter_attached": FUNCTION_ID in (meta.get("filterIds") or []),
            "web_search_excluded": excluded,
            "matches_repo": not model_differs(model, model_form(prompt)),
        }
        mm = r["model"]
        if not mm["managed"]:
            problems.append(f"model {MODEL_ID} was not made by OWH")
        if mm["base"] != BASE_MODEL:
            problems.append(f"model {MODEL_ID} is based on {mm['base']}, not {BASE_MODEL}")
        if not mm["filter_attached"]:
            problems.append(f"model {MODEL_ID} does not have the {FUNCTION_ID} filter")
        if not mm["matches_repo"]:
            problems.append(f"model {MODEL_ID} differs from the repo (run `suno install`)")
        if not r["model_listed"]:
            problems.append(f"model {MODEL_ID} is not in the model list")
    if not excluded:
        problems.append(f"{MODEL_ID} is not on the web-search exclusion list")
    r["problems"] = problems
    return r
