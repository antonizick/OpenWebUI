"""The pure web-search logic (Phase 07a): Open WebUI's rules, `plan_on`, `plan_off`."""

import copy
from pathlib import Path

import pytest

from owh_openrouter import websearch as ws

ROOT = Path(__file__).resolve().parents[1]
PATTERNS = ws.load_patterns(ROOT / "config" / "web-search-exclude.txt")
CONFIG = {
    "DEFAULT_MODELS": "",
    "DEFAULT_PINNED_MODELS": "pinned",
    "MODEL_ORDER_LIST": [],
    "DEFAULT_MODEL_METADATA": {},
    "DEFAULT_MODEL_PARAMS": {},
}


def row(mid, meta, base=None):
    return {"id": mid, "base_model_id": base, "name": mid, "meta": meta, "params": {}}


def listed(mid, r=None):
    """An /api/models entry before any global default (rows carry `info` = the row)."""
    return {"id": mid, "info": copy.deepcopy(r)} if r else {"id": mid}


# --- the exclusion list ------------------------------------------------------------------


@pytest.mark.parametrize(
    "mid",
    [
        "OR.google/gemini-3.1-flash-lite-image",
        "OR.google/gemini-3.1-flash-image",
        "OR.openai/gpt-5-image",
        "OR.openai/gpt-5-image-mini",
        "local-image-realvisxl",
    ],
)
def test_repo_list_excludes_the_five_live_image_models(mid):
    assert ws.is_excluded(mid, PATTERNS)


@pytest.mark.parametrize(
    "mid",
    [
        "qwen3:8b",
        "qwen3-8b-web",
        "OR.anthropic/claude-sonnet-5.5",
        "OR.google/gemini-4-hydrogen",
        "OR.z-ai/glm-5.3-flash",
        "hf.co/DavidAU/Qwen3.5-9B-The-Defiant-Fable-Uncensored-Heretic-NEO-IMATRIX-MAX-MTP-GGUF:Q4_K_M",
        "nomic-embed-text:latest",
        "imagery-chat",
    ],
)
def test_repo_list_keeps_text_models(mid):
    assert not ws.is_excluded(mid, PATTERNS)


def test_load_patterns_ignores_comments(tmp_path):
    f = tmp_path / "x.txt"
    f.write_text("# c\n\n a-*  # trailing\nb\n")
    assert ws.load_patterns(f) == ["a-*", "b"]


# --- Open WebUI's rules --------------------------------------------------------------------


@pytest.mark.parametrize(
    ("meta", "on"),
    [
        (None, False),
        ({}, False),
        ({"defaultFeatureIds": ["web_search"]}, True),
        ({"defaultFeatureIds": ["web_search"], "capabilities": {}}, True),
        ({"defaultFeatureIds": ["web_search"], "capabilities": {"web_search": None}}, True),
        ({"defaultFeatureIds": ["web_search"], "capabilities": {"web_search": True}}, True),
        ({"defaultFeatureIds": ["web_search"], "capabilities": {"web_search": False}}, False),
        ({"defaultFeatureIds": ["image_generation"]}, False),
        ({"defaultFeatureIds": None}, False),
    ],
)
def test_starts_on_mirrors_the_frontend(meta, on):
    assert ws.starts_on(meta) is on


def test_merge_default_follows_v0135():
    d = {"defaultFeatureIds": ["web_search"], "capabilities": {"vision": True, "web_search": True}}
    assert ws.merge_default(None, d) == d
    own = {"defaultFeatureIds": ["image_generation"], "capabilities": {"web_search": False}}
    got = ws.merge_default(own, d)
    assert got["defaultFeatureIds"] == ["image_generation"]  # own value wins when not None
    assert got["capabilities"] == {"vision": True, "web_search": False}  # own keys win
    assert ws.merge_default({"defaultFeatureIds": None}, d)["defaultFeatureIds"] == ["web_search"]
    assert ws.merge_default({"defaultFeatureIds": []}, d)["defaultFeatureIds"] == []
    assert ws.merge_default({"x": 1}, None) == {"x": 1}


def test_has_row_and_effective_meta():
    assert not ws.has_row({"id": "a"})
    assert not ws.has_row({"id": "a", "info": {"meta": {"defaultFeatureIds": ["web_search"]}}})
    assert ws.has_row({"id": "a", "info": {"id": "a", "meta": {}}})
    assert ws.effective_meta({"id": "a"}) == {}
    assert ws.effective_meta({"id": "a", "info": {"meta": {"k": 1}}}) == {"k": 1}
    assert ws.effective_meta({"id": "a", "info": {"meta": None}}) == {}


