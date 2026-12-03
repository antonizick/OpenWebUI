# OWH: Architecture Decision Log

Lightweight ADRs. Append new decisions at the bottom, and never rewrite history: to reverse a decision, add a new entry that supersedes the old one. Every phase that makes a non-trivial technical choice adds an entry here. Timestamps are `YYYY-MM-DD HH:MM TZ` from `date '+%Y-%m-%d %H:%M %Z'`; a status change (for example `Proposed` → `Accepted`, or `Superseded by ADR-00NN`) is noted in the entry with its own timestamp.

| ID | Timestamp | Decision | Status | Phase |
|---|---|---|---|---|
| ADR-0001 | 2026-11-13 11:20 CST | Project prefix `OWH` | Accepted | 00 |
| ADR-0002 | 2026-11-13 11:20 CST | Dedicated OpenRouter key for Open WebUI | Accepted | 00 |
| ADR-0003 | 2026-11-13 11:20 CST | Curated, prefixed model allowlist | Accepted | 00 |
| ADR-0004 | 2026-11-13 11:20 CST | Configure via Open WebUI admin API (stored config), not env vars | Accepted | 00 |
| ADR-0005 | 2026-11-13 11:20 CST | Background tasks (titles, tags, follow-ups, queries) on a local model | Accepted (2026-11-13 12:06 CST) | 00 (verified 03) |
| ADR-0006 | 2026-11-13 11:20 CST | Python stdlib-only CLI `owh-openrouter`, uv/pytest/ruff for dev | Accepted | 00 |
| ADR-0007 | 2026-11-13 11:20 CST | Rehearse on a throwaway container before touching the live instance | Accepted | 00 |
| ADR-0008 | 2026-11-13 11:20 CST | Owner brainstorming recorded as a planning session in the timeline | Accepted | 00 |
| ADR-0009 | 2026-11-13 11:42 CST | Secret-scan hook: plain `core.hooksPath` script using `gitleaks git --staged`, plus optional pre-commit config | Accepted | 01 |
| ADR-0010 | 2026-11-13 11:48 CST | Install via a launcher script that runs the repo in place, not `uv tool install` | Accepted | 02 |
| ADR-0011 | 2026-11-13 12:06 CST | Testbed on host networking bound to `127.0.0.1:18080` | Accepted | 03 |
| ADR-0012 | 2026-11-13 12:06 CST | Keep Open WebUI's built-in OpenRouter attribution headers; no custom `headers` by default (R9 corrected) | Accepted | 03 |
| ADR-0013 | 2026-11-13 12:06 CST | Validate the key with OpenRouter `GET /api/v1/key`, never via `/models` or Open WebUI `/openai/verify` | Accepted | 03 |
| ADR-0014 | 2026-11-13 12:16 CST | OpenRouter allowlist: eight models (owner question 1) | Accepted | between 03 and 04 |
| ADR-0015 | 2026-11-13 12:35 CST | `remove` restores only OWH's slot; snapshots are scoped to the Open WebUI URL | Accepted | 04 |
| ADR-0016 | 2026-11-13 12:35 CST | CLI secret handling: hidden prompt or stdin/0600 file only, scrub every output line, no redirects | Accepted | 04 |
| ADR-0017 | 2026-11-13 12:35 CST | `apply` keeps hand-made settings: an existing local task model and extra per-connection fields | Accepted | 04 |
| ADR-0018 | 2026-11-13 12:45 CST | No spend management in OWH; any key limit is Nick's, set on openrouter.ai (owner question 2) | Accepted | 05 |
| ADR-0019 | 2026-11-13 12:45 CST | OpenRouter account privacy: training and logging providers allowed (owner question 3) | Accepted | 05 |
| ADR-0020 | 2026-11-13 13:05 CST | Hidden prompts refuse without a terminal; pre-OWH backup through SQLite's backup API | Accepted | 05 |
| ADR-0021 | 2026-11-13 13:45 CST | Port 8080 exposure (S6): keep as is, documented; no binding or firewall change | Accepted | 06 |
| ADR-0022 | 2026-11-13 13:45 CST | Snapshot retention: keep the live pre-apply snapshot, delete testbed snapshots, prune by hand | Accepted | 06 |
| ADR-0023 | 2026-11-13 13:45 CST | `set-key`/`status` warn 30 days before key expiry and stop showing the masked `label` | Accepted | 06 |
| ADR-0024 | 2026-11-13 17:31 CST | Release: MIT licence and a public repo (owner question 4) | Accepted | 07 |
| ADR-0025 | 2026-11-14 06:04 CST | Add four OpenRouter image-generation models to the allowlist (twelve in all) | Accepted | post-1.0.0 |
| ADR-0026 | 2026-11-16 15:18 CST | Local image generation through P11's ComfyUI, started on demand | Accepted | post-1.0.0 |
| ADR-0027 | 2026-12-02 13:07 CST | Web search on by default for every chat model; image models excluded | Accepted (amended 2026-12-02 14:51 CST) | 07a |
| ADR-0028 | 2026-12-02 13:07 CST | Web-search default via the global model default and a new `owh-openrouter web-search` subcommand | Accepted (amended 2026-12-02 14:51 CST) | 07a |
| ADR-0029 | 2026-12-02 20:17 CST | Suno Style Writer: Gemini 4 Carbon on the allowlist, an audio-passthrough Filter Function and a Workspace model, managed by `owh-openrouter suno` | Accepted | 07b |
| ADR-0030 | 2026-12-02 20:17 CST | Uploaded MP3s follow the account privacy default (ADR-0019); no per-model data-collection opt-out | Accepted | 07b |
| ADR-0031 | 2026-12-02 21:02 CST | Drop `openai/gpt-5-image-mini` from the allowlist: OpenRouter no longer lists it | Accepted | 07b |
| ADR-0032 | 2026-12-02 22:27 CST | Suno Lyric Writer: a second workspace model in the same chat, no filter, every capability off, managed by `owh-openrouter suno` | Accepted | 07c |
| ADR-0033 | 2026-12-02 22:27 CST | Lyric Writer base model: Sonnet 5.5 only if a side-by-side shows a measurable gain over the cheaper model; Nick picks | Accepted | 07c |
| ADR-0034 | 2026-12-03 10:03 CST | Lyric Writer walks one stage per reply, moves on only on explicit approval, shows a status line and a "Next:" gate, and can step back to any stage | Accepted | 07c |
---

## ADR-0001: Project prefix `OWH`
**Recorded.** 2026-11-13 11:20 CST (Phase 00)
**Context.** Project documents need a prefix that identifies them out of context.
**Options considered.** `OWH` (OpenWebUI Hybrid), `OWR` (OpenWebUI + OpenRouter).
**Decision.** `OWH`, chosen by Nick; it matches the To Do list name and `OWH_Brainstorming.md`. Unused by other projects (CL, LU2, MM3, OCC, P11, PHX, YTPL2).
**Consequences.** All project documents are `OWH_*`; the vault note is `OWH Implementation Plan.md`.

