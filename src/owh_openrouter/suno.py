"""Pure functions for `owh-openrouter suno` (Phase 07b ADR-0029, Phase 07c ADR-0032).

`install` puts three objects into Open WebUI through its admin API:

- the Filter Function `owh_suno_audio` (`functions/owh_suno_audio.py`), active, never global;
- the Workspace model `owh-suno-style-writer` ("Suno Style Writer"), based on
  `OR.google/gemini-4-carbon`, with the system prompt from `config/suno/system-prompt.md` and
  the filter attached through `meta.filterIds`;
- the Workspace model `owh-suno-lyric-writer` ("Suno Lyric Writer", Phase 07c), based on
  `LYRIC_BASE`, with the system prompt from `config/suno/lyric-writer-prompt.md`, no filter
  and every capability off, so no audio, Whisper transcript or file tool ever reaches it.

All carry `meta.owh = {"managed": true, "sha256": ...}`. OWH only ever updates or deletes an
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
# The Lyric Writer's base model, chosen by the Phase 07c side-by-side (ADR-0033).
LYRIC_UPSTREAM = "deepseek/deepseek-v4.1-flash-1017"
LYRIC_BASE = f"{PREFIX}.{LYRIC_UPSTREAM}"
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
LYRIC_ID = "owh-suno-lyric-writer"
LYRIC_NAME = "Suno Lyric Writer"
LYRIC_DESCRIPTION = (
    "After Suno Style Writer, switch to this in the same chat: brief, pitches, a scored "
    "original lyric with Suno tags, rewrites and a song pack."
)
VALVES = {"max_mb": 20.0, "formats": "mp3,wav,flac,m4a,ogg,aac"}
MARK = "owh"
# What the Style Writer must and must not do (findings §10.3):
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
# The Lyric Writer has everything off (ADR-0032, findings §10.2/§11.1): file_context off so the
# chat's earlier MP3 is never RAG-injected as its Whisper transcript, builtin_tools off so there
# are no <attached_files> tags or file tools, and web search off entirely.
LYRIC_CAPABILITIES = dict.fromkeys(CAPABILITIES, False)


@dataclass(frozen=True)
class ModelSpec:
    """One OWH-managed Suno workspace model."""

    id: str
    name: str
    description: str
    base: str
    upstream: str  # the OpenRouter ID that must be on the allowlist
    capabilities: dict
    filter_ids: tuple[str, ...]
    before_key: str  # its key in a suno snapshot's `before`


STYLE = ModelSpec(
    MODEL_ID,
    MODEL_NAME,
    MODEL_DESCRIPTION,
    BASE_MODEL,
    CARBON,
    CAPABILITIES,
    (FUNCTION_ID,),
    "model",
)
LYRIC = ModelSpec(
    LYRIC_ID,
    LYRIC_NAME,
    LYRIC_DESCRIPTION,
    LYRIC_BASE,
    LYRIC_UPSTREAM,
    LYRIC_CAPABILITIES,
    (),
    "lyric_model",
)
SPECS = (STYLE, LYRIC)
SPEC_BY_ID = {sp.id: sp for sp in SPECS}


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


def model_form(spec: ModelSpec, system_prompt: str) -> dict:
    meta = {
        "description": spec.description,
        "capabilities": dict(spec.capabilities),
        "defaultFeatureIds": [],
        "filterIds": list(spec.filter_ids),
    }
    params = {"system": system_prompt}
    form = {
        "id": spec.id,
        "base_model_id": spec.base,
        "name": spec.name,
        "meta": meta,
        "params": params,
        "is_active": True,
    }
    meta[MARK] = {"managed": True, "sha256": digest(spec.base, spec.name, meta, params)}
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
    """Ordered steps; each is (object, action, detail). Empty means nothing to do.

    The object is `function <id>` or `model <id>`; `model_forms` holds one form per model.
    """

    steps: list[tuple[str, str, str]] = field(default_factory=list)
    function_form: dict | None = None
    model_forms: dict[str, dict] = field(default_factory=dict)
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


Models = dict[str, "dict | None"]


def plan_install(
    fn: dict | None,
    valves: dict | None,
    models: Models,
    content: str,
    prompts: dict[str, str],
) -> SunoPlan:
    """Steps that bring the function and both models to the repo's versions. Raises Foreign.

    `models` and `prompts` are keyed by model ID (`SPECS`); a missing model is None.
    """
    objs = [(fn, f"function {FUNCTION_ID}")]
    objs += [(models.get(sp.id), f"model {sp.id}") for sp in SPECS]
    for obj, what in objs:
        if obj is not None and not is_managed(obj):
            raise Foreign(
                f"{what} already exists and was not made by OWH; rename or delete it in Open "
                "WebUI first (OWH never changes objects it did not create)"
            )
    p = SunoPlan(
        function_form=function_form(content),
        model_forms={sp.id: model_form(sp, prompts[sp.id]) for sp in SPECS},
    )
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
    for sp in SPECS:
        m, row = f"model {sp.id}", models.get(sp.id)
        if row is None:
            detail = f"base {sp.base}, " + (
                f"filter {', '.join(sp.filter_ids)}" if sp.filter_ids else "no filter"
            )
            p.steps.append((m, "create", detail))
        else:
            diff = model_differs(row, p.model_forms[sp.id])
            if diff:
                p.steps.append((m, "update", ", ".join(diff)))
    p.valves = dict(VALVES)
    return p


def plan_remove(
    fn: dict | None, valves: dict | None, models: Models, before: dict | None
) -> SunoPlan:
    """Steps that take the function and both models back to the snapshot's `before`.

    `before` is {"function", "valves", "model", "lyric_model"} from the earliest suno snapshot
    (None if there is none, which counts as "nothing existed"). A 07b-era snapshot has no
    `lyric_model` key: the Lyric Writer did not exist then. Only OWH-managed objects are
    touched, and the models go before the function they may use.
    """
    before = before or {}
    p = SunoPlan()
    for sp in SPECS:
        m, row, prior = f"model {sp.id}", models.get(sp.id), before.get(sp.before_key)
        if row is not None and not is_managed(row):
            p.notes.append(f"{m} was not made by OWH; left alone")
        elif prior is None:
            if row is not None:
                p.steps.append((m, "delete", ""))
        else:
            p.model_forms[sp.id] = form_of_model(prior)
            if row is None:
                p.steps.append((m, "create", "restore the prior version"))
            elif model_differs(row, p.model_forms[sp.id]):
                p.steps.append((m, "update", "restore the prior version"))

    f, prior_fn = f"function {FUNCTION_ID}", before.get("function")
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
    models: Models,
    listed: list[dict],
    content: str,
    prompts: dict[str, str],
    excluded: dict[str, bool],
) -> dict:
    """What `suno status` shows; `problems` is empty when everything is as `install` leaves it.

    `models`, `prompts` and `excluded` are keyed by model ID.
    """
    ids = {str(m.get("id")) for m in listed}
    r: dict = {
        "carbon_listed": BASE_MODEL in ids,
        "lyric_base_listed": LYRIC_BASE in ids,
        "model_listed": MODEL_ID in ids,
    }
    problems = []
    for base in dict.fromkeys(sp.base for sp in SPECS):
        if base not in ids:
            problems.append(f"{base} is not in the model list (run `apply`)")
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
    r["models"] = {}
    for sp in SPECS:
        row = models.get(sp.id)
        if row is None:
            r["models"][sp.id] = None
            problems.append(f"model {sp.id} is not installed")
            if not excluded.get(sp.id):
                problems.append(f"{sp.id} is not on the web-search exclusion list")
            continue
        meta = row.get("meta") or {}
        filters = list(meta.get("filterIds") or [])
        caps = meta.get("capabilities") or {}
        mm = r["models"][sp.id] = {
            "managed": is_managed(row),
            "name": row.get("name"),
            "base": row.get("base_model_id"),
            "filters": filters,
            "capabilities_on": sorted(k for k, v in caps.items() if v),
            "listed": sp.id in ids,
            "web_search_excluded": bool(excluded.get(sp.id)),
            "matches_repo": not model_differs(row, model_form(sp, prompts[sp.id])),
        }
        if not mm["managed"]:
            problems.append(f"model {sp.id} was not made by OWH")
        if mm["base"] != sp.base:
            problems.append(f"model {sp.id} is based on {mm['base']}, not {sp.base}")
        if filters != list(sp.filter_ids):
            want = f"the {', '.join(sp.filter_ids)} filter" if sp.filter_ids else "no filter"
            problems.append(f"model {sp.id} must have {want} (has {filters or 'none'})")
        if not mm["matches_repo"]:
            problems.append(f"model {sp.id} differs from the repo (run `suno install`)")
        if not mm["listed"]:
            problems.append(f"model {sp.id} is not in the model list")
        if not mm["web_search_excluded"]:
            problems.append(f"{sp.id} is not on the web-search exclusion list")
    r["problems"] = problems
    return r