# --- plan_on -------------------------------------------------------------------------------


def live_like():
    """The live instance on 2026-12-02 (findings §9.5), cut down."""
    rows = {
        "qwen3:8b": row(
            "qwen3:8b",
            {
                "defaultFeatureIds": ["web_search", "image_generation", "code_interpreter"],
                "capabilities": {"web_search": True},
            },
        ),
        "qwen3-8b-web": row(
            "qwen3-8b-web",
            {"defaultFeatureIds": ["web_search"], "capabilities": {"web_search": True}},
            "qwen3:8b",
        ),
        "OR.openai/gpt-5-image": row(
            "OR.openai/gpt-5-image", {"capabilities": {"web_search": False}}
        ),
        "local-image-realvisxl": row(
            "local-image-realvisxl",
            {"defaultFeatureIds": ["image_generation"], "capabilities": {"web_search": False}},
            "qwen3:4b-instruct",
        ),
    }
    ids = ["qwen3:8b", "qwen3-8b-web", "qwen3:4b-instruct", "OR.vendor/text"]
    ids += ["OR.openai/gpt-5-image", "local-image-realvisxl"]
    models = [listed(i, rows.get(i)) for i in ids]
    return models, rows


def test_plan_on_live_needs_only_the_global_default():
    models, rows = live_like()
    p = ws.plan_on(CONFIG, models, rows, PATTERNS)
    assert p.default_before == {}
    assert p.default_after == {"defaultFeatureIds": ["web_search"]}
    assert p.edits == []
    assert p.notes == []
    for m in models:
        own = rows.get(m["id"], {}).get("meta") if m["id"] in rows else None
        on = ws.starts_on(ws.merge_default(own, p.default_after))
        assert on is not ws.is_excluded(m["id"], PATTERNS), m["id"]


def test_plan_on_keeps_other_default_keys_and_order():
    config = {
        **CONFIG,
        "DEFAULT_MODEL_METADATA": {"defaultFeatureIds": ["code_interpreter"], "tags": ["x"]},
    }
    p = ws.plan_on(config, [], {}, PATTERNS)
    assert p.default_after == {
        "defaultFeatureIds": ["code_interpreter", "web_search"],
        "tags": ["x"],
    }
    assert config["DEFAULT_MODEL_METADATA"]["defaultFeatureIds"] == ["code_interpreter"]


def test_plan_on_null_default():
    p = ws.plan_on({**CONFIG, "DEFAULT_MODEL_METADATA": None}, [], {}, PATTERNS)
    assert p.default_before is None and p.default_after == {"defaultFeatureIds": ["web_search"]}


def test_plan_on_fixes_own_settings_of_text_models_only():
    rows = {
        "custom": row("custom", {"defaultFeatureIds": ["code_interpreter"], "x": 1}, "qwen3:8b"),
        "empty": row("empty", {"defaultFeatureIds": []}),
        "nocap": row("nocap", {"capabilities": {"web_search": False, "vision": True}}),
        "unset": row("unset", {"description": "d"}),
        "pic-image": row("OR.v/pic-image", {"description": "no settings"}),
    }
    models = [listed(i, rows[i]) for i in ("custom", "empty", "nocap", "unset")]
    models.append(listed("OR.v/pic-image", rows["pic-image"]))
    rows["OR.v/pic-image"] = rows.pop("pic-image")
    p = ws.plan_on(CONFIG, models, rows, PATTERNS)
    got = {e.id: e.meta_after for e in p.edits}
    assert got == {
        "custom": {"defaultFeatureIds": ["code_interpreter", "web_search"], "x": 1},
        "empty": {"defaultFeatureIds": ["web_search"]},
        "nocap": {"capabilities": {"web_search": True, "vision": True}},
    }
    assert rows["custom"]["meta"]["defaultFeatureIds"] == ["code_interpreter"]  # not mutated
    assert p.edits[0].meta_before == {"defaultFeatureIds": ["code_interpreter"], "x": 1}
    # An image model without its own capability switch-off would start on: warned, not edited.
    assert any("OR.v/pic-image" in n and "warning" in n for n in p.notes)