## ADR-0002: Dedicated OpenRouter key for Open WebUI
**Recorded.** 2026-11-13 11:20 CST (Phase 00)
**Context.** An OpenRouter key already exists for Claude Code's provider switch (`~/.config/ai-provider/openrouter.key`).
**Options considered.** New dedicated key; reuse the ai-provider key.
**Decision.** A new key, created by Nick on openrouter.ai with its own spending limit, stored at `~/.config/owh/openrouter.key` (0600).
**Consequences.** Separate usage in OpenRouter Activity; revoking or rotating it does not affect Claude Code. Account **credit** is still shared by all keys, so a low balance affects both; the per-key limit only caps this key's spend.

## ADR-0003: Curated, prefixed model allowlist
**Recorded.** 2026-11-13 11:20 CST (Phase 00)
**Context.** OpenRouter offers hundreds of models; showing all clutters the picker and makes an expensive pick easy.
**Options considered.** Curated allowlist; all models; free models only.
**Decision.** A short allowlist in a versioned repo file (`config/openrouter-models.txt`), applied through the connection's model filter, with a visible prefix so cloud models are obvious. The exact prefix syntax is verified in Phase 03.
**Consequences.** Adding a model is an edit plus `owh-openrouter apply`. Model IDs are validated against OpenRouter's live list before applying.

## ADR-0004: Configure via Open WebUI admin API (stored config), not env vars
**Recorded.** 2026-11-13 11:20 CST (Phase 00)
**Context.** Open WebUI keeps connection settings as persistent config in `webui.db`; once stored, the DB wins over env vars. The container is recreated by `open-webui-upgrade` from its env diffs.
**Options considered.**

| Option | Pros | Cons |
|---|---|---|
| Scripted admin API | Survives upgrades; key not in `docker inspect`; idempotent, reversible, testable | Needs the admin password per run (hidden prompt) |
| Container env vars | Declarative | Needs a recreate; key visible in `docker inspect`; ignored while DB config exists |
| Manual UI + guide | Simplest | Not reproducible or verifiable by script |

**Decision.** Scripted admin API, chosen by Nick.
**Consequences.** No change to the container, unit, toggle, OCC or `open-webui-upgrade`. The key is stored in `webui.db` and its backups (see spec S3).

## ADR-0005: Background tasks on a local model
**Recorded.** 2026-11-13 11:20 CST (Phase 00)
**Context.** `task.model.external` is empty, so title, tag, follow-up and search-query generation run on the chat model; for an OpenRouter chat that means extra paid calls that send the chat content.
**Options considered.** Local task model; leave as is (chat model); a cheap OpenRouter model.
**Decision (Proposed).** Set the external task model to a local Ollama model (`qwen3:4b-instruct`, else `qwen3:8b`). Phase 03 verifies Open WebUI 0.13.3 accepts this and measures the effect; it then marks this ADR Accepted or supersedes it.
**Consequences.** Only the chat completion goes to OpenRouter; titles use the GPU briefly (Ollama may load a second model; VRAM 8 GB).
**Status change, 2026-11-13 12:06 CST (Phase 03): Accepted.** Verified on the v0.13.3 testbed (`docs/OWH_FINDINGS.md` §4). With `TASK_MODEL_EXTERNAL=""`, a chat on `OR.fake/alpha` sent title, tags and follow-up requests to the upstream (1 chat + 3 task calls). With `TASK_MODEL_EXTERNAL="qwen3:4b-instruct"`, a UI-style chat with background tasks made exactly one upstream request, and the title, tags and follow-ups came from the local model. The rule applies because the OpenRouter connection keeps `connection_type: "external"`. `POST /api/v1/tasks/config/update` needs the full config object, so `apply` changes only this one field of the GET result.

## ADR-0006: Python stdlib-only CLI
**Recorded.** 2026-11-13 11:20 CST (Phase 00)
**Context.** The tool talks JSON to two HTTP APIs and edits config idempotently; existing host tools are bash.
**Options considered.** Bash + curl + jq; Python stdlib; Python with `httpx`.
**Decision.** Python ≥ 3.11, standard library only at runtime (`urllib`, `json`, `getpass`), developed with `uv`, tested with `pytest` against fake servers, linted with `ruff`; `shellcheck` for any shell helpers.
**Consequences.** No runtime dependencies to install; JSON handling and tests are straightforward.

## ADR-0007: Rehearse on a throwaway container first
**Recorded.** 2026-11-13 11:20 CST (Phase 00)
**Context.** The live instance holds Nick's chats and settings.
**Decision.** Phases 03–05 test on a throwaway container (same image tag `v0.13.3`, own volume `owh-test-owu-data`, bound to `127.0.0.1` on a different port, removed afterwards). The live instance is changed only in Phase 05, after a local DB backup.
**Consequences.** Slightly longer path to deploy; no risk to real data before the rehearsal passes.

## ADR-0008: Owner brainstorming recorded as a planning session
**Recorded.** 2026-11-13 11:20 CST (Phase 00)
**Context.** Nick asked (2026-11-13, during planning) that the brainstorming timestamps appear in the timeline as planning, for an accurate record.
**Decision.** A Phase Log entry `Planning: owner brainstorming` with `started 2026-11-13 10:03 CST · finished 2026-11-13 10:59 CST`, the first and last timestamps in `OWH_Brainstorming.md`. The generator already draws `Planning:` entries in the Planning lane; no script change.
**Consequences.** The Planning lane starts at 10:03, before the Phase 00 session (11:02).

## ADR-0009: Secret-scan hook via `core.hooksPath`
**Recorded.** 2026-11-13 11:42 CST (Phase 01)
**Context.** The phase prompt asked for `gitleaks protect --staged`. The installed gitleaks (8.30.1) replaces `protect` with `gitleaks git --staged`.
**Options considered.** Only the pre-commit framework; only a plain hook; both.
**Decision.** A plain `scripts/git-hooks/pre-commit` (enabled with `git config core.hooksPath scripts/git-hooks`) running `gitleaks git --staged --redact --config .gitleaks.toml`, plus an optional `.pre-commit-config.yaml` for the pre-commit framework. The hook fails closed: it refuses to commit if gitleaks is missing. Rule: `sk-or-v1-[0-9a-f]{40,}` (the real key is `sk-or-v1-` + 64 hex characters, checked without printing it); allowlist only `sk-or-v1-TESTKEY...`.
**Consequences.** Works with no extra tooling. `core.hooksPath` is per clone, so each fresh clone must run the one-line setup (documented in CONTRIBUTING); CI gitleaks is the backstop.

