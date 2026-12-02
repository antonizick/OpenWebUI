# OWH Phase 07a: Web search on by default for every chat model

**Model:** Opus 5.5 (`/model opus`) · **Depends on:** 07 · **Branch:** `phase-07a-web-search-default` · **Worktree:** `../OpenWebUI-phase-07a` · **Gate:** owner

**Nick must be present:** he types the admin e-mail and password at hidden prompts in a separate terminal window (the CLI refuses without a terminal, ADR-0020), and he checks the model picker in the UI. Never run this phase in hands-off mode.

This is a post-1.0.0 change to the live Open WebUI (like ADR-0025 and ADR-0026). It is authorised to change the live instance, but only after a consistent DB backup and a rehearsal on the testbed, the same way Phase 05 did.

## Context
Open WebUI turns the chat's **Web Search** toggle on for a new chat only when every selected model lists `web_search` in its `meta.defaultFeatureIds`. Only a few models have their own model rows that say so. The base Ollama models without a row, and all eight OpenRouter text models, start with web search off. Nick wants web search on by default for every model. Open WebUI 0.13.5 has a global `models.default_metadata` setting that fills in any model without its own setting (including models added later). OWH will set it through a new, re-runnable CLI subcommand, ADR-0027 and ADR-0028.

## Read first
`CLAUDE.md`, `prompts/OWH_shared-instructions.md`, spec §3 (all Amendments, especially S4 and R4), ADR-0004, ADR-0015, ADR-0016, ADR-0017, ADR-0020, ADR-0026, **ADR-0027 and ADR-0028**, `docs/OWH_FINDINGS.md`, `docs/OWH_USER-GUIDE.md`, `src/owh_openrouter/webui.py`, `cli.py`, `snapshot.py`, `plan.py`, `tests/fakes/server.py`, the OSMods notes `/home/nick/Documents/04 Resources/OSMods/OSMODs README.md` and `Open WebUI.md`. Phase Log entries for 05 and 07.

## Nick's request (verbatim intent, 2026-12-02 12:57 CST)
> Right now OpenWebUI has a series of models Successfully configured models (some local some not-local through open router). Right now, only one of them, defaults to having the "web search" enabled. I want all models to default to having the "web search" enabled.

Answers given during planning (recorded 2026-12-02 13:06 CST):
1. **Image models are excluded.** The four `OR.…-image` models and `Local Image (RealVisXL)` keep web search off (ADR-0027).
2. **Mechanism:** a CLI subcommand that sets the global default through the admin API, fixes per-model exceptions, takes a snapshot first and can undo (ADR-0028).

## Decisions already made
- ADR-0027 ([`docs/OWH_DECISIONS.md`](../docs/OWH_DECISIONS.md)): web search on by default for every chat model; image models excluded.
- ADR-0028: global `models.default_metadata` plus per-model exceptions, through a new `owh-openrouter web-search` subcommand over the admin API.
- ADR-0004 still applies: admin API only, no direct DB writes. ADR-0026's direct-DB deviation is **not** a precedent for this phase.

## Goal
In the live Open WebUI, a **new chat** on any non-image model (local Ollama models, workspace models and all eight `OR.` text models) opens with Web Search already on. The five image models open with it off. The change is made and undone by `owh-openrouter web-search on|off|status`, which is idempotent, snapshot-backed and tested, and models added later inherit the default with no further action.