def test_plan_on_twice_is_empty():
    models, rows = live_like()
    rows["custom"] = row("custom", {"defaultFeatureIds": ["code_interpreter"]})
    models.append(listed("custom", rows["custom"]))
    p = ws.plan_on(CONFIG, models, rows, PATTERNS)
    assert p.changes
    config2 = {**CONFIG, "DEFAULT_MODEL_METADATA": p.default_after}
    for e in p.edits:
        rows[e.id] = {**rows[e.id], "meta": e.meta_after}
    p2 = ws.plan_on(config2, models, rows, PATTERNS)
    assert not p2.changes and p2.edits == [] and not p2.default_changes


# --- plan_off ------------------------------------------------------------------------------


def test_restore_key():
    assert ws.restore_key({"a": 1, "k": [2]}, {"k": [1]}, "k") == {"a": 1, "k": [1]}
    assert ws.restore_key({"k": [2]}, {}, "k") == {}
    assert ws.restore_key({"k": [2]}, None, "k") is None
    assert ws.restore_key({"k": [2], "a": 1}, None, "k") == {"a": 1}
    assert ws.restore_key(None, {"k": 1}, "k") == {"k": 1}


def test_restore_meta():
    before = {"defaultFeatureIds": ["code_interpreter"], "capabilities": {"web_search": False}}
    now = {
        "defaultFeatureIds": ["code_interpreter", "web_search"],
        "capabilities": {"web_search": True},
        "d": 1,
    }
    assert ws.restore_meta(now, before) == {**before, "d": 1}
    assert ws.restore_meta({"defaultFeatureIds": ["web_search"]}, {}) == {}
    assert ws.restore_meta(
        {"capabilities": {"web_search": True, "vision": True}}, {"capabilities": {"vision": True}}
    ) == {"capabilities": {"vision": True}}
    assert ws.restore_meta({"capabilities": {"web_search": True}}, {}) == {}


def test_on_then_off_round_trip():
    models, rows = live_like()
    rows["custom"] = row("custom", {"defaultFeatureIds": ["code_interpreter"]})
    rows["nocap"] = row("nocap", {"capabilities": {"web_search": False}})
    models += [listed("custom", rows["custom"]), listed("nocap", rows["nocap"])]
    original = copy.deepcopy(rows)
    p = ws.plan_on(CONFIG, models, rows, PATTERNS)
    snap = {
        "before": {
            "default_metadata": p.default_before,
            "models": {e.id: e.meta_before for e in p.edits},
        }
    }
    config2 = {**CONFIG, "DEFAULT_MODEL_METADATA": p.default_after}
    for e in p.edits:
        rows[e.id] = {**rows[e.id], "meta": e.meta_after}
    d, m = ws.merge_snapshots([snap])
    off = ws.plan_off(config2, rows, d, m)
    assert off.default_after == {}
    for e in off.edits:
        rows[e.id] = {**rows[e.id], "meta": e.meta_after}
    assert rows == original
    assert not ws.plan_off({**CONFIG}, rows, d, m).changes


def test_merge_snapshots_takes_the_oldest_value_per_model():
    s1 = {"before": {"default_metadata": {}, "models": {"a": {"defaultFeatureIds": []}}}}
    s2 = {
        "before": {
            "default_metadata": {"defaultFeatureIds": ["web_search"]},
            "models": {"a": {"defaultFeatureIds": ["web_search"]}, "b": {"x": 1}},
        }
    }
    d, m = ws.merge_snapshots([s1, s2])
    assert d == {} and m == {"a": {"defaultFeatureIds": []}, "b": {"x": 1}}
    with pytest.raises(ValueError):
        ws.merge_snapshots([])


def test_plan_off_notes_a_deleted_model():
    p = ws.plan_off(CONFIG, {}, {}, {"gone": {}})
    assert not p.changes and "gone: no longer exists" in p.notes[0]


def test_views_and_diff_show_only_changes():
    from owh_openrouter import plan

    rows = {"custom": row("custom", {"defaultFeatureIds": ["code_interpreter"]})}
    p = ws.plan_on(CONFIG, [listed("custom", rows["custom"])], rows, PATTERNS)
    lines = plan.diff(*ws.views(p))
    assert lines == [
        "~ DEFAULT_MODEL_METADATA.defaultFeatureIds: None -> ['web_search']",
        "~ model[custom].defaultFeatureIds: ['code_interpreter'] -> "
        "['code_interpreter', 'web_search']",
    ]
