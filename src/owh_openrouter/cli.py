"""Command-line entry point: `owh-openrouter`.

Secrets (the OpenRouter key, the admin password, the session token) come only from a hidden
prompt, stdin or the 0600 key file, and every line printed or logged goes through `scrub`.
"""

from __future__ import annotations

import argparse
import getpass
import json
import os
import sys
import warnings
from datetime import datetime
from pathlib import Path

from . import (
    __version__,
    allowlist,
    net,
    openrouter,
    paths,
    plan,
    secrets,
    snapshot,
    suno,
    websearch,
    webui,
)
from .errors import OK, VALIDATION, Failed, OwhError, PartialFailure, Refused, ValidationError
from .secrets import redact, scrub

REPO_ROOT = Path(__file__).resolve().parents[2]
REPO_CONFIG = REPO_ROOT / "config"
SUNO_FUNCTION = REPO_ROOT / "functions" / "owh_suno_audio.py"
SUNO_PROMPT = REPO_CONFIG / "suno" / "system-prompt.md"
SUNO_LYRIC_PROMPT = REPO_CONFIG / "suno" / "lyric-writer-prompt.md"
REPO_ALLOWLIST = REPO_CONFIG / "openrouter-models.txt"
REPO_WS_EXCLUDE = REPO_CONFIG / "web-search-exclude.txt"


class Ctx:
    """Resolved options for one run, plus what the action log should say about it."""

    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.config_dir = Path(args.config_dir) if args.config_dir else paths.config_dir()
        self.state_dir = Path(args.state_dir) if args.state_dir else paths.state_dir()
        self.key_path = paths.key_file(self.config_dir)
        self.key_prefix = "-"
        self.detail = ""

    @property
    def webui_url(self) -> str:
        return net.check_url(
            self.args.webui_url, what="Open WebUI", allow_remote=self.args.allow_remote
        )

    @property
    def openrouter_url(self) -> str:
        return net.check_url(self.args.openrouter_url, what="OpenRouter", https_unless_local=True)

    def allowlist_path(self) -> Path:
        return Path(getattr(self.args, "allowlist", None) or REPO_ALLOWLIST)


# --- small helpers -----------------------------------------------------------------------


def say(msg: str = "") -> None:
    print(scrub(msg))


def warn(msg: str) -> None:
    print(scrub(msg), file=sys.stderr)


def confirm(question: str, args: argparse.Namespace) -> bool:
    if getattr(args, "yes", False):
        return True
    try:
        return input(f"{question} [y/N] ").strip().lower() in ("y", "yes")
    except EOFError:
        return False


def read_secret(prompt: str, from_stdin: bool) -> str:
    if from_stdin:
        return sys.stdin.readline().rstrip("\r\n")
    # Without a terminal getpass would fall back to an echoing prompt; refuse instead.
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            return getpass.getpass(prompt)
    except (getpass.GetPassWarning, EOFError):
        raise Refused(
            "no terminal for the hidden prompt; run this in a terminal window "
            "(not through Claude Code's '!'), or use --from-file / --password-stdin"
        ) from None


