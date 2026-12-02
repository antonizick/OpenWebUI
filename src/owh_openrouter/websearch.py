"""Pure functions for `owh-openrouter web-search` (ADR-0027, ADR-0028, findings §9).

Open WebUI turns a new chat's Web Search toggle on when every selected model lists
`web_search` in `info.meta.defaultFeatureIds` and does not have `capabilities.web_search`
switched off (the frontend's `capabilities[f] ?? true`). The global default
`models.default_metadata` fills in every key a model's own meta leaves unset (`None`), and
merges `capabilities` key by key with the model's own keys winning (`utils/models.py`).

So `on` adds `web_search` to the global `defaultFeatureIds` (every model without a setting of
its own inherits it, including models added later) and fixes the non-image models whose own
setting would override it. Image models, matched by the patterns in
`config/web-search-exclude.txt`, are never edited.
"""

from __future__ import annotations

import copy
import fnmatch
from dataclasses import dataclass, field
from pathlib import Path

FEATURE = "web_search"
DFI = "defaultFeatureIds"
CAPS = "capabilities"


# --- exclusion list ----------------------------------------------------------------------


def load_patterns(path: Path) -> list[str]:
    """Shell-style model-ID patterns, one per line; `#` comments and blank lines ignored."""
    out = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if line:
            out.append(line)
    return out


def is_excluded(model_id: str, patterns: list[str]) -> bool:
    return any(fnmatch.fnmatchcase(model_id, p) for p in patterns)


# --- Open WebUI's rules, reproduced ------------------------------------------------------


def _capable(meta: dict) -> bool:
    v = (meta.get(CAPS) or {}).get(FEATURE)
    return v is None or bool(v)


def starts_on(meta: dict | None) -> bool:
    """Would a new chat on a model with this effective meta open with Web Search on?"""
    meta = meta or {}
    return FEATURE in (meta.get(DFI) or []) and _capable(meta)


def merge_default(own: dict | None, default: dict | None) -> dict:
    """A model's effective meta under the global default (v0.13.5 `utils/models.py` ~l. 369)."""
    default = default or {}
    if own is None:
        return copy.deepcopy(default)
    meta = copy.deepcopy(own)
    for key, value in default.items():
        if key == CAPS:
            meta[CAPS] = {**value, **(meta.get(CAPS) or {})}
        elif meta.get(key) is None:
            meta[key] = copy.deepcopy(value)
    return meta


def effective_meta(model: dict) -> dict:
    """The meta that `/api/models` reports for one model (after the merge)."""
    info = model.get("info")
    meta = info.get("meta") if isinstance(info, dict) else None
    return meta if isinstance(meta, dict) else {}


def has_row(model: dict) -> bool:
    """True if the model has its own row (a workspace model or a base-model override).

    A model without one either has no `info`, or (with a global default set) an `info` that
    holds only `meta`; a row's `info` is the row itself and carries its `id`.
    """
    info = model.get("info")
    return isinstance(info, dict) and bool(info.get("id"))


# --- plans -------------------------------------------------------------------------------


@dataclass
class ModelEdit:
    id: str
    row: dict  # the row as read (GET /api/v1/models/model)
    meta_after: dict

    @property
    def meta_before(self) -> dict:
        return dict(self.row.get("meta") or {})


@dataclass
class WebSearchPlan:
    default_before: dict | None
    default_after: dict | None
    edits: list[ModelEdit] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def default_changes(self) -> bool:
        return self.default_before != self.default_after

    @property
    def changes(self) -> bool:
        return self.default_changes or bool(self.edits)