## ADR-0010: Install as a launcher script
**Recorded.** 2026-11-13 11:48 CST (Phase 02)
**Context.** `make install` must put `owh-openrouter` on `PATH`. The prompt allowed a launcher or `uv tool install .`.
**Options considered.** (a) `~/.local/bin/owh-openrouter` running `uv run --project <repo> owh-openrouter "$@"`; (b) `uv tool install .`.
**Decision.** (a). Edits to the repo take effect at once with no reinstall, `uninstall` is deleting one file, and there is no second copy of the code in `~/.local/share/uv/tools` to drift. The cost is that the repo must stay at its path and `uv` must be on `PATH`, both true for this single-machine tool.
**Consequences.** One file to document in OSMods in Phase 05; `make install` is not run before then.

## ADR-0011: Testbed on host networking bound to 127.0.0.1
**Recorded.** 2026-11-13 12:06 CST (Phase 03)
**Context.** The Phase 03 prompt asked for a bridge-network testbed with `host.docker.internal`, falling back to `--network host` with `PORT=18080`. Ollama listens on `127.0.0.1:11434` only. From a bridge container, `curl http://host.docker.internal:11434` timed out (exit 28).
**Options considered.** (a) Bridge, and make Ollama listen on the Docker bridge address (a host OS change to `prometheus-ollama.service`); (b) host network with `PORT=18080`, as the prompt's fallback; (c) as (b), plus `HOST=127.0.0.1`.
**Decision.** (c). `start.sh` honours `HOST`, so uvicorn binds `127.0.0.1:18080` only (checked with `ss -ltn`), the same exposure as the prompt's `-p 127.0.0.1:18080:8080`. No host change is needed, and the testbed reaches Ollama and any fake upstream on `127.0.0.1` the same way the live container does.
**Consequences.** The testbed shares the host network namespace, but its name, volume, port and state dir are distinct, and the script refuses the live names. A fake OpenRouter for integration tests listens on `127.0.0.1:<port>` and is reachable by the testbed unchanged.

## ADR-0012: Attribution headers (spec R9 corrected)
**Recorded.** 2026-11-13 12:06 CST (Phase 03)
**Context.** Spec R9 assumed attribution headers are not sent unless configured. Open WebUI 0.13.3 hard-codes `HTTP-Referer: https://openwebui.com/` and `X-Title: Open WebUI` for every request to a URL containing `openrouter.ai` (`utils/headers.py:36-49`; seen on the testbed). Per-connection `headers` are merged last and can override them.
**Options considered.** (a) Leave Open WebUI's defaults; (b) override them with blanks; (c) set OWH's own values.
**Decision.** (a). The headers name the app, not Nick, and the dedicated key already separates usage. Overriding an upstream identifier that Open WebUI's licence asks to keep gains nothing. `apply` sets no `headers` field. Nick can add one later through the connection's `headers` if he wants.
**Consequences.** Requests appear in OpenRouter's app rankings as "Open WebUI". The user guide says so.

## ADR-0013: Key validation via `GET /api/v1/key`
**Recorded.** 2026-11-13 12:06 CST (Phase 03)
**Context.** OpenRouter's `GET /api/v1/models` returned 200 for an invalid key. Open WebUI's `POST /openai/verify` only proxies `{url}/models`, so it would report any key as valid.
**Decision.** `set-key` (and `status`) validate the key with OpenRouter `GET https://openrouter.ai/api/v1/key` and `Authorization: Bearer <key>`. A 200 with a `data` object means valid, and 401 means rejected (`{"error":{"code":401,"message":"User not found."}}`). The format check `^sk-or-v1-[0-9a-f]{64}$` (73 characters) runs first.
**Consequences.** Validation costs nothing (no completion). The label, limit and usage come from the same response, so `status` can show them.