## What exists (verified 2026-12-02 13:06 CST; re-check before relying on it)
- **Version drift:** the live container runs `ghcr.io/open-webui/open-webui:v0.13.5`, but the docs, the testbed (`scripts/owh-testbed.sh`: `IMAGE=…:v0.13.3`) and `docs/OWH_FINDINGS.md` say v0.13.3. The code facts below were read from the **live v0.13.5** image. Rehearse against v0.13.5: let the testbed take the image tag from a variable (default: the live container's tag) and record the upgrade in the findings.
- **Frontend rule** (v0.13.5 bundle, `Chat.svelte` logic): a feature starts on when `featureAvailable(f) && selectedModels.every(m => m.info?.meta?.defaultFeatureIds?.includes(f))`. `featureAvailable` needs `capabilities[f] ?? true`, the admin switch `features.enable_web_search` (live: `web.search.enable = true`, engine DuckDuckGo) and admin or permission. So a model with **no** `capabilities` object counts as capable.
- **Global default** `open_webui/utils/models.py` (around line 367): `models.default_metadata` is merged into every model's `info.meta` when `/api/models` is built. A model with no `info` gets a copy of the whole default. For other keys a model's own value wins whenever it is not `None`. `capabilities` merge key by key, and **the model's own keys win**. Live value: `models.default_metadata = {}`, `models.default_params = {}`.
- **Admin API** `open_webui/routers/configs.py`: `GET /api/v1/configs/models` and `POST /api/v1/configs/models` (admin) take `ModelsConfigForm {DEFAULT_MODELS, DEFAULT_PINNED_MODELS, MODEL_ORDER_LIST, DEFAULT_MODEL_METADATA, DEFAULT_MODEL_PARAMS}`. The POST writes every field, so **always GET first and send the whole object back** with only `DEFAULT_MODEL_METADATA` changed, or `ui.default_pinned_models` (live: the Defiant Fable model) gets wiped. Also `GET /api/v1/configs/models/defaults`. The admin UI edits the same value (Admin › Settings › Models › global defaults).
- **Per-model API** `open_webui/routers/models.py`: `GET /api/v1/models/model?id=…`, `POST /api/v1/models/model/update` (line ~1145), plus history and version routes. Check the update body shape (full `ModelForm` vs partial) before use.
- **Live `model` rows** (read-only, `mode=ro`):

  | id | base | active | own `defaultFeatureIds` | own `web_search` capability | Under the global default |
  |---|---|---|---|---|---|
  | `qwen3:8b` | none | 1 | `web_search, image_generation, code_interpreter` | true | already on |
  | `qwen3-8b-web` (Qwen3 8B (Web)) | `qwen3:8b` | 1 | `web_search` | true | already on |
  | `hf.co/DavidAU/Qwen3.5-9B-…:Q4_K_M` (Defiant Fable) | none | 1 | `web_search` | true | already on |
  | `local-image-realvisxl` | `qwen3:4b-instruct` | 1 | `image_generation` | false | stays off (image, keep) |
  | `OR.google/gemini-3.1-flash-lite-image`, `OR.google/gemini-3.1-flash-image`, `OR.openai/gpt-5-image`, `OR.openai/gpt-5-image-mini` | none | 1 | none | **false** | stays off (capability wins; image, keep) |
  | `gemma2:9b`, `arena-model` | none | 0 | none | none | inherits (inactive) |

  Models with **no row** (the eight `OR.` text models, `qwen3:4b-instruct`, `qwen3:1.7b`, `nomic-embed-text`, anything pulled later) get the global default whole. So today **no** non-image model needs a per-model fix. The subcommand must still find and fix any non-image model whose own `defaultFeatureIds` lacks `web_search` or whose own capability is `false`, so it stays correct as models change.
- **Discrepancy to explain:** Nick sees web search on by default for only one model, but three rows already list it. Before changing anything, check in the UI with Nick which models start with it on (the pinned Defiant Fable? a saved chat's feature state? a per-user interface setting?) and record what explains the difference in the findings.
- **CLI today** `src/owh_openrouter/cli.py`: subcommands `set-key`, `models`, `apply`, `status`, `remove` (around line 583). `webui.py:WebUI` has `signin`, `get/update_connection_config`, `get/update_task_config`, `list_models`. `snapshot.py` stores the OpenAI connection plus task config per Open WebUI URL (ADR-0015). Exit codes 0–5 are in README.
- **Image-model identification:** there is no flag that says "this is an image model". The default rule in this prompt: a model is an image model if its ID is listed in `config/openrouter-models.txt` under the image section comment, **or** its own `defaultFeatureIds` contains `image_generation` and its own `capabilities.web_search` is `false`. Pick one rule, put it in one place (for example a small `config/web-search-exclude.txt` or a marker in the allowlist file), test it, and record it in ADR-0028's Consequences.
- The working tree had an uncommitted `README.md` edit (Nick's CLI-flag doc tweaks) when this was planned. Do not commit or discard it. Ask Nick if it is still there at claim time.

## Tasks
1. **Pre-check with Nick (read-only).** `owh-openrouter status`, then in the UI list which models start a new chat with Web Search on. Explain the "only one" discrepancy (see above) and record it.
2. **Testbed on v0.13.5.** Let `scripts/owh-testbed.sh` take the image from `OWH_TESTBED_IMAGE`, defaulting to the live container's tag (never pull silently; say how to pull). Update `docs/OWH_FINDINGS.md` with a "v0.13.5" section: the `models.default_metadata` merge, the configs/models endpoints and the per-model update body, each verified on the testbed.
3. **`WebUI` client** (`webui.py`): `get_models_config()`, `update_models_config(full)` (refuses a body missing any of the five fields), `get_model(id)`, `update_model(id, form)`. Use the same error handling and redaction as the existing calls.
4. **Plan logic** (`plan.py` or a new `websearch.py`): a pure function that takes the current models config plus the model list and returns the target global metadata (`defaultFeatureIds` with `web_search` added, other existing default keys kept) and the per-model edits (non-image models whose own `defaultFeatureIds` lacks `web_search` or whose own `capabilities.web_search` is `false`). Image models are never edited. A second run must produce an empty plan.
5. **Subcommand** `owh-openrouter web-search on|off|status [--dry-run]` with `--email` and `--password-stdin` like `apply`:
   - `status`: global default, then per model: own setting / effective / image-excluded. Read-only.
   - `on`: snapshot first (extend `snapshot.py` with a `web_search` section holding the prior `DEFAULT_MODEL_METADATA` and the prior `meta` of every model it will edit; same 0600, same per-URL scoping, ADR-0015), then write, then verify by re-reading `/api/models` that every non-image model's effective `defaultFeatureIds` includes `web_search` and no image model's does. Exit 5 on a partial change.
   - `off`: restore exactly the snapshotted values (global and per-model). It does not touch the connection or task model.
   - `--dry-run` prints the redacted diff.
   - `remove` (the existing command) also restores the `web_search` section if one exists, so a full undo stays one command. Document the order.
6. **Fake server** (`tests/fakes/server.py`): `GET/POST /api/v1/configs/models`, `/api/v1/models/model`, `/api/v1/models/model/update`, and `/api/models` that applies the same merge rule as v0.13.5.
7. **Rehearsal** on the testbed (v0.13.5): create a no-row model, one model with its own `defaultFeatureIds` lacking `web_search`, and one image-style model. Then `web-search on` → no-op re-run → `status` → `off` → restored byte-for-byte → `on` again → `remove` restores everything. Remove the testbed afterwards.
8. **Live.** Make a consistent DB backup through SQLite's backup API to `~/.local/share/open-webui-backups/webui.db.<stamp>.pre-websearch.bak` (0600; method in the user guide). Run `web-search on --dry-run` and show Nick the diff, then `web-search on` (Nick types the credentials in a separate terminal), then `status`. **Verify with Nick in the UI:** a new chat on a local model, on `Qwen3 8B (Web)`, on one `OR.` text model and on `Local Image (RealVisXL)`: web search on, on, on, off. Send one local chat that actually searches. Send at most one cheap `OR.` chat (spend ≤ $0.01) and record the spend.
9. **Docs.** Spec amendment v5 (S4: web-search queries now go to DuckDuckGo from every non-image chat by default, local models included; R4 still holds). User guide: new "Web search by default" section (what, how to switch per chat, `web-search on|off|status`, undo). README command table. `docs/OWH_ARCHITECTURE.md` (new endpoints, snapshot section). SECURITY / threat model: DDG query exposure for local chats. ADR-0027 and ADR-0028 Consequences filled in with what was measured.

## Out of scope
Changing the web-search engine, result count or `web.search.*` settings. Per-user interface settings. Turning web search on for image models. Container env or unit changes. Upgrading or pinning the Open WebUI image (only *record* the 0.13.5 drift and make the testbed follow it). Direct DB writes.

## Tests
- Unit: the plan function (no-row model, own list without `web_search`, own capability `false`, image model untouched, existing default keys kept, idempotence), snapshot round-trip of the `web_search` section, `update_models_config` refusing a partial body, CLI argument parsing and exit codes.
- Fake-server tests for `on` / `off` / `status` / `remove`, including the pinned-models field surviving.
- `make test-testbed` extended with the Task 7 rehearsal (needs `OWH_TESTBED=1`).
- `make check` green (coverage gate 90 %).

## Acceptance criteria
- In the live UI, a new chat on every active non-image model opens with Web Search on, and on each of the five image models with it off. Nick confirms this in-session (quote him in the Phase Log).
- `owh-openrouter web-search on` run a second time changes nothing. `web-search off` restores the pre-phase values exactly (shown on the testbed; on live only if Nick asks).
- `DEFAULT_PINNED_MODELS`, `DEFAULT_MODELS` and `MODEL_ORDER_LIST` are unchanged after `on` and after `off`.
- A model pulled into Ollama after the change starts with web search on, with no re-run (checked on the testbed with a model added after `on`, or reasoned from the merge rule with the evidence cited).
- The DB backup exists (0600) and the docs state where web-search queries go.

## Phase-specific docs
`docs/OWH_FINDINGS.md` (v0.13.5 section), spec amendment v5, ADR-0027/0028 Consequences, README, user guide, architecture, SECURITY and threat model, CHANGELOG `[Unreleased]`. OSMods `Open WebUI.md` ("Web search on by default (OWH, <TS>)": what, why, how to undo, the backup path) and `OSMODs README.md` (at-a-glance, section, "Where things live", "Last updated"). Vault note. If the image-model exclusion rule lives in a config file, list it in the guide.

Then the standard close-out checklist.