def log_action(ctx: Ctx, action: str, result: str) -> None:
    try:
        paths.ensure_private_dir(ctx.state_dir)
        log = ctx.state_dir / "owh.log"
        stamp = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")
        line = f"{stamp} {action} {result} key={ctx.key_prefix} {ctx.detail}".rstrip()
        fd = os.open(log, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8") as fh:
            fh.write(scrub(line) + "\n")
    except OSError as e:
        warn(f"warning: could not write the action log: {e}")


def load_key(ctx: Ctx) -> str:
    if not ctx.key_path.exists():
        raise ValidationError(f"no key stored at {ctx.key_path}; run `owh-openrouter set-key`")
    try:
        key = secrets.read_key(ctx.key_path)
    except paths.PermissionProblem as e:
        raise Refused(f"{e}; fix with `chmod 600 {ctx.key_path}`") from None
    secrets.register(key)
    ctx.key_prefix = key[:9]
    return key


def load_allowlist(ctx: Ctx) -> list[str]:
    path = ctx.allowlist_path()
    try:
        ids = allowlist.load(path)
    except FileNotFoundError:
        raise ValidationError(f"allowlist {path} not found") from None
    except allowlist.AllowlistError as e:
        raise ValidationError(f"allowlist {path}: {e}") from None
    if not ids:
        raise ValidationError(
            f"allowlist {path} is empty; add at least one OpenRouter model ID "
            "(an empty list would show all ~470 models and stall the picker when offline)"
        )
    return ids


def check_key_live(ctx: Ctx, key: str) -> dict:
    try:
        return openrouter.OpenRouter(ctx.openrouter_url, key, ctx.args.timeout).key_info()
    except openrouter.KeyRejected as e:
        raise ValidationError(f"OpenRouter: {e}") from None
    except (net.HttpError, net.Unreachable) as e:
        raise Failed(f"OpenRouter key check failed: {e}") from None


def fetch_models(ctx: Ctx) -> list[dict]:
    try:
        return openrouter.OpenRouter(ctx.openrouter_url, timeout=ctx.args.timeout).list_models()
    except (net.HttpError, net.Unreachable) as e:
        raise Failed(f"OpenRouter model list: {e}") from None


def signin(ctx: Ctx) -> webui.WebUI:
    a = ctx.args
    ui = webui.WebUI(ctx.webui_url, a.timeout)
    try:
        ui.version()
    except (net.HttpError, net.Unreachable) as e:
        raise Failed(f"Open WebUI is not answering at {ui.base_url}: {e}") from None
    email = a.email
    if not email:
        try:
            email = input("Open WebUI admin e-mail: ").strip()
        except EOFError:
            email = ""
    if not email:
        raise ValidationError("no admin e-mail given (use --email)")
    password = read_secret("Open WebUI admin password (hidden): ", a.password_stdin)
    secrets.register(password)
    if not password:
        raise ValidationError("no admin password given")
    try:
        role = ui.signin(email, password)
    except net.HttpError as e:
        if e.status in (400, 401, 403):
            raise Failed("Open WebUI sign-in failed: wrong e-mail or password") from None
        raise Failed(f"Open WebUI sign-in failed: {e}") from None
    if role != "admin":
        raise Refused(f"{email} is not an Open WebUI admin (role {role!r})")
    return ui


def model_row(m: dict) -> dict:
    p = m.get("pricing") or {}
    return {
        "id": m["id"],
        "name": str(m.get("name", "")),
        "context": m.get("context_length"),
        "in_per_m": openrouter.per_million(p.get("prompt")),
        "out_per_m": openrouter.per_million(p.get("completion")),
    }


def print_table(rows: list[dict], cols: list[tuple[str, str]]) -> None:
    def cell(r: dict, k: str) -> str:
        v = r.get(k)
        if isinstance(v, int) and not isinstance(v, bool):
            return f"{v:,}"
        return "" if v is None else str(v)

    widths = [max(len(h), *(len(cell(r, k)) for r in rows)) for k, h in cols]
    say("  ".join(h.ljust(w) for (_, h), w in zip(cols, widths, strict=True)).rstrip())
    for r in rows:
        say("  ".join(cell(r, k).ljust(w) for (k, _), w in zip(cols, widths, strict=True)).rstrip())


MODEL_COLS = [
    ("mark", ""),
    ("id", "ID"),
    ("name", "Name"),
    ("context", "Context"),
    ("in_per_m", "In $/M"),
    ("out_per_m", "Out $/M"),
]


# --- commands ----------------------------------------------------------------------------


def cmd_set_key(ctx: Ctx) -> int:
    a = ctx.args
    if a.from_file:
        src = Path(a.from_file)
        try:
            paths.check_private(src)
            raw = src.read_text(encoding="utf-8")
        except paths.PermissionProblem as e:
            raise Refused(f"{e}; the source file must be 0600") from None
        except OSError as e:
            raise ValidationError(f"cannot read {src}: {e.strerror}") from None
    else:
        raw = read_secret("OpenRouter key for Open WebUI (hidden): ", False)
    secrets.register(raw.strip())
    try:
        key = secrets.clean_key(raw)
    except secrets.KeyFormatError as e:
        raise ValidationError(str(e)) from None
    ctx.key_prefix = key[:9]

    existing = None
    if ctx.key_path.exists():
        try:
            existing = secrets.read_key(ctx.key_path)
            secrets.register(existing)
        except paths.PermissionProblem:
            existing = ""
    if existing is not None and existing != key and not a.force:
        shown = redact(existing) if existing else "an unreadable key"
        if not confirm(f"Replace the stored key ({shown}) with {redact(key)}?", a):
            raise Refused("a key is already stored; pass --force or confirm to replace it")

    info = check_key_live(ctx, key)
    if existing == key:
        say(f"That key is already stored at {ctx.key_path}: {redact(key)}")
        ctx.detail = "unchanged"
    else:
        secrets.write_key(ctx.key_path, key)
        say(f"Stored {redact(key)} at {ctx.key_path} (0600)")
        ctx.detail = "stored"
    for field in openrouter.KEY_FIELDS:
        if field in info:
            say(f"  {field}: {info[field]}")
    if note := openrouter.expiry_warning(info.get("expires_at")):
        warn(f"warning: {note}")
    return OK


def cmd_models(ctx: Ctx) -> int:
    a = ctx.args
    models = fetch_models(ctx)
    by_id = {m["id"]: m for m in models}
    if a.search:
        try:
            allowed = set(allowlist.load(ctx.allowlist_path()))
        except (OSError, allowlist.AllowlistError):
            allowed = set()
        needle = a.search.lower()
        hits = [
            m for m in models if needle in m["id"].lower() or needle in str(m.get("name")).lower()
        ]
        rows = [{**model_row(m), "mark": "*" if m["id"] in allowed else ""} for m in hits]
        if a.json:
            say(json.dumps(rows, indent=2))
        elif rows:
            print_table(rows, MODEL_COLS)
            say(f"\n{len(rows)} of {len(models)} models match; * = on the allowlist")
        else:
            say(f"no model matches {a.search!r} ({len(models)} models)")
        return OK

    ids = load_allowlist(ctx)
    unknown = [i for i in ids if i not in by_id]
    rows = [{**model_row(by_id[i]), "mark": ""} for i in ids if i in by_id]
    rows += [{"id": i, "mark": "!", "name": "(unknown to OpenRouter)"} for i in unknown]
    if a.json:
        say(json.dumps({"models": rows, "unknown": unknown}, indent=2))
    else:
        print_table(rows, MODEL_COLS)
        if unknown:
            warn(f"\n{len(unknown)} unknown ID(s): {', '.join(unknown)} (try --search)")
    ctx.detail = f"{len(ids)} ids, {len(unknown)} unknown"
    return VALIDATION if unknown else OK


def cmd_apply(ctx: Ctx) -> int:
    a = ctx.args
    url = ctx.openrouter_url
    _ = ctx.webui_url  # refuse a remote Open WebUI before any network call
    ids = load_allowlist(ctx)
    key = load_key(ctx)
    check_key_live(ctx, key)
    known = {m["id"] for m in fetch_models(ctx)}
    unknown = [i for i in ids if i not in known]
    if unknown:
        raise ValidationError(
            f"unknown model ID(s) in the allowlist: {', '.join(unknown)} (check with `models`)"
        )

    ui = signin(ctx)
    try:
        openai = ui.get_connection_config()
        tasks = ui.get_task_config()
        local_ids = {m["id"] for m in ui.list_models() if webui.is_local_model(m) and "id" in m}
    except (net.HttpError, net.Unreachable) as e:
        raise Failed(f"reading the Open WebUI config failed: {e}") from None
    p = plan.plan_apply(
        openai,
        tasks,
        url=url,
        key=key,
        model_ids=ids,
        local_ids=local_ids,
        task_model=a.task_model,
    )
    for n in p.notes:
        say(n)
    lines = plan.diff(plan.view(openai, tasks), plan.view(p.openai_after, p.task_after))
    if not p.changes:
        say("already up to date; nothing written")
        ctx.detail = "no-op"
        return OK
    say("\nchanges:")
    for line in lines:
        say(f"  {line}")
    if a.dry_run:
        say("\ndry run: nothing written")
        ctx.detail = "dry-run"
        return OK

    snap = snapshot.save(
        ctx.state_dir,
        {
            "webui_url": ui.base_url,
            "url": url,
            "slot": p.slot,
            "mode": p.mode,
            "before": {"openai": openai, "tasks": tasks},
        },
    )
    say(f"\nsnapshot of the prior values: {snap}")
    written = False
    try:
        if p.openai_changes:
            ui.update_connection_config(p.openai_after)
            written = True
        if p.task_changes:
            ui.update_task_config(p.task_after)
            written = True
        got_o, got_t = ui.get_connection_config(), ui.get_task_config()
    except (net.HttpError, net.Unreachable) as e:
        if written:
            raise PartialFailure(
                f"apply failed after a partial change: {e}. Run `owh-openrouter remove` "
                f"to restore the prior values (snapshot {snap.name})"
            ) from None
        raise Failed(f"apply failed, nothing changed: {e}") from None
    if got_o != p.openai_after or got_t != p.task_after:
        raise PartialFailure(
            "Open WebUI does not show the values just written. Run `owh-openrouter status`, "
            f"then `owh-openrouter remove` to restore the prior values (snapshot {snap.name})"
        )
    say(f"applied: OpenRouter is connection {p.slot} with {len(ids)} models as {plan.PREFIX}.<id>")
    ctx.detail = f"{p.mode} slot={p.slot} models={len(ids)} snapshot={snap.name}"
    return OK


def cmd_status(ctx: Ctx) -> int:
    a = ctx.args
    report: dict = {"webui": {"url": a.webui_url}}
    ui = webui.WebUI(ctx.webui_url, a.timeout)
    try:
        report["webui"]["version"] = ui.version()
        report["webui"]["reachable"] = True
    except (net.HttpError, net.Unreachable) as e:
        report["webui"].update(reachable=False, error=str(e))

    stored = None
    kf: dict = {"path": str(ctx.key_path), "present": ctx.key_path.exists()}
    if kf["present"]:
        try:
            stored = load_key(ctx)
            kf["key"] = redact(stored)
        except OwhError as e:
            kf["error"] = str(e)
    report["key_file"] = kf

    if report["webui"]["reachable"] and not a.no_login:
        ui = signin(ctx)
        try:
            openai = ui.get_connection_config()
            tasks = ui.get_task_config()
            models = ui.list_models()
        except (net.HttpError, net.Unreachable) as e:
            raise Failed(f"reading the Open WebUI config failed: {e}") from None
        conns = []
        for i, u in enumerate(openai["OPENAI_API_BASE_URLS"]):
            c = openai["OPENAI_API_CONFIGS"].get(str(i)) or {}
            k = openai["OPENAI_API_KEYS"][i]
            conns.append(
                {
                    "index": i,
                    "url": u,
                    "enabled": bool(openai["ENABLE_OPENAI_API"]) and c.get("enable", True),
                    "prefix_id": c.get("prefix_id"),
                    "model_ids": len(c.get("model_ids") or []),
                    "key": redact(k) if k else None,
                    "matches_key_file": bool(stored) and k == stored,
                }
            )
        local = {m.get("id") for m in models if webui.is_local_model(m)}
        n_or = sum(str(m.get("id", "")).startswith(f"{plan.PREFIX}.") for m in models)
        ext = tasks.get("TASK_MODEL_EXTERNAL")
        report.update(
            openai_enabled=openai["ENABLE_OPENAI_API"],
            connections=conns,
            task_model={
                "TASK_MODEL": tasks.get("TASK_MODEL"),
                "TASK_MODEL_EXTERNAL": ext,
                "external_is_local": bool(ext) and ext in local,
            },
            models_listed={
                "openrouter": n_or,
                "local": len(local),
                "total": len(models),
            },
        )
    if stored:
        try:
            info = check_key_live(ctx, stored)
            report["openrouter_key"] = {k: info[k] for k in openrouter.KEY_FIELDS if k in info}
            if note := openrouter.expiry_warning(info.get("expires_at")):
                report["openrouter_key"]["warning"] = note
        except OwhError as e:
            report["openrouter_key"] = {"error": str(e)}
    snaps = snapshot.all_paths(ctx.state_dir, ui.base_url)
    report["snapshots"] = {"count": len(snaps), "earliest": str(snaps[0]) if snaps else None}

    if a.json:
        say(json.dumps(report, indent=2))
    else:
        w = report["webui"]
        if w["reachable"]:
            say(f"Open WebUI {w['version']} at {w['url']}")
        else:
            say(f"Open WebUI unreachable at {w['url']}: {w['error']}")
        say(f"key file: {kf.get('key') or kf.get('error') or 'none'} ({kf['path']})")
        for c in report.get("connections", []):
            on = "on " if c["enabled"] else "off"
            match = " = key file" if c["matches_key_file"] else ""
            pre = f" prefix {c['prefix_id']}" if c["prefix_id"] else ""
            say(
                f"connection {c['index']} [{on}] {c['url']}{pre}, {c['model_ids']} allowlisted, "
                f"key {c['key'] or 'none'}{match}"
            )
        if "task_model" in report:
            t = report["task_model"]
            local = "local" if t["external_is_local"] else "NOT a local model"
            say(f"task model for cloud chats: {t['TASK_MODEL_EXTERNAL']!r} ({local})")
            n = report["models_listed"]
            say(f"model list: {n['openrouter']} OpenRouter, {n['local']} local, {n['total']} total")
        if "openrouter_key" in report:
            k = dict(report["openrouter_key"])
            note = k.pop("warning", None)
            say("OpenRouter key: " + ", ".join(f"{f} {v}" for f, v in k.items()))
            if note:
                warn(f"warning: {note}")
        s = report["snapshots"]
        say(f"snapshots: {s['count']}" + (f", earliest {s['earliest']}" if s["earliest"] else ""))
    ctx.detail = "reachable" if report["webui"]["reachable"] else "unreachable"
    return OK if report["webui"]["reachable"] else Failed.code


def cmd_remove(ctx: Ctx) -> int:
    """Undo all of OWH: the Suno models and filter, then web search, then the connection.

    The Suno models are based on `OR.` models, so they go first (ADR-0029); the connection
    is restored last.
    """
    a = ctx.args
    target = ctx.webui_url
    path = Path(a.snapshot) if a.snapshot else snapshot.earliest(ctx.state_dir, target)
    ws_paths = snapshot.all_paths(ctx.state_dir, target, snapshot.WEB_SEARCH)
    suno_paths = snapshot.all_paths(ctx.state_dir, target, snapshot.SUNO)
    if path is None and not ws_paths and not suno_paths:
        where = snapshot.directory(ctx.state_dir)
        raise Refused(f"no OWH snapshot of {target} in {where}; nothing to restore")
    snap = None
    if path is not None:
        snap = load_snapshot(path, target)
        if snapshot.kind_of(snap) != snapshot.APPLY:
            raise ValidationError(
                f"{path.name} is a {snapshot.kind_of(snap).replace('_', '-')} snapshot, "
                "not an apply snapshot"
            )
    ws_snaps = [load_snapshot(p, target) for p in ws_paths]
    suno_snap = load_snapshot(suno_paths[0], target) if suno_paths else None
    ui = signin(ctx)
    details = [restore_suno(ctx, ui, suno_paths[0] if suno_paths else None, suno_snap)]
    if ws_snaps:
        say("")
        details.append(restore_web_search(ctx, ui, ws_paths, ws_snaps))
    if snap is not None and path is not None:
        say("")
        details.append(restore_apply(ctx, ui, path, snap))
    ctx.detail = "; ".join(details)

    if a.delete_key and ctx.key_path.exists():
        if confirm(f"Delete the stored key file {ctx.key_path}?", a):
            ctx.key_path.unlink()
            say(f"deleted {ctx.key_path} (revoke the key on openrouter.ai as well)")
            ctx.detail += " key-deleted"
        else:
            say("key file kept")
    return OK


def load_snapshot(path: Path, target: str) -> dict:
    try:
        snap = snapshot.load(path)
    except paths.PermissionProblem as e:
        raise Refused(str(e)) from None
    except (OSError, ValueError) as e:
        raise ValidationError(f"cannot use snapshot {path}: {e}") from None
    if str(snap.get("webui_url", "")).rstrip("/") != target:
        raise Refused(f"snapshot {path.name} was taken of {snap.get('webui_url')}, not {target}")
    return snap


def restore_apply(ctx: Ctx, ui: webui.WebUI, path: Path, snap: dict) -> str:
    say(f"restoring the connection and task model from snapshot {path}")
    try:
        openai = ui.get_connection_config()
        tasks = ui.get_task_config()
    except (net.HttpError, net.Unreachable) as e:
        raise Failed(f"reading the Open WebUI config failed: {e}") from None
    o_after, t_after, notes = plan.plan_remove(openai, tasks, snap)
    for n in notes:
        say(n)
    lines = plan.diff(plan.view(openai, tasks), plan.view(o_after, t_after))
    if not (lines or o_after != openai or t_after != tasks):
        say("nothing to restore; Open WebUI already has the snapshot's values")
        return "no-op"
    say("\nchanges:")
    for line in lines:
        say(f"  {line}")
    written = False
    try:
        if o_after != openai:
            ui.update_connection_config(o_after)
            written = True
        if t_after != tasks:
            ui.update_task_config(t_after)
            written = True
        got_o, got_t = ui.get_connection_config(), ui.get_task_config()
    except (net.HttpError, net.Unreachable) as e:
        if written:
            raise PartialFailure(f"remove failed half-way: {e}. Run it again.") from None
        raise Failed(f"remove failed, nothing changed: {e}") from None
    if got_o != o_after or got_t != t_after:
        raise PartialFailure("Open WebUI does not show the restored values; run remove again")
    say(f"restored; the snapshot is kept at {path}")
    return f"restored from {path.name}"


# --- web search (Phase 07a, ADR-0027, ADR-0028) -------------------------------------------


def load_ws_patterns(ctx: Ctx) -> list[str]:
    path = Path(getattr(ctx.args, "exclude", None) or REPO_WS_EXCLUDE)
    try:
        return websearch.load_patterns(path)
    except OSError as e:
        raise ValidationError(f"web-search exclusion list {path}: {e.strerror}") from None


def read_ws_state(ui: webui.WebUI) -> tuple[dict, list[dict], dict[str, dict]]:
    """The models config, the model list and every model's own row (where it has one)."""
    try:
        config = ui.get_models_config()
        models = ui.list_models()
        rows = {}
        for m in models:
            if websearch.has_row(m):
                row = ui.get_model(str(m["id"]))
                if row is not None:
                    rows[str(m["id"])] = row
    except (net.HttpError, net.Unreachable) as e:
        raise Failed(f"reading the Open WebUI models config failed: {e}") from None
    return config, models, rows


def write_ws_plan(ui: webui.WebUI, config: dict, p: websearch.WebSearchPlan) -> bool:
    """Write the plan. Returns True if anything was written before an error (re-raised)."""
    written = False
    try:
        if p.default_changes:
            ui.update_models_config({**config, "DEFAULT_MODEL_METADATA": p.default_after})
            written = True
        for e in p.edits:
            ui.update_model(e.row, e.meta_after)
            written = True
    except (net.HttpError, net.Unreachable) as e:
        e.written = written  # type: ignore[attr-defined]
        raise
    return written


def check_ws_written(
    ui: webui.WebUI, config: dict, p: websearch.WebSearchPlan
) -> tuple[dict, list[dict], dict[str, dict], list[str]]:
    """Re-read everything and list what does not match the plan."""
    config2, models2, rows2 = read_ws_state(ui)
    problems = []
    want = {**config, "DEFAULT_MODEL_METADATA": p.default_after}
    for f in webui.MODELS_CONFIG_FIELDS:
        if config2.get(f) != want.get(f):
            problems.append(f"{f} is {config2.get(f)!r}, expected {want.get(f)!r}")
    for e in p.edits:
        got = (rows2.get(e.id) or {}).get("meta") or {}
        for k in (websearch.DFI, websearch.CAPS):
            if got.get(k) != e.meta_after.get(k):
                problems.append(f"model {e.id}: {k} is {got.get(k)!r}")
    return config2, models2, rows2, problems


def show_ws_plan(p: websearch.WebSearchPlan) -> list[str]:
    for n in p.notes:
        say(n)
    lines = plan.diff(*websearch.views(p))
    if lines:
        say("\nchanges:")
        for line in lines:
            say(f"  {line}")
    return lines


def ws_rows(models: list[dict], rows: dict[str, dict], patterns: list[str]) -> list[dict]:
    out = []
    for m in models:
        mid = str(m.get("id", ""))
        row = rows.get(mid)
        own = (row.get("meta") or {}) if row else None
        out.append(
            {
                "id": mid,
                "own": "-" if own is None else _own(own),
                "starts": "on" if websearch.starts_on(websearch.effective_meta(m)) else "off",
                "excluded": websearch.is_excluded(mid, patterns),
                "x": "yes" if websearch.is_excluded(mid, patterns) else "",
            }
        )
    return out


def _own(meta: dict) -> str:
    dfi = meta.get(websearch.DFI)
    cap = (meta.get(websearch.CAPS) or {}).get(websearch.FEATURE)
    parts = ["(unset)" if dfi is None else ",".join(dfi) or "(empty)"]
    if cap is not None:
        parts.append(f"cap={'on' if cap else 'off'}")
    return " ".join(parts)


def cmd_web_search(ctx: Ctx) -> int:
    a = ctx.args
    _ = ctx.webui_url
    patterns = load_ws_patterns(ctx)
    if a.action == "status":
        return ws_status(ctx, patterns)
    if a.action == "on":
        return ws_on(ctx, patterns)
    return ws_off(ctx)


def ws_status(ctx: Ctx, patterns: list[str]) -> int:
    ui = signin(ctx)
    config, models, rows = read_ws_state(ui)
    table = ws_rows(models, rows, patterns)
    default = config.get("DEFAULT_MODEL_METADATA")
    snaps = snapshot.all_paths(ctx.state_dir, ui.base_url, snapshot.WEB_SEARCH)
    wrong = [
        r["id"] for r in table if (r["starts"] == "on") == r["excluded"]
    ]  # non-image off, or image on
    if ctx.args.json:
        say(
            json.dumps(
                {
                    "default_metadata": default,
                    "models": table,
                    "not_as_wanted": wrong,
                    "snapshots": [str(p) for p in snaps],
                },
                indent=2,
            )
        )
    else:
        dfi = (default or {}).get(websearch.DFI) if isinstance(default, dict) else None
        say(f"global default defaultFeatureIds: {dfi!r}")
        print_table(
            table,
            [("id", "Model"), ("own", "Own setting"), ("starts", "New chat"), ("x", "Excluded")],
        )
        if wrong:
            say(f"\nnot as wanted ({len(wrong)}): {', '.join(wrong)} (run `web-search on`)")
        else:
            say("\nevery non-image model starts with web search on; image models start off")
        say(f"web-search snapshots: {len(snaps)}")
    ctx.detail = f"wrong={len(wrong)}"
    return OK


def ws_on(ctx: Ctx, patterns: list[str]) -> int:
    ui = signin(ctx)
    config, models, rows = read_ws_state(ui)
    p = websearch.plan_on(config, models, rows, patterns)
    show_ws_plan(p)
    if not p.changes:
        say("web search is already on by default; nothing written")
        ctx.detail = "no-op"
        return OK
    if ctx.args.dry_run:
        say("\ndry run: nothing written")
        ctx.detail = "dry-run"
        return OK
    off_before = {
        str(m["id"])
        for m in models
        if not websearch.starts_on(websearch.effective_meta(m))
        and websearch.is_excluded(str(m["id"]), patterns)
    }
    snap = snapshot.save(
        ctx.state_dir,
        {
            "kind": snapshot.WEB_SEARCH,
            "webui_url": ui.base_url,
            "before": {
                "default_metadata": p.default_before,
                "models": {e.id: e.meta_before for e in p.edits},
            },
        },
    )
    say(f"\nsnapshot of the prior values: {snap}")
    try:
        write_ws_plan(ui, config, p)
        _, models2, _, problems = check_ws_written(ui, config, p)
    except (net.HttpError, net.Unreachable) as e:
        if getattr(e, "written", True):
            raise PartialFailure(
                f"web-search on failed after a partial change: {e}. Run "
                f"`owh-openrouter web-search off` to restore (snapshot {snap.name})"
            ) from None
        raise Failed(f"web-search on failed, nothing changed: {e}") from None
    for m in models2:
        mid = str(m.get("id", ""))
        on = websearch.starts_on(websearch.effective_meta(m))
        if websearch.is_excluded(mid, patterns):
            if on and mid in off_before:
                problems.append(f"image model {mid} now starts with web search on")
        elif not on:
            problems.append(f"{mid} still starts with web search off")
    if problems:
        for line in problems:
            warn(f"  {line}")
        raise PartialFailure(
            "Open WebUI does not show the expected result. Run `owh-openrouter web-search "
            f"status`, then `web-search off` to restore (snapshot {snap.name})"
        )
    n = sum(not websearch.is_excluded(str(m.get("id", "")), patterns) for m in models2)
    say(f"web search on by default: {n} models start with it on, image models stay off")
    ctx.detail = f"on edits={len(p.edits)} snapshot={snap.name}"
    return OK


def ws_off(ctx: Ctx) -> int:
    target = ctx.webui_url
    paths_ = snapshot.all_paths(ctx.state_dir, target, snapshot.WEB_SEARCH)
    if not paths_:
        where = snapshot.directory(ctx.state_dir)
        raise Refused(f"no web-search snapshot of {target} in {where}; nothing to restore")
    snaps = [load_snapshot(p, target) for p in paths_]
    ui = signin(ctx)
    ctx.detail = restore_web_search(ctx, ui, paths_, snaps)
    return OK


def restore_web_search(ctx: Ctx, ui: webui.WebUI, paths_: list[Path], snaps: list[dict]) -> str:
    say(f"restoring the web-search defaults from {len(paths_)} snapshot(s), first {paths_[0]}")
    default_before, models_before = websearch.merge_snapshots(snaps)
    config, _, rows = read_ws_state(ui)
    p = websearch.plan_off(config, rows, default_before, models_before)
    show_ws_plan(p)
    if not p.changes:
        say("nothing to restore; Open WebUI already has the snapshot's web-search values")
        return "web-search no-op"
    if getattr(ctx.args, "dry_run", False):
        say("\ndry run: nothing written")
        return "web-search dry-run"
    try:
        write_ws_plan(ui, config, p)
        *_, problems = check_ws_written(ui, config, p)
    except (net.HttpError, net.Unreachable) as e:
        if getattr(e, "written", True):
            raise PartialFailure(
                f"restoring web search failed half-way: {e}. Run it again."
            ) from None
        raise Failed(f"restoring web search failed, nothing changed: {e}") from None
    if problems:
        for line in problems:
            warn(f"  {line}")
        raise PartialFailure("Open WebUI does not show the restored web-search values; run again")
    say("web-search defaults restored; the snapshots are kept")
    return f"web-search restored ({len(p.edits)} models)"


# --- Suno Style Writer and Lyric Writer (Phases 07b/07c, ADR-0029, ADR-0030, ADR-0032) -----


def load_suno_sources() -> tuple[str, dict[str, str]]:
    """The filter's code and each Suno model's system prompt, keyed by model ID."""
    files = {suno.MODEL_ID: SUNO_PROMPT, suno.LYRIC_ID: SUNO_LYRIC_PROMPT}
    try:
        content = SUNO_FUNCTION.read_text(encoding="utf-8")
        prompts = {mid: f.read_text(encoding="utf-8").strip() for mid, f in files.items()}
    except OSError as e:
        raise ValidationError(f"cannot read {e.filename}: {e.strerror}") from None
    for mid, prompt in prompts.items():
        if not prompt:
            raise ValidationError(f"{files[mid]} is empty")
    return content, prompts


def read_suno_state(
    ui: webui.WebUI,
) -> tuple[dict | None, dict | None, dict[str, dict | None], list[dict]]:
    """The Suno function, its valves, each Suno model's row (by ID) and the model list."""
    try:
        fn = ui.get_function(suno.FUNCTION_ID)
        valves = ui.get_function_valves(suno.FUNCTION_ID) if fn is not None else None
        models = {sp.id: ui.get_model(sp.id) for sp in suno.SPECS}
        listed = ui.list_models()
    except (net.HttpError, net.Unreachable) as e:
        raise Failed(f"reading the Open WebUI functions and models failed: {e}") from None
    return fn, valves, models, listed


def run_suno_plan(ui: webui.WebUI, p: suno.SunoPlan) -> None:
    """Carry out the steps in order. On an error, `e.written` tells whether anything changed."""
    written = False
    fid = suno.FUNCTION_ID
    try:
        for obj, action, _ in p.steps:
            kind, _, oid = obj.partition(" ")
            if kind == "function":
                if action == "create":
                    ui.create_function(p.function_form or {})
                elif action == "update":
                    ui.update_function(fid, p.function_form or {})
                elif action in ("activate", "deactivate"):
                    # Open WebUI only flips the flag, so read it first.
                    if bool((ui.get_function(fid) or {}).get("is_active")) != (
                        action == "activate"
                    ):
                        ui.toggle_function(fid)
                elif action in ("make global", "make not global"):
                    want = action == "make global"
                    if bool((ui.get_function(fid) or {}).get("is_global")) != want:
                        ui.toggle_function_global(fid)
                elif action == "set valves":
                    ui.update_function_valves(fid, p.valves or {})
                elif action == "delete":
                    ui.delete_function(fid)
            elif action == "create":
                ui.create_model(p.model_forms[oid])
            elif action == "update":
                ui.update_model_form(p.model_forms[oid])
            elif action == "delete":
                ui.delete_model(oid)
            written = True
    except (net.HttpError, net.Unreachable) as e:
        e.written = written  # type: ignore[attr-defined]
        raise


def show_suno_plan(p: suno.SunoPlan) -> None:
    for n in p.notes:
        say(n)
    if p.steps:
        say("\nchanges:")
        for line in p.lines():
            say(f"  {line}")


def suno_excluded(ctx: Ctx) -> dict[str, bool]:
    patterns = load_ws_patterns(ctx)
    return {sp.id: websearch.is_excluded(sp.id, patterns) for sp in suno.SPECS}


def cmd_suno(ctx: Ctx) -> int:
    a = ctx.args
    target = ctx.webui_url
    content, prompts = load_suno_sources()
    excluded = suno_excluded(ctx)
    if a.action == "status":
        return suno_status(ctx, content, prompts, excluded)
    if a.action == "remove":
        paths_ = snapshot.all_paths(ctx.state_dir, target, snapshot.SUNO)
        snap = load_snapshot(paths_[0], target) if paths_ else None
        ui = signin(ctx)
        ctx.detail = restore_suno(ctx, ui, paths_[0] if paths_ else None, snap)
        return OK
    missing = [mid for mid, ok in excluded.items() if not ok]
    if missing:
        raise ValidationError(
            f"{', '.join(missing)} not on the web-search exclusion list; add `owh-suno-*` to it"
        )
    ui = signin(ctx)
    fn, valves, models, listed = read_suno_state(ui)
    ids = {str(m.get("id")) for m in listed}
    for sp in suno.SPECS:
        if sp.base not in ids:
            raise ValidationError(
                f"{sp.base} is not in Open WebUI's model list; add {sp.upstream} to the "
                "allowlist and run `owh-openrouter apply` first"
            )
    try:
        p = suno.plan_install(fn, valves, models, content, prompts)
    except suno.Foreign as e:
        raise Refused(str(e)) from None
    show_suno_plan(p)
    if not p.changes:
        say("Suno Style Writer and Suno Lyric Writer are already up to date; nothing written")
        ctx.detail = "no-op"
        return OK
    if a.dry_run:
        say("\ndry run: nothing written")
        ctx.detail = "dry-run"
        return OK
    before: dict = {"function": fn, "valves": valves}
    before.update({sp.before_key: models.get(sp.id) for sp in suno.SPECS})
    snap = snapshot.save(
        ctx.state_dir, {"kind": snapshot.SUNO, "webui_url": ui.base_url, "before": before}
    )
    say(f"\nsnapshot of the prior values: {snap}")
    try:
        run_suno_plan(ui, p)
        fn2, valves2, models2, listed2 = read_suno_state(ui)
    except (net.HttpError, net.Unreachable) as e:
        if getattr(e, "written", True):
            raise PartialFailure(
                f"suno install failed after a partial change: {e}. Run "
                f"`owh-openrouter suno remove` to undo (snapshot {snap.name})"
            ) from None
        raise Failed(f"suno install failed, nothing changed: {e}") from None
    report = suno.status_report(fn2, valves2, models2, listed2, content, prompts, excluded)
    if report["problems"]:
        for line in report["problems"]:
            warn(f"  {line}")
        raise PartialFailure(
            "Open WebUI does not show the expected result. Run `owh-openrouter suno status`, "
            f"then `suno remove` to undo (snapshot {snap.name})"
        )
    say(
        f'installed: pick "{suno.MODEL_NAME}" in the model picker and attach an MP3; then '
        f'switch the same chat to "{suno.LYRIC_NAME}" to write the lyric'
    )
    ctx.detail = f"install steps={len(p.steps)} snapshot={snap.name}"
    return OK


def restore_suno(ctx: Ctx, ui: webui.WebUI, path: Path | None, snap: dict | None) -> str:
    """Take the Suno function and models back to the earliest suno snapshot (or remove them)."""
    if path is not None:
        say(f"restoring the Suno models and filter from snapshot {path}")
    fn, valves, models, _ = read_suno_state(ui)
    p = suno.plan_remove(fn, valves, models, (snap or {}).get("before"))
    show_suno_plan(p)
    if not p.changes:
        if path is not None or fn is not None or any(models.values()):
            say("nothing to remove; no OWH Suno function or model to change")
        return "suno no-op"
    if getattr(ctx.args, "dry_run", False):
        say("\ndry run: nothing written")
        return "suno dry-run"
    try:
        run_suno_plan(ui, p)
        fn2, valves2, models2, _ = read_suno_state(ui)
    except (net.HttpError, net.Unreachable) as e:
        if getattr(e, "written", True):
            raise PartialFailure(
                f"removing the Suno objects failed half-way: {e}. Run it again."
            ) from None
        raise Failed(f"removing the Suno objects failed, nothing changed: {e}") from None
    again = suno.plan_remove(fn2, valves2, models2, (snap or {}).get("before"))
    if again.changes:
        for line in again.lines():
            warn(f"  still to do: {line}")
        raise PartialFailure("Open WebUI does not show the Suno objects removed; run it again")
    say(
        "Suno Style Writer and Suno Lyric Writer removed"
        + (f"; the snapshot is kept at {path}" if path else "")
    )
    return f"suno restored ({len(p.steps)} steps)"


def suno_status(ctx: Ctx, content: str, prompts: dict[str, str], excluded: dict[str, bool]) -> int:
    ui = signin(ctx)
    fn, valves, models, listed = read_suno_state(ui)
    r = suno.status_report(fn, valves, models, listed, content, prompts, excluded)
    r["snapshots"] = [str(p) for p in snapshot.all_paths(ctx.state_dir, ui.base_url, snapshot.SUNO)]
    if ctx.args.json:
        say(json.dumps(r, indent=2))
    else:
        for base, ok in (
            (suno.BASE_MODEL, r["carbon_listed"]),
            (suno.LYRIC_BASE, r["lyric_base_listed"]),
        ):
            say(f"{base} in the model list: {'yes' if ok else 'no'}")
        f = r["function"]
        if f is None:
            say(f"function {suno.FUNCTION_ID}: not installed")
        else:
            say(
                f"function {suno.FUNCTION_ID}: version {f['version']}, "
                f"{'active' if f['active'] else 'INACTIVE'}, "
                f"{'GLOBAL' if f['global'] else 'not global'}, "
                f"{'OWH-managed' if f['managed'] else 'NOT made by OWH'}, "
                f"{'matches the repo' if f['matches_repo'] else 'DIFFERS from the repo'}, "
                f"valves {json.dumps(f['valves'], sort_keys=True)}"
            )
        for sp in suno.SPECS:
            m = r["models"][sp.id]
            if m is None:
                say(f"model {sp.id}: not installed")
                continue
            filters = ", ".join(m["filters"]) or "none"
            caps = ", ".join(m["capabilities_on"]) or "none"
            say(
                f"model {sp.id} ({m['name']}): base {m['base']}, filter {filters}, "
                f"capabilities on: {caps}, "
                f"web search {'excluded' if m['web_search_excluded'] else 'NOT excluded'}, "
                f"{'OWH-managed' if m['managed'] else 'NOT made by OWH'}, "
                f"{'matches the repo' if m['matches_repo'] else 'DIFFERS from the repo'}, "
                f"{'in' if m['listed'] else 'NOT in'} the picker"
            )
        if r["problems"]:
            say(f"\nnot as `suno install` leaves it ({len(r['problems'])}):")
            for line in r["problems"]:
                say(f"  {line}")
        else:
            say("\nSuno Style Writer and Suno Lyric Writer are installed as the repo defines them")
        say(f"suno snapshots: {len(r['snapshots'])}")
    ctx.detail = f"problems={len(r['problems'])}"
    return OK


COMMANDS = {
    "set-key": cmd_set_key,
    "models": cmd_models,
    "apply": cmd_apply,
    "status": cmd_status,
    "remove": cmd_remove,
    "web-search": cmd_web_search,
    "suno": cmd_suno,
}


# --- parser and main ---------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="owh-openrouter",
        description="Add an OpenRouter connection to a local Open WebUI.",
        epilog="exit codes: 0 ok, 1 validation, 2 usage, 3 refused, 4 failed (nothing changed), "
        "5 failed after a partial change (run `remove`)",
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    p.add_argument("--webui-url", default=webui.DEFAULT_URL)
    p.add_argument("--openrouter-url", default=openrouter.DEFAULT_URL)
    p.add_argument("--state-dir", default=None, help="default: ~/.local/state/owh")
    p.add_argument("--config-dir", default=None, help="default: ~/.config/owh")
    p.add_argument("--json", action="store_true", help="machine-readable output")
    p.add_argument(
        "--allow-remote", action="store_true", help="allow an Open WebUI URL off this machine"
    )
    p.add_argument("--timeout", type=float, default=net.DEFAULT_TIMEOUT, help="seconds")

    login = argparse.ArgumentParser(add_help=False)
    login.add_argument("--email", help="Open WebUI admin e-mail (asked if omitted)")
    login.add_argument(
        "--password-stdin", action="store_true", help="read the admin password from stdin"
    )
    js = argparse.ArgumentParser(add_help=False)
    js.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    al = argparse.ArgumentParser(add_help=False)
    al.add_argument("--allowlist", help=f"default: {REPO_ALLOWLIST}")

    sub = p.add_subparsers(dest="command", required=True)
    sk = sub.add_parser("set-key", help="store the dedicated OpenRouter key")
    sk.add_argument("--from-file", help="read the key from a 0600 file instead of a prompt")
    sk.add_argument("--force", action="store_true", help="replace a stored key without asking")
    m = sub.add_parser("models", parents=[al, js], help="check the allowlist, or search models")
    m.add_argument("--search", metavar="TEXT", help="search all OpenRouter models")
    ap = sub.add_parser("apply", parents=[login, al], help="write the connection into Open WebUI")
    ap.add_argument("--dry-run", action="store_true", help="show the changes, write nothing")
    ap.add_argument("--task-model", help="local model for titles/tags of cloud chats")
    st = sub.add_parser("status", parents=[login, js], help="show what is configured")
    st.add_argument("--no-login", action="store_true", help="skip what needs the admin password")
    rm = sub.add_parser(
        "remove", parents=[login], help="undo all of OWH (Suno, web search, connection)"
    )
    rm.add_argument("--snapshot", metavar="FILE", help="default: the earliest OWH snapshot")
    rm.add_argument("--delete-key", action="store_true", help="also delete the stored key file")
    rm.add_argument("--yes", action="store_true", help="do not ask before deleting the key")
    ws = sub.add_parser(
        "web-search",
        parents=[login, js],
        help="new chats start with Web Search on (non-image models), or undo it",
    )
    ws.add_argument("action", choices=("on", "off", "status"))
    ws.add_argument("--dry-run", action="store_true", help="show the changes, write nothing")
    ws.add_argument(
        "--exclude", metavar="FILE", help=f"image-model ID patterns; default: {REPO_WS_EXCLUDE}"
    )
    sn = sub.add_parser(
        "suno",
        parents=[login, js],
        help="install, remove or check the Suno Style and Lyric Writer models and the audio filter",
    )
    sn.add_argument("action", choices=("install", "remove", "status"))
    sn.add_argument("--dry-run", action="store_true", help="show the changes, write nothing")
    sn.add_argument(
        "--exclude", metavar="FILE", help=f"web-search exclusion list; default: {REPO_WS_EXCLUDE}"
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    ctx = Ctx(args)
    try:
        code = COMMANDS[args.command](ctx)
    except OwhError as e:
        warn(f"owh-openrouter: {e}")
        code = e.code
    except (net.HttpError, net.Unreachable) as e:
        warn(f"owh-openrouter: {e}")
        code = Failed.code
    except KeyboardInterrupt:
        warn("owh-openrouter: interrupted")
        code = Failed.code
    log_action(ctx, args.command, "ok" if code == OK else f"exit={code}")
    return code


if __name__ == "__main__":
    sys.exit(main())