## ADR-0014: OpenRouter allowlist (owner question 1)
**Recorded.** 2026-11-13 12:16 CST (Nick's answer after Phase 03)
**Context.** Phase 03 proposed five models with live prices (`docs/OWH_FINDINGS.md` §7). Nick accepted all five and added three.
**Decision.** The allowlist is these eight IDs. Prices are $/M input / output, fetched 2026-11-13 12:03 CST, all from OpenRouter's live list:

| ID | Role | Context | In | Out |
|---|---|---:|---:|---:|
| `anthropic/claude-sonnet-5.5` | strong general | 1,000,000 | 2.00 | 10.00 |
| `anthropic/claude-haiku-5.5` | cheap, fast | 1,000,000 | 0.10 | 0.50 |
| `google/gemini-4-hydrogen` | long context, multimodal | 1,048,576 | 1.50 | 7.50 |
| `openai/gpt-6.1-terra` | coding | 1,050,000 | 1.00 | 5.00 |
| `google/gemma-4-31b-it:free` | free | 262,144 | 0 | 0 |
| `deepseek/deepseek-v4.1-flash-1017` | very cheap long input (added by Nick) | 1,048,576 | 0.038 | 0.50 |
| `xiaomi/mimo-v2.6-pro` | added by Nick | 1,050,000 | 0.435 | 0.87 |
| `z-ai/glm-5.3-flash` | cheapest output (added by Nick) | 1,048,576 | 0.040 | 0.078 |

**Consequences.** Phase 05 writes these IDs to `config/openrouter-models.txt` and checks them with `owh-openrouter models` (prices are re-fetched then). The free model is rate-limited and its providers may log prompts, depending on owner question 3. `deepseek/deepseek-v4.1-flash-1017` is a dated snapshot and may be retired; `models` flags unknown IDs.

## ADR-0015: Surgical `remove`, snapshots scoped to one Open WebUI
**Recorded.** 2026-11-13 12:35 CST (Phase 04)
**Context.** `remove` must restore the pre-OWH values exactly (S7), but between `apply` and `remove` Nick may add another connection or change the task settings in the UI. Restoring the whole snapshot would silently undo those. Phase 05 also rehearses on the testbed with the same `~/.local/state/owh/`, so "the earliest snapshot" could be one taken of the testbed.
**Options considered.** (a) Write the whole snapshot back. (b) Restore only what OWH changed: its connection slot, `ENABLE_OPENAI_API` and `TASK_MODEL_EXTERNAL`. Separately: a state dir per instance, or a `webui_url` field in each snapshot.
**Decision.** (b). Each snapshot records `webui_url`, the OpenRouter `url`, the `slot` and the `mode` (`replace`, `append` or `update`) plus the full prior OpenAI and task configs. `remove` finds the OpenRouter connection by URL (wherever it is now), puts back the snapshot's entry for a `replace`/`update` slot or deletes it (re-indexing `OPENAI_API_CONFIGS`) for `append`, restores `ENABLE_OPENAI_API` and `TASK_MODEL_EXTERNAL`, and leaves everything else as it is now. By default it uses the earliest snapshot **of the same Open WebUI URL**; `--snapshot FILE` picks another (a one-step rollback), and a snapshot of a different URL is refused (exit 3). Snapshots are kept.
**Consequences.** If nothing else changed, the result equals the snapshot. On the testbed all 403 `config` rows matched byte-for-byte (`key`, `value`) after apply → no-op apply → remove. Connections Nick adds after OWH survive `remove`. A second `remove` is a no-op.

## ADR-0016: Secret handling in the CLI
**Recorded.** 2026-11-13 12:35 CST (Phase 04)
**Context.** Spec S1–S2: the key, the admin password and the session token must never reach argv, env, logs, exceptions or output. Tests and the Phase 05 rehearsal need a non-interactive way in.
**Decision.**
- Secrets come in only through `getpass`, `--password-stdin` (one line on stdin, as `docker login` does), or a 0600 file (`set-key --from-file`, and the key file itself). No env variables and no argv.
- Every secret seen in a run is registered, and every printed or logged line goes through `scrub()`, which removes the registered values and anything shaped like `sk-or-v1-…` or a JWT. HTTP errors carry only a short, scrubbed message (`detail` or `error.message`) and the URL path, raised `from None` so no chained exception holds a body.
- Redirects are never followed, so an `Authorization` header cannot be forwarded to another host. Loopback URLs bypass proxies. The Open WebUI URL must be loopback unless `--allow-remote` is given, and the OpenRouter URL must be https unless it is loopback (the fakes). `models` fetches the public list without the key.
- The action log `~/.local/state/owh/owh.log` (0600) gets one line per run: timestamp, command, result, the key's first 9 characters and a short detail.
**Consequences.** Scrubbing can over-redact. If the password is a common word, that word shows as `<redacted>` in messages. That is the safe direction. A test runs the whole lifecycle and checks that the key, password and token appear in no output or log line, that the key reaches Open WebUI only in `POST /openai/config/update` and OpenRouter only as the `Authorization` header of `GET /api/v1/key`, and that the password goes only to `POST /api/v1/auths/signin`.

## ADR-0017: `apply` keeps hand-made settings
**Recorded.** 2026-11-13 12:35 CST (Phase 04)
**Context.** `apply` must be idempotent and must not fight Nick's own choices made in the admin UI.
**Decision.**
- The connection entry is merged: OWH sets `enable`, `prefix_id: "OR"`, `connection_type: "external"` and `model_ids`, and keeps any other field already on that entry (for example `tags` added in the UI).
- The external task model is set to `qwen3:4b-instruct`, else `qwen3:8b` (ADR-0005), only if the current value is empty or not a local model. A local model that is already set is kept. `--task-model ID` chooses one explicitly. A model missing from Open WebUI's local list is never set, because Open WebUI would silently fall back to the chat model. Without a candidate, `apply` warns and leaves the value alone.
- Placement follows R1: reuse the slot with the OpenRouter URL, else replace the first `https://api.openai.com/v1` entry with an empty key, else append.
**Consequences.** A re-apply after a UI tweak is still a no-op. Changing the allowlist updates `model_ids` in place and writes a new snapshot (`mode: update`).

## ADR-0018: No spend management in OWH (owner question 2)
**Recorded.** 2026-11-13 12:45 CST (Phase 05)
**Context.** Spec S5 and ADR-0002 assumed the new key would carry a spending limit agreed in this project (proposed default $20/month).
**Options considered.** $10, $20 or $50 per month on the key; no limit from this project.
**Decision.** Nick: "no limit... I have spent limits already attached to the API key. So spending is not something we need to manage at the application layer." OWH sets, checks and enforces no spending limit. Whatever limit the key or account has is Nick's, managed on openrouter.ai.
**Consequences.** `set-key` and `status` still show the key's `limit` field as reported by OpenRouter, for information only. Phase 06's "spend guard" task no longer compares the limit with an agreed value; it only documents what Open WebUI shows when a limit or the credit runs out. The ≤ $0.25 cap on build-time test spend per phase is unchanged. Supersedes the "$20/month" default in spec §3.5 and the "own spending limit" wording in ADR-0002 and S5 (spec Amendments v3).

## ADR-0019: OpenRouter privacy allows training and logging providers (owner question 3)
**Recorded.** 2026-11-13 12:45 CST (Phase 05)
**Context.** OpenRouter's account privacy settings decide whether requests may be routed to providers that log or train on prompts. The setting is account-wide, so it also covers the AI Provider Switch key.
**Options considered.** Block them (proposed default); block them and require ZDR; allow them.
**Decision.** Allow them (Nick's answer). OWH changes no account setting; this records the choice.
**Consequences.** All allowlisted models, including the free ones, stay routable. Chats with `OR.` models may be logged or used for training by the upstream provider, so the docs say so (S4). Local models are unaffected.

## ADR-0020: Hidden prompts refuse without a terminal; consistent DB backup
**Recorded.** 2026-11-13 13:05 CST (Phase 05)
**Context.** The phase prompt had Nick run `set-key` and `apply` through Claude Code's `!` prefix. That runs without a TTY: `getpass` warned "Can not control echo" and then hit EOF, crashing with a traceback (nothing was read or written). Separately, the live `webui.db` is in WAL mode with recent changes still in `webui.db-wal`, so the prompt's `docker cp webui.db` backup would have missed them.
**Decision.**
- `read_secret` turns `getpass.GetPassWarning` into an error and catches `EOFError`; both are a refusal (exit 3) with a hint to use a terminal window, `--from-file` or `--password-stdin`. A secret is never read through getpass's echoing fallback. `set-key` uses the same helper. This extends ADR-0016.
- The pre-OWH backup is taken with SQLite's online backup API inside the container (source opened `mode=ro`), copied out with `docker cp`, chmod 0600, and checked with `PRAGMA integrity_check`.
**Consequences.** Nick runs the commands that prompt in a separate terminal window. The backup includes every committed write. Both are in the user guide, and the Phase 05 prompt is corrected.

## ADR-0021: Port 8080 exposure (S6): keep as is, documented
**Recorded.** 2026-11-13 13:45 CST (Phase 06)
**Context.** Spec S6: Open WebUI uses host networking with no `HOST`, so port 8080 listens on every interface (Wi-Fi, `tailscale0`, Docker bridges) while it runs, and a paid key now sits behind the login. Read-only facts: ufw active, default input DROP, no allow rule for 8080; one Open WebUI user (admin), signup off, API keys off. Tailscale's own firewall rules could not be read without root.
**Options considered.** (A) keep as is and document it; (B) bind to loopback with `-e HOST=127.0.0.1` (one container recreate; survives `open-webui-upgrade`); (C) an explicit `sudo ufw deny 8080/tcp`. Table in `docs/OWH_THREAT-MODEL.md` §5. Recommended: B if Open WebUI is never used from another device, else C.
**Decision.** Nick chose A. Nothing was changed on the live container or the firewall.
**Consequences.** The residual risk (reachability depends on ufw staying on and on the admin password; tailnet path unverified) is recorded in the threat model §7 and the OSMods note. B and C stay one step away if Nick changes his mind.

## ADR-0022: Snapshot retention
**Recorded.** 2026-11-13 13:45 CST (Phase 06)
**Context.** Phase 05 left two snapshots in `~/.local/state/owh/snapshots/`: the testbed rehearsal (`webui_url` `http://127.0.0.1:18080`) and the live pre-apply one (`http://127.0.0.1:8080`). Phase 05 assumed both held the key. The Phase 06 sweep showed neither does: a snapshot holds the *prior* connection config, and before OWH that was `api.openai.com` with an empty key. A snapshot taken by a later `apply` after a key rotation would hold the old key.
**Options considered.** Automatic pruning (keep N); keep everything; keep the live undo point and drop the rest by hand.
**Decision.** Keep the live pre-apply snapshot indefinitely: it is what `remove` restores (the earliest one per Open WebUI URL). The testbed snapshot was deleted (its Open WebUI no longer exists and `remove` filters it out anyway). Tests and future rehearsals use a temporary `--state-dir`. No automatic pruning: deleting an undo point silently is worse than a few 0600 files. After a rotation, the docs say to delete snapshots newer than the earliest one once the new key works, then revoke the old key.
**Consequences.** No code change. SECURITY.md and the user guide describe what a snapshot holds and when to delete one.

## ADR-0023: Key expiry warning; no masked `label`
**Recorded.** 2026-11-13 13:45 CST (Phase 06)
**Context.** The dedicated key has `expires_at` 2027-11-13 (findings §6a). After that, `OR.` chats fail. OpenRouter's `label` is a masked preview of the key itself, which the scrubber turned into `sk-or-v1-… (12 chars)...275`.
**Decision.** `set-key` and `status` show `limit`, `limit_remaining`, `limit_reset`, `usage`, `usage_monthly` (set-key) and `expires_at`. When `expires_at` is 30 days away or less, or already past, they print a warning on stderr. `status --json` carries it as `openrouter_key.warning`. Exit codes do not change. A timestamp without a time zone or one that does not parse gives no warning, rather than a guess. `label` is no longer shown.
**Consequences.** Nick sees the expiry in any `status` run from 2027-10-14 on. Rotation steps are in SECURITY.md.

## ADR-0024: Release: MIT licence and a public repo
**Recorded.** 2026-11-13 17:31 CST (Phase 07)
**Context.** Owner question 4 was deferred, with the default "private, All rights reserved". At release, Nick chose to make the repo public and picked MIT (options: MIT, Apache-2.0, public with all rights reserved, stay private).
**Decision.** LICENSE is the MIT licence; NOTICE and CONTRIBUTING say so; `antonizick/OpenWebUI` is made public. No GitHub release is created (not asked for). Before the change: gitleaks over the full history found no leaks, no key, database, `.env` or backup file is tracked, and the LAN and Tailscale addresses and the admin e-mail were removed from the current files.
**Consequences.** Git history still holds those addresses and the e-mail (low sensitivity; history is not rewritten without Nick's say-so). The threat model's description of the firewall posture is now public. To go private again: `gh repo edit antonizick/OpenWebUI --visibility private --accept-visibility-change-consequences` (copies already made stay out there).

## ADR-0025: Add four OpenRouter image-generation models to the allowlist
**Recorded.** 2026-11-14 06:04 CST (post-1.0.0 change, requested by Nick)
**Context.** Nick asked whether any picker model can create images. None could; OpenRouter lists models with image output. A direct test of `google/gemini-3.1-flash-lite-image` with `modalities: ["image","text"]` returned the picture in `message.images` (a data URL), `content` null, and cost $0.0336 for one picture (1,120 image tokens, billed at the `image_output` price, not the text price shown by `owh-openrouter models`).
**Decision.** Add `google/gemini-3.1-flash-lite-image`, `google/gemini-3.1-flash-image`, `openai/gpt-5-image-mini` and `openai/gpt-5-image` to `config/openrouter-models.txt` (twelve models). Spend still unmanaged by OWH (ADR-0018). Nick runs `apply` himself in a terminal.
**Consequences.** Whether Open WebUI 0.13.3 displays the `images` field is untested; the user guide says what to do if it does not. `owh-openrouter models` shows only text prices for these four, so the guide gives the per-picture cost. The pinned allowlist test and docs are updated.

## ADR-0026: Local image generation through P11's ComfyUI, started on demand
**Recorded.** 2026-11-16 15:18 CST (post-1.0.0 change, requested by Nick)
**Context.** Nick wanted a free, private equivalent of `OR.google/gemini-3.1-flash-lite-image`, ideally hosted by Ollama, on the 8 GB RTX 2070. Ollama 0.40.7 here returns 404 for `/v1/images/generations`; its experimental image models (FLUX.2 Klein, Z-Image-Turbo) are documented for macOS, Linux CUDA support is unconfirmed, and Open WebUI 0.13.3's image engines are only OpenAI, Gemini, Automatic1111 and ComfyUI. Project1111 already has a pinned ComfyUI v0.43.0 (`~/.local/share/p11/engine/`) and RealVisXL 5 Lightning (`~/.local/share/p11/models/`, ~18 s per wallpaper in P11's benchmarks), but P11 only starts that engine as a child of P11 Studio, on port 8188.
**Options considered.** (a) Pull an Ollama image model and bridge it to Open WebUI: experimental, unconfirmed on Linux, needs a translation shim, and a new multi-GB download. (b) A separate ComfyUI install plus new models: duplicates ~15 GB that P11 already verified and hash-pinned. (c) Reuse P11's installed engine and models read-only, in a separate process with its own data folders, on demand. (d) As (c) but always running: holds ~5 GB of VRAM that the Ollama chat models need.
**Decision.** (c). User units: `owh-comfyui-proxy.socket` on `127.0.0.1:8189` → `systemd-socket-proxyd --exit-idle-time=10min` → `owh-comfyui.service` (`StopWhenUnneeded`, `ExecStartPost` waits until ComfyUI answers), running `~/.local/bin/owh-comfyui-run`: P11's ComfyUI on `127.0.0.1:8190` with P11's offline flags and no custom nodes, wrapped in `flock` on P11's GPU lock (`~/.cache/p11/gpu.lock`, 20 s wait) so P11 Studio and OWH never load SDXL together. Open WebUI Images: ComfyUI engine, P11's tuned RealVisXL settings (5 steps, CFG 1.5, dpmpp_sde/karras, fp16-fix VAE), 1024×1024, prompt generation on. A workspace model `local-image-realvisxl` (base `qwen3:4b-instruct`, the smallest tool-using local model, so it shares the GPU with SDXL) puts it in the picker with Image on by default. Measured: cold start ~21 s for the engine and 24 s for the first picture; warm 11.7 s with `qwen3:4b-instruct` loaded at the same time.
**Deviation.** The Images config rows were written straight into `webui.db`'s `config` table (the same keys and JSON that `POST /api/v1/images/config/update` writes; 0.13.3 reads them per request, so no restart), and the model through Open WebUI's own `Models.insert_new_model` in a helper process inside the container. The admin API was not usable in this session: no admin password, and the browser extension was not connected. A consistent DB backup was taken first (`webui.db.20261116-1512.pre-local-images.bak`). OWH's own CLI still uses the admin API only.
**Consequences.** Free, private pictures from the picker, ~10 s each when warm; no image editing and poor lettering (SDXL). OWH now depends on P11's engine install: if `p11 update` moves or re-pins it, rerun `scripts/local-images/owh-local-images.sh install` and test. While the engine is warm, P11 Studio waits for the GPU lock; while P11 is busy, an OWH picture fails after 20 s. `qwen3:8b` already had Image among its default features, so it now offers `generate_image` (native tool calling), which it calls only when asked for a picture. Undo: `owh-local-images.sh uninstall`.
**Amended 2026-11-16 17:24 CST.** The first real chat failed: Ollama's default context (4,096 tokens) is smaller than the request (5,976: system prompt plus Open WebUI's built-in tool definitions). The model now sets `num_ctx` 8192; a 6,257-token request then answered in 9.4 s, and a cold-engine picture with that model loaded took 48 s. Because the task model (titles, tags) uses the same `qwen3:4b-instruct` at the default context, Ollama may reload it when the two alternate, costing a few seconds.

## ADR-0027: Web search on by default for every chat model; image models excluded
**Recorded.** 2026-12-02 13:07 CST (planning for Phase 07a, requested by Nick)
**Context.** Nick: "I want all models to default to having the 'web search' enabled." Open WebUI opens a new chat with Web Search on only when every selected model lists `web_search` in `meta.defaultFeatureIds`. Live (v0.13.5, read-only 2026-12-02 13:06 CST): three model rows list it (`qwen3:8b`, `qwen3-8b-web`, the Defiant Fable model). The eight `OR.` text models and the base Ollama models have no row, so they start with it off. The five image models (four `OR.…-image`, `local-image-realvisxl`) have the `web_search` capability switched off on purpose (user guide: image models need Builtin Tools and Web Search off).
**Options considered.** (a) Every model, image models included: picture requests would first run a DuckDuckGo search and mix the snippets into the image prompt, so pictures get slower and prompts noisier. (b) Every chat model; image models keep it off.
**Decision.** (b), Nick's choice in planning.
**Consequences.** By default, every non-image chat, local ones included, sends a search query (generated locally by the task model, ADR-0005) to DuckDuckGo. S4's "local stays local" gains this stated exception (spec amendment v5 in Phase 07a). Web search stays switchable per chat. `DEFAULT_MODELS` and R4 (local default model) are unchanged.

## ADR-0028: Web-search default via the global model default and a new `owh-openrouter web-search` subcommand
**Recorded.** 2026-12-02 13:07 CST (planning for Phase 07a, Nick's choice)
**Context.** Open WebUI 0.13.5 stores a global `models.default_metadata` (`{}` live), merged into every model's meta when the model list is built. A model's own non-`None` values win, and its own `capabilities` keys win. It is written by `POST /api/v1/configs/models`, which replaces all five `ModelsConfigForm` fields, so a partial body would wipe `DEFAULT_PINNED_MODELS`.
**Options considered.** (a) A one-time change (admin UI or API) plus written undo steps: little code, but nothing to re-run or test. (b) A new `owh-openrouter web-search on|off|status` subcommand: sets `defaultFeatureIds: ["web_search"]` in the global default (GET then full POST), fixes any non-image model whose own settings block it, takes a snapshot first (ADR-0015 scoping), verifies, and `off`/`remove` restore it. (c) Per-model rows for every model: models added later would miss out, and it creates many rows.
**Decision.** (b). Admin API only (ADR-0004); no direct DB writes.
**Consequences.** Models added later inherit the default without a re-run. The image-model exclusion needs one explicit rule kept in one place (Phase 07a picks it and records it here as an amendment). The testbed must follow the live image (v0.13.5), not the v0.13.3 pin. Credentials are typed by Nick at hidden prompts, so the phase is `owner`-gated.

**Amendment to ADR-0027 (2026-12-02 14:51 CST, Phase 07a, measured).** Live result: 14 non-image models start new chats with Web Search on, the 5 image models off; Nick confirmed it in the UI. Only one setting changed (the global default). The S4 exception is spec amendment v5. Nick saw "only one" model with it on because the other two rows that had it (Defiant Fable, base `qwen3:8b`) are models he rarely opens (findings §9.5).

**Amendment to ADR-0028 (2026-12-02 14:51 CST, Phase 07a, measured).** *Image-model rule:* a model is an image model if its ID matches a pattern in `config/web-search-exclude.txt` (`OR.*-image`, `OR.*-image-*`, `local-image-*`). One explicit list was chosen over inferring it from `capabilities` because there is no "image model" flag and a text model can have its capability switched off by mistake; the list is shown in `status` and tested against the five live image models. Image models are never edited; they stay off through their own `capabilities.web_search: false`, and `on` warns if a listed model would start on. *"Starts on"* follows the frontend: effective `defaultFeatureIds` contains `web_search` and effective `capabilities.web_search` is not false (image models do inherit the list, harmlessly). *Per-model fixes:* a non-image row whose own `defaultFeatureIds` lacks `web_search` gets it appended; one with `capabilities.web_search: false` gets `true`. *Snapshots* are `kind: "web_search"` (prior global metadata plus the prior `meta` of each edited model, 0600, per URL); `off` and `remove` restore only `defaultFeatureIds` (global and per model) and `capabilities.web_search`, from the oldest snapshot holding each value. *Verified:* testbed v0.13.5 on → no-op → off byte-for-byte → on → remove; a model added after `on` starts on with no re-run (findings §9.6). Live: no per-model edits were needed.

## ADR-0029: Suno Style Writer: Gemini 4 Carbon, an audio-passthrough Filter Function and a Workspace model, managed by `owh-openrouter suno`
**Recorded.** 2026-12-02 20:17 CST (planning for Phase 07b, Nick's choice)
**Context.** Nick writes original music in Suno. He wants to attach MP3s of music in styles he likes, have Gemini 4 Carbon listen to them, and get back a Suno **Style** phrase and an **Exclude styles** phrase. OpenRouter lists `google/gemini-4-carbon` (input text, image, file, **audio**, video; $4.00 / $20.00 per M tokens, audio input $4.00 per M; public `/models`, 2026-12-02 20:12 CST). It is not on the allowlist. Open WebUI v0.13.5 (live, read-only) does **not** send an uploaded audio file to the model: `routers/files.py:process_uploaded_file` matches `audio/*` against `audio.stt.supported_content_types` (`[]` live, which defaults to `audio/*` and `video/webm`), transcribes the file with the local Whisper engine (`audio.stt.engine=""`, model `base`) and indexes the transcript for RAG. The model sees only a lyrics transcript, and nothing at all for an instrumental. No Functions are installed (`function` table empty).
**Options considered.** (a) A Filter Function in the repo, attached only to a new Workspace model "Suno Style Writer" (base `OR.google/gemini-4-carbon`, Suno system prompt), that reads the attached audio file from Open WebUI's storage and sends it as an OpenAI-style `input_audio` content part, keeping the Whisper transcript out. It is installed, updated and removed by a new `owh-openrouter suno install|remove|status` subcommand over the admin API, with a snapshot and a testbed rehearsal. (b) The same filter and prompt as files, pasted in by hand through the admin UI: less code, but no idempotence and no undo. (c) Carbon on the allowlist plus a prompt preset, with the transcript only: the model cannot hear genre, instruments, tempo or production.
**Decision.** (a), Nick's choice. Admin API only (ADR-0004); no direct DB writes (ADR-0026's deviation is not a precedent).
**Consequences.** OWH now runs its own Python code inside Open WebUI with server rights. The filter is small, reviewed, stdlib-only, versioned in the repo, attached to one model (not global) and listed in the threat model. The Whisper transcription still runs locally on upload (global STT settings are not changed); the filter only stops the transcript from being added to the prompt. Each analysis costs input-audio tokens at Carbon's price (roughly 32 tokens per second of audio, so about $0.03 for a 4-minute track plus output; Phase 07b measures it). `remove` also removes the Suno model and filter, because they depend on the connection. The Suno model keeps Web Search off by default (listed in `config/web-search-exclude.txt`). The user guide's claim that `OR.google/gemini-4-hydrogen` "takes audio" is misleading in a normal Open WebUI chat for the same reason, and is corrected. **Measured in Phase 07b (2026-12-02 21:36 CST, findings §10):** audio is about 26 input tokens per second ($0.0063 per minute); a full-song analysis cost $0.063 and follow-ups $0.09–0.11, mostly Carbon's reasoning, which Nick kept at the default. Implementation details settled in the build: the filter takes the audio from `user_message.files` (the UI) or `body.files` (API callers) and removes audio entries only, so the RAG transcript never runs; the model sets `capabilities.builtin_tools: false` (Open WebUI otherwise adds an `<attached_files>` tag with the file name and file tools before any filter runs) and `file_context: true` (other attachments still reach it as text). Filter 1.0.0 re-sent the song on UI follow-ups (their `user_message` has no `files` key); 1.0.1 fixed it, live at 21:33 CST. Nick confirmed the result in Suno: original music with "the same feel, tone, and over-all style".

## ADR-0030: Uploaded MP3s follow the account privacy default (ADR-0019)
**Recorded.** 2026-12-02 20:17 CST (planning for Phase 07b, Nick's choice)
**Context.** The Suno Style Writer sends whole audio files, possibly commercial recordings, to OpenRouter and then Google. ADR-0019 allows providers that log or train on prompts for all of this key's traffic. OpenRouter accepts a per-request `provider.data_collection: "deny"` that would restrict this model alone.
**Options considered.** (a) Deny data collection for this model's requests only: more private, but a request can fail if no Carbon provider qualifies. (b) Keep the account default.
**Decision.** (b), Nick's choice. No per-model provider routing is set.
**Consequences.** Uploaded audio may be logged or used for training by the upstream provider, the same as any `OR.` chat (S4, ADR-0019). The user guide and SECURITY say so next to the Suno section. Revisit with a new ADR if Nick wants the opt-out later. **Phase 07b:** the user guide ("Suno style prompts from an MP3"), SECURITY ("Suno Style Writer"), the README privacy note, spec amendment v6 and threat model T15 state it; the live requests carry no `provider` field.

## ADR-0031: Drop `openai/gpt-5-image-mini` from the allowlist
**Recorded.** 2026-12-02 21:02 CST (Phase 07b, Nick's choice)
**Context.** The first real `apply` of Phase 07b (testbed, real key) refused the allowlist: `unknown model ID(s) in the allowlist: openai/gpt-5-image-mini`. OpenRouter's public `/models` (2026-12-02 20:55 CST, 469 models) no longer lists it; it lists `openai/gpt-5-image` and a newer `openai/gpt-5.4-image-2`. The ID was added on 2026-11-14 (ADR-0025). `apply` validates every ID, so the whole allowlist, including the new `google/gemini-4-carbon`, could not be applied live until this was fixed. Chats on the dead model would fail anyway.
**Options considered.** (a) Drop it (12 IDs). (b) Swap in `openai/gpt-5.4-image-2` (unpriced and untested here). (c) Block the phase.
**Decision.** (a), Nick's choice in the Phase 07b session.
**Consequences.** Three `OR.` image models remain (`gemini-3.1-flash-lite-image`, `gemini-3.1-flash-image`, `gpt-5-image`), plus `Local Image (RealVisXL)`. The live `apply` removes `OR.openai/gpt-5-image-mini` from the picker; its per-model row (Built-in Tools off, ADR-0025) stays in Open WebUI, unused. The user guide's cheat sheet and "Make images" are updated. A replacement can be added later like any model (guide, "Add or remove a model").

## ADR-0032: Suno Lyric Writer: a second workspace model in the same chat, no filter, every capability off, managed by `owh-openrouter suno`
**Recorded.** 2026-12-02 22:27 CST (planning for Phase 07c, Nick's choices in the change request and at intake)
**Context.** After Suno Style Writer (ADR-0029) writes an Analysis, a Style and an Exclude styles block from an MP3, Nick wants a second assistant to write **original lyrics plus Suno meta tags** with him over several turns (brief, pitches, a self-scored draft, rewrites, a song pack), working from that style. He ran the process by hand in Open WebUI and wants it repeatable. Live v0.13.5 (read-only, 2026-12-02 22:25 CST, findings §10.2): a saved chat's history is reloaded per request, so a model picked later in the same chat sees Style Writer's answers as text. But the request's `files` still list the earlier MP3. With `capabilities.file_context` on, RAG would inject the song's Whisper lyrics transcript, and with `builtin_tools` on, `<attached_files>` tags and file tools would expose it. `utils/middleware.py` ~l. 2454–2463 runs the `web_search` feature only as a built-in tool, or as forced RAG under `function_calling: legacy`.
**Options considered.** (a) A second workspace model used in the same chat by switching the picker, without a filter. (b) One model doing both jobs. (c) A scripted Pipe Function. For web search: (i) off entirely; (ii) on through `function_calling: legacy` with `file_context` off; (iii) built-in tools on (the transcript becomes reachable).
**Decision.** (a) and (i), Nick's choices. The model is `owh-suno-lyric-writer` ("Suno Lyric Writer"), with the system prompt in `config/suno/lyric-writer-prompt.md`. It has no `filterIds`; `file_upload`, `file_context`, `builtin_tools`, `web_search`, `image_generation` and `code_interpreter` are all false, and `defaultFeatureIds` is `[]`. It carries the same `meta.owh` marker and goes in the same `suno` snapshot kind (new key `lyric_model`; a missing key in older snapshots means "did not exist"). `suno install|remove|status` handle both models. **Content rules:** original lyrics only; never reuse, quote or paraphrase the reference track's or any existing song's lyrics; no artist, band, song, album or label names in the Lyrics, Style or Exclude styles blocks; reference tracks in the brief are for Nick's ears only. Lyric sessions follow the account privacy default (ADR-0019, as ADR-0030). **Also decided:** Style Writer's Analysis gains one "Vocal phrasing" bullet (its only change; the filter is untouched); there is no syllable-counting tool in this phase (the model self-scores and says the scores are its own judgment); a small pure **pack linter** in the tests checks tags, counts, limits and banned names.
**Consequences.** The Lyric Writer never receives audio or the transcript, and cannot browse. Nick pastes any topical facts into the brief, and he pastes the brief as text (no attachments on this model). `remove` takes out both models before the function. The phase must prove on the testbed that nothing from the earlier MP3 reaches the Lyric Writer. Phase 07c fills in measured costs and results. **Measured (2026-12-02 23:26 CST, Phase 07c):** on the testbed, the Lyric Writer gets its prompt and the earlier answer, but no audio, tools, `<source>`, `<attached_files>` or file name, while the plain base model with default capabilities gets the earlier upload as a `<source>` block naming the file (findings §11.1). A 07b-era install and snapshot (no `lyric_model`) upgrade with one create plus one prompt update and undo to pristine.

## ADR-0033: Lyric Writer base model: Sonnet 5.5 only if a side-by-side shows a measurable gain
**Recorded.** 2026-12-02 22:27 CST (planning for Phase 07c, Nick's answer: "Sonnet if that's expected to be a measurable quality improvement")
**Context.** The change request proposed `OR.anthropic/claude-sonnet-5.5` ($2.00/$10.00 per M). Nick's hand-run session appears to have used `OR.deepseek/deepseek-v4.1-flash-1017` ($0.038/$0.50, a dated snapshot), as seen by the 07b agent. Both are on the allowlist. A lyric session has many turns and a growing history, so the price ratio (roughly 20–50×) matters more than for one-shot use, though both stay in cents.
**Options considered.** (a) Sonnet 5.5 outright. (b) DeepSeek outright. (c) A side-by-side on the same invented brief, then Nick picks.
**Decision.** (c), with Sonnet 5.5 as the choice **only if** it is measurably better: its lyric passes the pack linter where the other does not, or Nick, reading both, judges it clearly better. Otherwise the cheaper model is used. The phase confirms which model the hand-run session actually used and compares against that one. The base model is one constant in `suno.py`, so changing it later is an edit plus `suno install`.
**Consequences.** Phase 07c records the side-by-side (cost, latency, linter results and Nick's pick) here and in findings §11. **Result (2026-12-02 23:26 CST):** the hand-run session used DeepSeek. On one invented four-turn session, both models passed the pack linter on brief, draft and pack. DeepSeek cost $0.0066 at 4–27 s per turn; Sonnet cost $0.3335 at 6–109 s per turn, mostly hidden reasoning. **Nick picked `OR.deepseek/deepseek-v4.1-flash-1017`** (`suno.LYRIC_UPSTREAM`). DeepSeek drifted from the brief's singer, so the prompt now pins brief item 1's singer as the narrator (findings §11.3).

## ADR-0034: Lyric Writer walks one stage per reply and moves on only on explicit approval
**Recorded.** 2026-12-03 10:03 CST (Phase 07c, Nick's feedback after the live session)
**Context.** In the first live session, the Lyric Writer's first reply ran Stage 0, Stage 1 and a full Stage 3 lyric in one go, filling the brief itself from material already in the chat, and a later reply went from the received brief straight to pitches. Nick: "I'd like the 'Suno Lyric Writer' (SLW) To seek agreement from me before we push from phase 1 to 3 to 4 etc. […] it just took phase one and ran with it before I was in agreement already. So a more clear guidance and structured step through those processes would be helpful. Also probably the ability to change the user's mind and walk backwards through the process and re-accomplish some of the earlier steps would be desired." The 07c prompt had said "then go straight to Stage 1" and "then go to Stage 2".
**Options considered.** (a) Prompt rules only: one stage per reply, explicit approval, a status line, a gate line, step back on request. (b) A Pipe Function or Filter that tracks the stage server-side and blocks out-of-order replies. (c) Leave it, and Nick steers by hand.
**Decision.** (a). The prompt's first section, "How the session moves", sets six rules:
- one stage per reply;
- move forward only on explicit approval (answers, edits and picks are not approval: the stage is shown again and the question repeated);
- a status line first (`Brief ✅ v2 → Pitches ▶ → Lyric · → Rewrites · → Pack ·`, ↺ for stages to redo);
- a bold gate line last that starts with "Next:";
- going back is always allowed ("back to the brief", "new pitches", "use draft v2"), with what stays locked stated and later stages marked ↺;
- numbered versions of the brief and drafts.

Stage 0 shows only the blank brief, and a pitch pick is restated and gated before the lyric. No new code runs in Open WebUI (ADR-0032 unchanged).
**Consequences.** The pack linter gains `lint_gate()` (one stage per reply, status line, "Next:" line). An 8-turn scripted session on `deepseek/deepseek-v4.1-flash-1017` (rough answers, a correction, "go", a pitch pick without "go", "go", "back to the brief: …", "go") passed every gate for $0.0094 (findings §11.5). This is model behaviour, not enforcement: if it ever runs ahead, say "back to <stage>". (b) remains possible later if prompt rules prove unreliable.