def plan_on(
    models_config: dict, models: list[dict], rows: dict[str, dict], patterns: list[str]
) -> WebSearchPlan:
    """Global default plus per-model fixes so every non-image model starts with web search on.

    `rows` maps model ID -> its own row, for every model that has one. A second run on the
    result is an empty plan.
    """
    before = models_config.get("DEFAULT_MODEL_METADATA")
    after = copy.deepcopy(before) if isinstance(before, dict) else {}
    dfi = list(after.get(DFI) or [])
    if FEATURE not in dfi:
        dfi.append(FEATURE)
    after[DFI] = dfi
    p = WebSearchPlan(before, after if after != before else before)

    for m in models:
        mid = str(m.get("id", ""))
        row = rows.get(mid)
        own = dict(row.get("meta") or {}) if row else None
        if is_excluded(mid, patterns):
            if starts_on(merge_default(own, after)):
                p.notes.append(
                    f"warning: {mid} is on the exclusion list but would start with web search "
                    "on (it has no `capabilities.web_search: false` of its own); not edited"
                )
            continue
        if row is None:
            continue  # inherits the global default whole
        new = copy.deepcopy(own)
        if new.get(DFI) is not None and FEATURE not in new[DFI]:
            new[DFI] = [*new[DFI], FEATURE]
        caps = new.get(CAPS)
        if isinstance(caps, dict) and not _capable(new):
            new[CAPS] = {**caps, FEATURE: True}
        if new != own:
            p.edits.append(ModelEdit(mid, row, new))
    return p


def restore_key(current: dict | None, before: dict | None, key: str) -> dict | None:
    """`current` with `key` put back as it was in `before` (removed if it was absent)."""
    out = copy.deepcopy(current) if isinstance(current, dict) else {}
    if isinstance(before, dict) and key in before:
        out[key] = copy.deepcopy(before[key])
    else:
        out.pop(key, None)
    if not out and not isinstance(before, dict):
        return before  # was null (or missing) and nothing else was added since
    return out


def restore_meta(current: dict, before: dict) -> dict:
    """Put back what `on` may change: `defaultFeatureIds` and `capabilities.web_search`."""
    out = restore_key(current, before, DFI) or {}
    caps_now = out.get(CAPS)
    caps_before = before.get(CAPS)
    if isinstance(caps_now, dict):
        caps = restore_key(caps_now, caps_before, FEATURE)
        if caps is None or (not caps and CAPS not in before):
            out.pop(CAPS, None)
        else:
            out[CAPS] = caps
    return out


def merge_snapshots(snaps: list[dict]) -> tuple[dict | None, dict[str, dict]]:
    """The pre-OWH values across every web-search snapshot, oldest first.

    The global default comes from the oldest; each model's meta from the oldest snapshot
    that holds it (a later `on` may have edited a model added after the first one).
    """
    if not snaps:
        raise ValueError("no web-search snapshot")
    default_before = snaps[0]["before"]["default_metadata"]
    models: dict[str, dict] = {}
    for s in snaps:
        for mid, meta in s["before"]["models"].items():
            models.setdefault(mid, meta)
    return default_before, models


def plan_off(
    models_config: dict,
    rows: dict[str, dict],
    default_before: dict | None,
    models_before: dict[str, dict],
) -> WebSearchPlan:
    current = models_config.get("DEFAULT_MODEL_METADATA")
    after = restore_key(current, default_before, DFI)
    p = WebSearchPlan(current, after)
    for mid, meta_before in sorted(models_before.items()):
        row = rows.get(mid)
        if row is None:
            p.notes.append(f"{mid}: no longer exists; nothing to restore")
            continue
        own = dict(row.get("meta") or {})
        new = restore_meta(own, meta_before)
        if new != own:
            p.edits.append(ModelEdit(mid, row, new))
    return p


# --- display -----------------------------------------------------------------------------


def view(default: dict | None, metas: dict[str, dict]) -> dict[str, object]:
    """Flatten to path -> value for `plan.diff`."""
    out: dict[str, object] = {}
    d = default if isinstance(default, dict) else {}
    out[f"DEFAULT_MODEL_METADATA.{DFI}"] = d.get(DFI)
    for mid, meta in sorted(metas.items()):
        out[f"model[{mid}].{DFI}"] = meta.get(DFI)
        out[f"model[{mid}].{CAPS}.{FEATURE}"] = (meta.get(CAPS) or {}).get(FEATURE)
    return out


def views(p: WebSearchPlan) -> tuple[dict[str, object], dict[str, object]]:
    before = view(p.default_before, {e.id: e.meta_before for e in p.edits})
    after = view(p.default_after, {e.id: e.meta_after for e in p.edits})
    return before, after
