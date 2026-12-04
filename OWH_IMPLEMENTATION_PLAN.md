# OWH: OpenWebUI Hybrid Implementation Plan

**Spec:** [`docs/OWH_SPECIFICATION.md`](docs/OWH_SPECIFICATION.md). **Decisions:** [`docs/OWH_DECISIONS.md`](docs/OWH_DECISIONS.md). **Agent rules:** [`CLAUDE.md`](CLAUDE.md). **Shared phase instructions:** [`prompts/OWH_shared-instructions.md`](prompts/OWH_shared-instructions.md)
**Last updated:** 2026-12-03 18:59 CST (phase 07c complete)

> ⚠️ **Mandatory:** every agent that works on this project keeps this file accurate. **Before doing any other work, set your phase to `🔄 In progress` and commit that change to `main`** (claim protocol: `prompts/OWH_shared-instructions.md` §1a). Other agents read this table from `main`. At the end, set it to `✅ Complete` or `⛔ Blocked` and add a Phase Log entry. See `CLAUDE.md`.

## How to run a phase
Open Claude Code in `/home/nick/Work/OpenWebUI` and type one of:
- `/phase`: run the next eligible phase. It checks dependencies, tells you if you're on the wrong model, resumes an `In progress` phase, and asks about any open questions it needs.
- `/phase NN`: run a specific phase.
- `/phase status`: show progress and what's next, without doing any work.
- `/phase-add [after NN] <request or file>`: plan a new lettered phase (`07a`) from a change request. No product work, no claim.

**Optional hands-off runs (PhaseHypervisor):** `phx preflight /home/nick/Work/OpenWebUI` asks the foreseeable questions once, then `phx run /home/nick/Work/OpenWebUI` runs the remaining phases unattended through `/phase NN --auto`, honouring the Gate column. Manual `/phase` stays the standard way; you can switch between the two at any phase boundary, and `/phase` stops if a `phx` supervisor is running this plan.

The agent merges a completed phase into `main` and pushes it without asking (Nick's standing git authority); review its close-out summary.

Each phase is claimed by a `chore(plan): start phase NN` commit on `main` and runs in its own worktree, `../OpenWebUI-phase-NN`, so parallel sessions never share a checkout. `/phase status` flags any branch or worktree whose row is not `🔄 In progress`.

**Parallelism:** after Phase 01, Phases **02** (tool scaffold) and **03** (verification spike) can run in parallel in separate sessions; they touch different files (02: `pyproject.toml`, `src/`, `tests/`, CI; 03: `docs/OWH_FINDINGS.md`, `scripts/owh-testbed.sh`, ADRs). Everything else is sequential.

**Gate column** (read only by PhaseHypervisor; manual `/phase` ignores it): `auto` = may run unattended; `review` = pause for Nick after it; `owner` = Nick starts it. Empty means `auto`.

**Status values:** ⬜ Not started · 🔄 In progress · ⛔ Blocked · ✅ Complete. Always write the icon **and** the word.

## Phases

| Phase | Phase Name | Phase Purpose | AI Model to Use | Depends on | Status | Prompt to Initiate This Phase | Gate |
|---|---|---|---|---|---|---|---|
| 00 | Planning & spec refinement | Review source docs, resolve decisions, write the spec, plan and prompts | Opus 5.5 (`/model opus`) | none | ✅ Complete | n/a (planning session) | owner |
| 01 | Repository foundation & governance | Governance files, secret-scan hook, private GitHub repo | Sonnet 5.5 (`/model sonnet`) | 00 | ✅ Complete | [`prompts/OWH_phase-01-repo-foundation.md`](prompts/OWH_phase-01-repo-foundation.md) | auto |
| 02 | Tool scaffold & quality gates | uv project, CLI skeleton, fakes, pytest/ruff/shellcheck/gitleaks in CI | Sonnet 5.5 (`/model sonnet`) | 01 | ✅ Complete | [`prompts/OWH_phase-02-tool-scaffold.md`](prompts/OWH_phase-02-tool-scaffold.md) | auto |
| 03 | Verification spike | Prove Open WebUI 0.13.3 and OpenRouter API facts on a throwaway container; propose the model shortlist | Opus 5.5 (`/model opus`) | 01 | ✅ Complete | [`prompts/OWH_phase-03-verification-spike.md`](prompts/OWH_phase-03-verification-spike.md) | auto |
| 04 | `owh-openrouter` CLI | `set-key`, `models`, `apply`, `status`, `remove`; idempotent, snapshot/restore, tested against fakes and the testbed | Opus 5.5 (`/model opus`) | 02, 03 | ✅ Complete | [`prompts/OWH_phase-04-owh-openrouter-cli.md`](prompts/OWH_phase-04-owh-openrouter-cli.md) | auto |
| 05 | Rehearsal & live deploy | Real key, rehearsal on the testbed, backup, apply to the live instance, verify both backends in the UI, OSMods docs | Opus 5.5 (`/model opus`) | 04 | ✅ Complete | [`prompts/OWH_phase-05-rehearsal-and-live-deploy.md`](prompts/OWH_phase-05-rehearsal-and-live-deploy.md) | owner |
| 06 | Hardening, security & QA | Threat model, secret scans, upgrade survival, offline behaviour, spend guard, exposure review, follow-ups | Opus 5.5 (`/model opus`) | 05 | ✅ Complete | [`prompts/OWH_phase-06-hardening-and-qa.md`](prompts/OWH_phase-06-hardening-and-qa.md) | review |
| 07 | Release & handover | User guide, final report with timeline, CHANGELOG 1.0.0, vault and OSMods final, private repo pushed | Sonnet 5.5 (`/model sonnet`) | 06 | ✅ Complete | [`prompts/OWH_phase-07-release-and-handover.md`](prompts/OWH_phase-07-release-and-handover.md) | review |
| 07a | Web search on by default | New chats on every non-image model (local and `OR.`) open with Web Search on; image models stay off. New `owh-openrouter web-search on\|off\|status` over the admin API's global model default, snapshot and undo; live change after backup | Opus 5.5 (`/model opus`) | 07 | ✅ Complete | [`prompts/OWH_phase-07a-web-search-default.md`](prompts/OWH_phase-07a-web-search-default.md) | owner |
| 07b | Suno Style Writer | Attach an MP3 in a chat and Gemini 4 Carbon listens to the audio and writes a Suno **Style** and **Exclude styles** phrase. Adds `google/gemini-4-carbon` to the allowlist, an audio-passthrough Filter Function and a "Suno Style Writer" Workspace model via new `owh-openrouter suno install\|remove\|status`, snapshot and undo; live change after backup | Opus 5.5 (`/model opus`) | 07a | ✅ Complete | [`prompts/OWH_phase-07b-suno-style-writer.md`](prompts/OWH_phase-07b-suno-style-writer.md) | owner |
| 07c | Suno Lyric Writer | After Suno Style Writer, switch the same chat to a second workspace model, "Suno Lyric Writer", which reads the Analysis and Style from the history and runs a staged session (brief, three pitches, a self-scored lyric with Suno section tags and cues, rewrite rounds, a song pack of Lyrics, Style and Exclude styles). No filter and every capability off, so no audio or Whisper transcript reaches it; Style Writer gains a "Vocal phrasing" bullet; `owh-openrouter suno install\|remove\|status` manage both models; a base-model side-by-side; live change after backup | Opus 5.5 (`/model opus`) | 07b | ✅ Complete | [`prompts/OWH_phase-07c-suno-lyric-writer.md`](prompts/OWH_phase-07c-suno-lyric-writer.md) | owner |

## Timeline
Generated by `scripts/phase_timeline.py` from the Phase Log and git; refreshed on `main` at every close-out, block, resume and `/phase-add`. Do not edit between the markers.

<!-- phase-timeline:start (generated by scripts/phase_timeline.py; do not edit) -->
![OWH timeline](docs/OWH_TIMELINE.svg)

*Generated from the Phase Log Timeline bullets and git, as of 2026-12-03 19:02 CST. ≈ marks a time inferred from git or a heading. Idle gaps over 60 min start a new chart below and are collapsed in the image. Regenerate with `python3 scripts/phase_timeline.py --write`; do not edit by hand.*

```mermaid
gantt
    title OWH session 1, 2026-11-13 10:03 to 13:51 CST
    dateFormat YYYY-MM-DD HH:mm
    axisFormat %H:%M
    section Planning
    Owner brainstorming :done, plan1, 2026-11-13 10:03, 2026-11-13 10:59
    Planning & spec refinement :done, p00, 2026-11-13 11:02, 2026-11-13 11:24
    section Phases
    01 Repository foundation & governance :done, p01s1, 2026-11-13 11:40, 2026-11-13 11:42
    02 Tool scaffold & quality gates :done, p02s1, 2026-11-13 11:44, 2026-11-13 11:46
    03 Verification spike :done, p03s1, 2026-11-13 11:51, 2026-11-13 12:10
    04 owh-openrouter CLI :done, p04s1, 2026-11-13 12:18, 2026-11-13 12:37
    05 Rehearsal & live deploy :done, p05s1, 2026-11-13 12:43, 2026-11-13 13:25
    06 Hardening, security & QA :done, p06s1, 2026-11-13 13:38, 2026-11-13 13:51
```

```mermaid
gantt
    title OWH session 2, 2026-11-13 17:27 to 17:32 CST
    dateFormat YYYY-MM-DD HH:mm
    axisFormat %H:%M
    section Phases
    07 Release & handover :done, p07s2, 2026-11-13 17:27, 2026-11-13 17:32
```

```mermaid
gantt
    title OWH session 3, 2026-12-02 12:57 to 14:53 CST
    dateFormat YYYY-MM-DD HH:mm
    axisFormat %H:%M
    section Planning
    +07a Phase 07a inserted :done, plan2, 2026-12-02 12:57, 2026-12-02 13:08
    section Phases
    07a Web search on by default :done, p07as3, 2026-12-02 14:03, 2026-12-02 14:53
```

```mermaid
gantt
    title OWH session 4, 2026-12-02 20:12 to 19:02 CST
    dateFormat YYYY-MM-DD HH:mm
    axisFormat %H:%M
    section Planning
    +07b Phase 07b inserted :done, plan3, 2026-12-02 20:12, 2026-12-02 20:18
    +07c Phase 07c inserted :done, plan4, 2026-12-02 22:21, 2026-12-02 22:30
    section Phases
    07b Suno Style Writer :done, p07bs4, 2026-12-02 20:28, 2026-12-02 21:38
    07c Suno Lyric Writer :done, p07cs4, 2026-12-02 22:53, 2026-12-03 19:02
```

| Phase | Name | Started | Finished | Merged | Active | Blocked | Claim |
|---|---|---|---|---|---:|---:|---|
| plan | Owner brainstorming | 2026-11-13 10:03 CST | 10:59 |  | 56 m |  | n/a |
| 00 | Planning & spec refinement | 2026-11-13 11:02 CST | 11:24 |  | 22 m |  | n/a |
| +07a | Phase 07a inserted | 2026-12-02 12:57 CST | 13:08 |  | 11 m |  | n/a |
| +07b | Phase 07b inserted | 2026-12-02 20:12 CST | 20:18 |  | 6 m |  | n/a |
| +07c | Phase 07c inserted | 2026-12-02 22:21 CST | 22:30 |  | 9 m |  | n/a |
| 01 | Repository foundation & governance | 2026-11-13 11:40 CST | 11:42 | 11:42 | 2 m |  | `a9c405b` |
| 02 | Tool scaffold & quality gates | 2026-11-13 11:44 CST | 11:46 | 11:46 | 2 m |  | `9eb5dff` |
| 03 | Verification spike | 2026-11-13 11:51 CST | 12:10 | 12:10 | 19 m |  | `879a1f8` |
| 04 | `owh-openrouter` CLI | 2026-11-13 12:18 CST | 12:37 | 12:37 | 19 m |  | `2bf3c35` |
| 05 | Rehearsal & live deploy | 2026-11-13 12:43 CST | 13:25 | 13:25 | 42 m |  | `0efb977` |
| 06 | Hardening, security & QA | 2026-11-13 13:38 CST | 13:51 | 13:51 | 13 m |  | `2a6aef1` |
| 07 | Release & handover | 2026-11-13 17:27 CST | 17:32 | 17:32 | 5 m |  | `01eb9f7` |
| 07a | Web search on by default | 2026-12-02 14:03 CST | 14:53 | 14:53 | 50 m |  | `653c190` |
| 07b | Suno Style Writer | 2026-12-02 20:28 CST | 21:38 | 21:38 | 1 h 10 m |  | `b6da6bc` |
| 07c | Suno Lyric Writer | 2026-12-02 22:53 CST | 2026-12-03 19:02 CST | 19:02 | 20 h 9 m |  | `478f8b2` |

**Totals:** elapsed 20 d 8 h (first recorded start to 2026-12-03 19:02 CST) · active phase time 23 h 51 m (sum over phases) · blocked or paused 0 m · idle 19 d 4 h in 3 gap(s) over 60 min.
<!-- phase-timeline:end -->

### Model rationale
- **Opus 5.5** for 03 (reading Open WebUI's real behaviour and API shapes correctly is the foundation of everything after it), 04 (idempotent config merge, snapshot/restore round-trip, secret handling), 05 (changes a live instance holding Nick's data; judgment over risk) and 06 (security review).
- **Opus 5.5** for 07a (changes the live instance; the full-object config POST and the per-model merge rule are easy to get subtly wrong, and the snapshot/undo must be exact).
- **Opus 5.5** for 07b (changes the live instance and runs OWH code inside Open WebUI; the filter must hook the right point in v0.13.5's request pipeline, and the Suno system prompt is prompt engineering judged by results).
- **Opus 5.5** for 07c (changes the live instance; extending `suno install/remove` to two models must stay backward compatible with the live snapshots, the capability settings that keep the reference transcript out are subtle, and the staged lyric prompt is prompt engineering judged by results).
- **Sonnet 5.5** for 01 and 02 (well-specified scaffolding, governance files and CI) and 07 (docs and packaging).

### Dependency graph
```
00 ──> 01 ──┬──> 02 ──┐
            └──> 03 ──┴──> 04 ──> 05 ──> 06 ──> 07 ──> 07a ──> 07b ──> 07c
            (02 ∥ 03)
```

### Definition of done (checked in the final phase)
- [x] The Open WebUI model picker shows the local Ollama models **and** the allowlisted OpenRouter models (prefixed); picking either one gets a reply from that backend (verified in the live UI and in OpenRouter Activity for the dedicated key). *Evidence: Phase 05 live `status`; Nick's acceptance; key usage matches (final report §3).*
- [x] New chats still default to the local model; titles, tags and follow-ups are generated locally (ADR-0005 outcome). *Evidence: ADR-0005; findings §4; 1 upstream request per chat.*
- [x] With OpenRouter unreachable, local models still list and work; the measured model-list delay is recorded. *Evidence: findings §8.3: picker 0.12–0.13 s offline; local chat works.*
- [x] The configuration survives a container recreate on the same volume (`open-webui-upgrade` path) with no change to that script. *Evidence: findings §8.2; `tests/integration/test_hardening.py`.*
- [x] `owh-openrouter apply` is idempotent; `remove` restores the pre-apply values exactly (verified on the testbed). *Evidence: Phase 05 live no-op re-apply; Phase 04 testbed 403 rows restored.*
- [x] The key is in none of: the repo and its history (gitleaks clean), logs, `docker inspect`, shell history, process lists. *Evidence: findings §8.1: 0 hits; gitleaks no leaks (Phase 07).*
- [x] The dedicated key has a spending limit; the OpenRouter privacy settings match Nick's answer. *Evidence: key limit $50/month is Nick's on openrouter.ai (ADR-0018); privacy per ADR-0019.*
- [x] Docs current: README, user guide, SECURITY, `docs/OWH_ARCHITECTURE.md`, `docs/OWH_FINAL-REPORT.md` (with the generated timeline), CHANGELOG, OSMods (`Open WebUI.md` + README), vault note. *Evidence: README, user guide, SECURITY, architecture, final report, CHANGELOG 1.0.0, OSMods, vault note.*
- [x] Private GitHub repo `antonizick/OpenWebUI` up to date; every throwaway container, volume and test file removed. *Evidence: `gh repo view` PRIVATE; no `owh-test*` container or volume left.*

## Owner questions
| # | Question | Status / proposed default | Needed by |
|---|---|---|---|
| 1 | Which OpenRouter models go on the allowlist? | Answered 2026-11-13 12:16 CST: all five Phase 03 proposals plus three added by Nick, eight in total: `anthropic/claude-sonnet-5.5`, `anthropic/claude-haiku-5.5`, `google/gemini-4-hydrogen`, `openai/gpt-6.1-terra`, `google/gemma-4-31b-it:free`, `deepseek/deepseek-v4.1-flash-1017`, `xiaomi/mimo-v2.6-pro`, `z-ai/glm-5.3-flash` (ADR-0014; prices in `docs/OWH_FINDINGS.md` §7). Phase 05 writes them to `config/openrouter-models.txt` | Phase 05 |
| 2 | Spending limit for the new dedicated key | Answered 2026-11-13 12:45 CST: no limit from this project; spend is not managed at the application layer, and any limit on the key or account is Nick's on openrouter.ai (ADR-0018) | Phase 05 |
| 3 | OpenRouter account privacy: allow providers that log or train on prompts? | Answered 2026-11-13 12:45 CST: allow them (ADR-0019) | Phase 05 |
| 4 | Licence, if the repo is ever made public | Answered 2026-11-13 17:32 CST: MIT licence and a public repo (ADR-0024) | Phase 07 |
| 5 | Base model for Suno Lyric Writer | Answered 2026-12-02 23:26 CST: DeepSeek v4.1 flash (`OR.deepseek/deepseek-v4.1-flash-1017`). Both models passed the pack linter in the side-by-side; DeepSeek cost $0.0066 against Sonnet 5.5's $0.3335 for the same four turns (ADR-0033, findings §11.3) | Phase 07c |

## Phase Log
Newest entries at the bottom. Format: `### YYYY-MM-DD HH:MM TZ: Phase NN: <title> (<status>)` (timestamp from `date '+%Y-%m-%d %H:%M %Z'`, never a bare date). **The first bullet is always the Timeline:** `- **Timeline:** started <TS> (claim commit <hash>) · finished <TS> · merged <TS | not merged yet>` (add ` · blocked <TS> to <TS>` per `⛔` interval; *started* is the claim commit's time). Then bullets: built, deviations, follow-ups, tests.

### 2026-11-13 11:20 CST: Planning: owner brainstorming (✅ Complete)
- **Timeline:** started 2026-11-13 10:03 CST · finished 2026-11-13 10:59 CST
- Nick's own pre-planning, recorded at his request (ADR-0008). Times are the two timestamped entries in `OWH_Brainstorming.md`: 10:03 CST (drafting a prompt for this capability with another AI) and 10:59 CST (the final request sent to Claude Code, quoted in spec §1).
- No repo or system changes; the output is the request that Phase 00 planned from.

### 2026-11-13 11:20 CST: Phase 00: Planning & spec refinement (✅ Complete)
- **Timeline:** started 2026-11-13 11:02 CST · finished 2026-11-13 11:24 CST
- Read `OWH_Brainstorming.md`, the OSMods notes `Open WebUI.md` and `AI Provider Switch.md`, `OpenRouter Analysis.md`, the user units and the live container/DB config (read-only). Found: Open WebUI v0.13.3 in Docker (host network, volume `open-webui`); a dead stored OpenAI connection (`api.openai.com`, empty key); background tasks run on the chat model (`task.model.external=""`).
- Owner decisions (one round): prefix `OWH`; a new dedicated OpenRouter key; a curated prefixed allowlist; configuration scripted via the admin API (ADR-0001…0004). Proposed ADR-0005 (local task model); planning defaults ADR-0006 (stdlib Python CLI), ADR-0007 (throwaway rehearsal), ADR-0008 (brainstorming in the timeline).
- Wrote spec with Amendments (A1–A4, R1–R9, S1–S7), ADR log, this plan (7 build phases), shared instructions, 7 phase prompts, `CLAUDE.md`, `/phase`, `/phase-add`, change-request template, vault note `02 Projects/OWH Implementation Plan.md`.
- Open questions: 1–3 needed by Phase 05; 4 deferred.
- No host system changes in Phase 00. Repo is local only until Phase 01 creates the private GitHub repo.

### 2026-11-13 11:42 CST: Phase 01: Repository foundation & governance (✅ Complete)
- **Timeline:** started 2026-11-13 11:40 CST (claim commit a9c405b) · finished 2026-11-13 11:42 CST · merged 2026-11-13 11:42 CST
- Built: README, LICENSE ("All rights reserved"), NOTICE, THIRD_PARTY_NOTICES, SECURITY, CONTRIBUTING, CODE_OF_CONDUCT (by reference to Contributor Covenant 2.1), CHANGELOG, `.gitignore`, `.dockerignore`, `.editorconfig`, `.gitleaks.toml` (OpenRouter rule + `sk-or-v1-TESTKEY` allowlist), `scripts/git-hooks/pre-commit`, `.pre-commit-config.yaml`, `.github/` (CI with gitleaks-action pinned to commit SHA `e0c47f4` = v3.0.0 and checkout `3d3c42e` = v7.0.1, issue and PR templates, Dependabot for github-actions), `docs/OWH_ARCHITECTURE.md`.
- Deviation (ADR-0009): hook uses `gitleaks git --staged` (gitleaks 8.30.1 has no `protect`); it fails closed if gitleaks is missing.
- Key shape: the real key matches `^sk-or-v1-[0-9a-f]{64}$` (checked with `grep -c`, not printed), so the rule `{40,}` covers it.
- Tests: `gitleaks detect` over history: no leaks. Negative test: a staged file with a random `sk-or-v1-<64 hex>` made `git commit` fail with "leaks found: 1" (exit 1); a `sk-or-v1-TESTKEY…` file passed the hook; scratch files deleted, never committed. `shellcheck` (0.11.0, via its mise install path since the mise shim has no default version) is clean on `scripts/git-hooks/pre-commit`.
- `grep -rn '{'` hits only: `phase-add.md`, two phase prompts, `phase_timeline.py` f-strings and `${ secrets.GITHUB_TOKEN }` in `ci.yml` (all literal).
- Follow-ups: `shellcheck` shim has no global version set in mise (`mise use -g shellcheck@0.11.0`) — Phase 02's `make check` needs it on PATH; `core.hooksPath` must be set in any fresh clone; CI jobs for pytest/ruff arrive in Phase 02.
- No host OS changes (nothing outside the repo and the vault note, `git config core.hooksPath` is repo-local).

### 2026-11-13 11:46 CST: Phase 02: Tool scaffold & quality gates (✅ Complete)
- **Timeline:** started 2026-11-13 11:44 CST (claim commit 9eb5dff) · finished 2026-11-13 11:46 CST · merged 2026-11-13 11:46 CST
- **Model:** ran as Sonnet 5.5 (plan lists Sonnet 5.5)
- Built: `pyproject.toml` (hatchling, no runtime deps, dev group pytest + ruff, `uv.lock`), `src/owh_openrouter/` (`cli.py` with five stub subcommands exiting 2, `paths.py`, `secrets.py`, `allowlist.py` implemented; `webui.py`, `openrouter.py`, `snapshot.py` interface only), `tests/fakes/server.py` (fake Open WebUI and OpenRouter with request log, marked TODO(phase-04)), `Makefile` (`check`, `test`, `lint`, `install`, `uninstall`), CI jobs `python` and `shellcheck` (actions pinned by SHA; `astral-sh/setup-uv` v10.3.3 = `68559e9`), Dependabot `uv` ecosystem, empty `config/openrouter-models.txt`, ADR-0010 (launcher script install), dev licences in THIRD_PARTY_NOTICES.
- Deviation: ruff excludes the vendored `scripts/phase_timeline.py` (identical in every repo, must not be edited).
- Verified: `uv run owh-openrouter --help` lists all five subcommands; `pyproject.toml` has `dependencies = []`; `uv lock --check` clean.
- Tests: 31 passed (paths, redact, key-file permissions 0644/0640/0604/0666 refused and 0600 accepted, allowlist, CLI stubs, fakes smoke). `make check` green with shellcheck 0.11.0 and gitleaks (no leaks) on PATH.
- Follow-ups: the mise `shellcheck` shim still has no global version, so `make lint` fails in a plain shell until Nick runs `mise use -g shellcheck@0.11.0` (a host config change I did not make; I put the mise install dir on PATH for the check). CI result on GitHub is checked after the push. `make install` was not run; the launcher is an OSMods item for Phase 05.
- No host OS changes.

### 2026-11-13 12:10 CST: Phase 03: Verification spike (✅ Complete)
- **Timeline:** started 2026-11-13 11:51 CST (claim commit 879a1f8) · finished 2026-11-13 12:10 CST · merged 2026-11-13 12:10 CST
- **Model:** ran as Opus 5.5 (plan lists Opus 5.5)
- Built: `scripts/owh-testbed.sh` (`up|down|status|reset|token`), `docs/OWH_FINDINGS.md` (one section per task, with evidence and the Phase 04 consequence), ADR-0005 → Accepted, ADR-0011 (testbed on host network bound to 127.0.0.1), ADR-0012 (attribution headers, R9 corrected), ADR-0013 (key validation via `/api/v1/key`), spec Amendments v2 (§3.6), real-endpoint table in `docs/OWH_ARCHITECTURE.md`, owner question 1 proposal.
- Key findings:
  - `prefix_id` is stored as `"OR"` (Open WebUI adds the dot).
  - With `model_ids` set, Open WebUI never fetches OpenRouter's model list: about 0.1 s with the upstream closed, unroutable or slow, against 10.8–11.0 s without (`AIOHTTP_CLIENT_TIMEOUT_MODEL_LIST`, default 10 s). No timeout tuning is needed.
  - `TASK_MODEL_EXTERNAL=qwen3:4b-instruct` keeps title, tags and follow-ups local. End-to-end, there was exactly 1 upstream request per chat.
  - The stored config beats env vars across a container recreate (except with `ENABLE_PERSISTENT_CONFIG=false`).
  - Omitting `ENABLE_OPENAI_API` in `config/update` silently disables all OpenAI connections. The tasks update needs the full object (a partial body is a 422).
  - OpenRouter `/models` returns 200 for invalid keys, so validation must use `/api/v1/key`.
  - Open WebUI always sends `HTTP-Referer`/`X-Title` to openrouter.ai.
- Deviations:
  - The testbed uses `--network host` with `HOST=127.0.0.1 PORT=18080`, because the bridge network could not reach Ollama on 127.0.0.1 (curl exit 28). This is the prompt's fallback plus a loopback bind (ADR-0011).
  - Spec R9 was wrong and is amended.
- Spend: $0.00 (public `/models` only, plus 401 probes with an all-zero fake key).
- Tests:
  - `shellcheck scripts/owh-testbed.sh` clean.
  - `down, down, up, up (no-op), status` ran twice in a row, then a final `down`; all idempotent.
  - `make check` green (31 passed, ruff, shellcheck, gitleaks no leaks).
  - Cleanup: no `owh-test*` container or volume, the fake servers are stopped, and `~/.local/state/owh/` is removed.
  - The live `open-webui` StartedAt was `2026-11-13T17:40:48.65503915Z` before and after, and its config was only read.
- Follow-ups:
  - Phase 04 aligns the fakes with the findings (listed in its prompt).
  - Phase 05 confirms the real `/api/v1/key` body (label, limit, `limit_reset`).
  - The picker shows raw IDs (`OR.anthropic/claude-sonnet-5.5`), not pretty names. Workspace Models could give friendly names later if Nick wants them (not in scope).
  - The mise `shellcheck` shim still needs `mise use -g shellcheck@0.11.0` (host config, not changed).
- No host OS changes. The testbed state dir was created and removed, nothing persists, and the live instance is untouched.

### 2026-11-13 12:37 CST: Phase 04: `owh-openrouter` CLI (✅ Complete)
- **Timeline:** started 2026-11-13 12:18 CST (claim commit 2bf3c35) · finished 2026-11-13 12:37 CST · merged 2026-11-13 12:37 CST
- **Model:** ran as Opus 5.5 (plan lists Opus 5.5)
- Built: the five commands, as specified, with exit codes 0–5 and a 0600 action log `~/.local/state/owh/owh.log`.
  - `set-key`: hidden prompt or `--from-file` (0600), whitespace trimmed, control characters rejected, format `^sk-or-v1-[0-9a-f]{64}$`, live `GET /api/v1/key` with 401/402/429 explained, atomic 0600 write, replace only on confirmation or `--force`.
  - `models`: `--search`, `--json`, $/M from per-token strings, `free`/`variable`.
  - `apply`: `--dry-run`, `--task-model`; R1 placement; snapshot before the first write; verify after.
  - `status`: `--json`, `--no-login`.
  - `remove`: `--snapshot`, `--delete-key`, `--yes`.
  - New modules `net.py` (no redirects, timeouts, scrubbed errors, loopback/https URL rules), `plan.py` (pure desired-state logic and redacted diff) and `errors.py`. The fakes are aligned with the findings (19-field task config with 422, `null` enable, OpenRouter error shape, public `/models`, failure injection).
  - ADR-0015 (surgical `remove`, snapshots tagged with the Open WebUI URL), ADR-0016 (secret handling), ADR-0017 (keep hand-made settings). First `docs/OWH_USER-GUIDE.md` draft.
- Deviations:
  - `remove` restores only what OWH changed (its slot, `ENABLE_OPENAI_API`, `TASK_MODEL_EXTERNAL`), not the whole snapshot, so connections added later survive (ADR-0015).
  - Snapshots carry `webui_url`. This was found while checking the Phase 05 prompt: a testbed rehearsal shares `~/.local/state/owh/`, so its snapshot would otherwise have been the "earliest" one for the live `remove`.
  - Added `--password-stdin` (admin password, one line on stdin) for the rehearsal and tests (ADR-0016).
  - Dev dependency `pytest-cov` (MIT; `coverage` Apache-2.0).
  - The Phase 05 prompt is corrected: global options go before the command, and the rehearsal uses `--password-stdin < admin-password`.
- Tests:
  - `make check` green: 147 passed, 1 skipped (the testbed test), coverage 96.8 % (gate 90 %), ruff, shellcheck 0.11.0, gitleaks no leaks.
  - Error paths covered: bad key formats incl. `TESTKEY` and escape codes, 401/402/429, unreachable Open WebUI or OpenRouter, wrong password, non-admin, idempotence, snapshot before the first write (a failed first write gives exit 4 with the snapshot present), partial failure exit 5 then `remove` repairs it, verify mismatch exit 5, unknown allowlist ID, empty allowlist, remote URL refused, plain-http OpenRouter refused, foreign snapshot refused.
  - A lifecycle secret audit checked every output line and the log. The key reaches Open WebUI only in `POST /openai/config/update` and OpenRouter only as the `Authorization` header of `GET /api/v1/key`. The password goes only to sign-in.
  - **Testbed:** `OWH_TESTBED=1 uv run pytest -m testbed` passed three times: twice at 12:30 CST (the first run also showed a collection error from a helper named `testbed`, since renamed) and once at 12:34–12:35 CST after the snapshot change (1 passed, 40.7 s). Output: "403 config rows restored byte-for-byte (key, value); 5 local + 2 OR models listed; 1 chat reached the fake". The sequence was apply → `/api/models` shows `OR.vendor/model-a`, `OR.vendor/model-b:free` next to the Ollama models → a chat through `OR.vendor/model-a` reached the fake as `vendor/model-a` with the key → `status --json` → a no-op re-apply left the rows identical → `remove` restored all 403 `config` rows.
  - A real OpenRouter public list (12:32 CST, $0) knows all eight ADR-0014 IDs. Prices match ADR-0014, and MiMo is $0.435/M in.
- Cleanup: no `owh-test*` container or volume is left, `~/.local/state/owh/` was removed, and the live `open-webui` StartedAt is `2026-11-13T17:40:48.65503915Z` before and after; it was never contacted.
- Spend: $0.00.
- Follow-ups:
  - The mise `shellcheck` shim still needs `mise use -g shellcheck@0.11.0` (host config, not changed; this run put the install dir on PATH).
  - `owh-testbed.sh down` leaves an empty `~/.local/state/owh/` behind (it removes only `testbed/`). It is harmless, but Phase 06 could tidy it.
  - Snapshots hold prior keys and are never pruned. Phase 06 should decide on retention.
  - `status --no-login` can show only version, key file, key info and snapshots, because the task and model endpoints need a session.
  - Phase 05 records the real `/api/v1/key` fields.
- No host OS changes (`make install` is Phase 05).

### 2026-11-13 13:25 CST: Phase 05: Rehearsal & live deploy (✅ Complete)
- **Timeline:** started 2026-11-13 12:43 CST (claim commit 0efb977) · finished 2026-11-13 13:25 CST · merged 2026-11-13 13:25 CST
- **Model:** ran as Opus 5.5 (plan lists Opus 5.5)
- **Nick's acceptance (in session):** "both backends work, local and OpenRouter chats answered".
- Owner questions answered 2026-11-13 12:45 CST: Q2 no spend management in OWH; any limit is Nick's on openrouter.ai (ADR-0018). Q3 allow logging/training providers (ADR-0019). Spec Amendments v3. Phase 06 prompt (spend guard) adjusted.
- Built and done:
  - `config/openrouter-models.txt` = the eight ADR-0014 IDs; `owh-openrouter models` showed all known with prices.
  - Dedicated key set by Nick with `set-key`: `~/.config/owh/openrouter.key` 0600 (dir 0700), different from the ai-provider key, whose mtime (2026-10-17 11:28:08) is unchanged. `/api/v1/key`: limit 50, `limit_reset` monthly, **`expires_at` 2027-11-13**; all fields in `docs/OWH_FINDINGS.md` §6a.
  - `make install` from the main checkout: `~/.local/bin/owh-openrouter`, works from a new login shell.
  - Rehearsal on the testbed with the real key: apply → 13 models (5 local, 8 `OR.`) → one chat on `OR.z-ai/glm-5.3-flash` replied "OK" ($0.00000766) → Ollama logged 3 `POST /api/chat` (title, tags, follow-ups) and the key's usage equalled that one chat → re-apply no-op → `remove` restored the empty `api.openai.com` entry and task model `''` → `down` (no container or volume left).
  - Backup: `~/.local/share/open-webui-backups/webui.db.20261113-125838.pre-owh.bak` (0600, integrity ok, 403 config rows, 31 chats).
  - Live (Nick in a terminal): `apply --dry-run` (diff identical to the rehearsal), `apply` at 13:03 CST (snapshot `~/.local/state/owh/snapshots/20261113T190320.791540Z.json`, tagged `http://127.0.0.1:8080`), second `apply` "already up to date; nothing written", `status`: connection 0 OpenRouter, prefix OR, 8 allowlisted, task model `qwen3:4b-instruct`, 8 OpenRouter + 5 local models. Container not restarted (StartedAt `2026-11-13T17:40:48.65503915Z` throughout).
  - UI: Nick's OpenRouter chat on `OR.z-ai/glm-5.3-flash` (two turns) got a locally generated title; key usage $0.0173995 = rehearsal + those two turns exactly, so no background task went to OpenRouter.
  - OSMods: `Open WebUI.md` (new section "OpenRouter models (OWH, 2026-11-13 13:05 CST)", corrected "everything stays local", container config and models) and `OSMODs README.md` (at a glance, section 5, where things live, last updated).
- Deviations:
  - `!` has no TTY: the first `set-key` crashed in `getpass` (EOFError, nothing read or written). Fixed: hidden prompts refuse with exit 3 and a hint (ADR-0020, 4 new tests). Nick ran every prompting command in a separate terminal; the Phase 05 prompt and user guide are corrected.
  - Backup through SQLite's backup API instead of `docker cp webui.db`, because the DB is in WAL mode with recent writes in `-wal` (ADR-0020).
  - `owh-testbed.sh`: the cold start (≈1.1 GB embedding download) took ≈150 s, over the 120 s wait, and the rerun skipped admin creation. Now 300 s, and `ensure_admin` runs on an existing container too.
  - Live `apply` ran from the worktree (`uv run --project …-phase-05`), since the launcher points at the main checkout, which lacked the allowlist and fix until this merge.
  - The shipped-allowlist test now pins the eight IDs.
- Spend: build tests $0.0000077 (rehearsal). Nick's own UI check $0.0174. Total key usage $0.0173995 (≤ $0.25).
- Tests: `make check` green: 151 passed, 1 skipped, coverage 96.8 %, ruff, shellcheck, gitleaks no leaks. Rehearsal transcript and live outputs as above.
- Follow-ups (Phase 06 prompt notes added): key expiry warning or rotation reminder before 2027-11-13; `status` shows the masked `label` awkwardly; the rehearsal snapshot (testbed URL, holds the key) sits next to the live one, so include it in snapshot retention; a benign Ollama 500 at 13:07:43 was a client-cancelled request.
- Host OS changes: `~/.local/bin/owh-openrouter`, `~/.config/owh/`, `~/.local/state/owh/`, the pre-OWH backup, and Open WebUI's stored config (connection 0, `TASK_MODEL_EXTERNAL`). All documented in OSMods. **Undo:** `owh-openrouter remove [--delete-key]`, `make uninstall`, revoke the key; or restore the backup.

### 2026-11-13 13:51 CST: Phase 06: Hardening, security & QA (✅ Complete)
- **Timeline:** started 2026-11-13 13:38 CST (claim commit 2a6aef1) · finished 2026-11-13 13:51 CST · merged 2026-11-13 13:51 CST
- **Model:** ran as Opus 5.5 (plan lists Opus 5.5)
- **Nick's decision (in session):** S6 port 8080: "Keep as is, documented" (ADR-0021). He was offered B (bind to `127.0.0.1`) and C (`ufw deny 8080`).
- Built:
  - `docs/OWH_THREAT-MODEL.md`: assets, trust boundaries, every key store with its permissions, threats T1–T13, the S6 options table, a code review for leaks, residual risks.
  - `docs/OWH_FINDINGS.md` §8: sweep, R2, R5, 402, exposure.
  - `tests/integration/test_hardening.py`.
  - Key-expiry warning in `set-key`/`status` and `label` dropped (ADR-0023, 9 new unit tests).
  - Fake OpenRouter `expires_at` and `chat_status`.
  - `owh-testbed.sh down` removes an empty `~/.local/state/owh/`.
  - ADR-0021…0023, spec Amendments v4, dev licence audit (all permissive, matches THIRD_PARTY_NOTICES), and SECURITY / user guide / README / architecture / CHANGELOG / Phase 07 prompt updates.
- **Secret sweep** (counts only; the pattern was passed through an fd, never argv):
  - The OWH key is only in `~/.config/owh/openrouter.key` (0600/0700) and 1 row of the live `webui.db`. That was read with a `--network none` throwaway container with the volume mounted `:ro`; no other table or file.
  - 0 hits in: git history, working trees, `~/Documents`, `~/.bash_history`, `docker inspect`, `docker logs`, the journal, the process list, snapshots, `owh.log`, and the upgrade and manual backups (all pre-OWH).
  - Phase 05's "snapshots contain the key" was wrong: they hold the prior config, which had no key.
- **R2:** testbed recreate with `open-webui-upgrade`'s own `make_recipe`/`create_from_recipe` (sourced from the script). New container healthy in 20 s, 5 OWH rows byte-identical, `status` identical (8 OR, 5 local, task model local). The script's `run_test` checks don't involve the OpenAI connection.
- **R5** (real 8-ID allowlist): `/api/models` was 0.12 s healthy, 0.13 s with the port closed and 0.12 s unroutable (Phase 03: 0.10–0.11 s). A local `qwen3:4b-instruct` chat took 3.02 s with OpenRouter unroutable; an `OR.` chat with the port closed failed with HTTP 500 in 0.04 s.
- **Spend guard:** OWH manages no spend (ADR-0018); the key reports `limit` 50, `limit_reset` monthly. A simulated 402 reaches the user as HTTP 402 with the upstream message, in 0.03 s.
- Host changes: deleted the stale testbed rehearsal snapshot `~/.local/state/owh/snapshots/20261113T185705.631666Z.json` (no key, `webui_url` :18080, ADR-0022). Nothing else. The live container was stopped throughout (Nick stopped it at 13:37 CST, before this phase) and was not started; the firewall was not touched.
- Spend: $0.00 (fake upstream only).
- Tests: `make check` green: 161 passed, 2 skipped, coverage 96.9 %, ruff, shellcheck 0.11.0 (mise install dir on PATH), gitleaks no leaks. `OWH_TESTBED=1 uv run pytest -m testbed`: 2 passed in 206.8 s. No `owh-test*` container or volume left.
- Follow-ups (each with an owner or a deferral reason):
  - **Nick:** `~/.bash_history` has the AI Provider Switch key on an `ai-provider set-key` line. Remove the line and consider rotating that key. Out of OWH's scope; not touched.
  - **Nick (optional):** two 2026-11-09 manual backups in `~/.local/share/open-webui-backups/` are 0644 (the dir is 0700). `chmod 600` them; they are not OWH's files.
  - **Nick (host config, deferred since Phase 01):** `mise use -g shellcheck@0.11.0` so `make lint` works in a plain shell.
  - Deferred, accepted: Tailscale reachability of 8080 could not be checked without root (ADR-0021 residual).
  - Closed: `status --no-login` cannot show connections (Open WebUI needs a session), by design. Friendly picker names are a new feature, not in scope (use `/phase-add` if wanted). An `ENABLE_PERSISTENT_CONFIG` warning is not detectable through the API; T11 documents it, nothing sets it, and the R2 test would catch it. The Phase 05 Ollama 500 was benign.

### 2026-11-13 17:32 CST: Phase 07: Release & handover (✅ Complete)
- **Timeline:** started 2026-11-13 17:27 CST (claim commit 01eb9f7) · finished 2026-11-13 17:32 CST · merged 2026-11-13 17:32 CST
- **Model:** ran as Sonnet 5.5 (plan lists Sonnet 5.5)
- **Nick's decisions (in session):** release option "Make public"; licence MIT (owner question 4 answered, ADR-0024).
- Built: final `docs/OWH_USER-GUIDE.md` (daily use, add or remove a model, spend, troubleshooting table, full undo); `docs/OWH_FINAL-REPORT.md` (what was built, ADRs, Definition-of-done evidence, spend, residual risks, open items, generated timeline block); Definition of done ticked with evidence (all nine items met, none became a follow-up); README (status, licence), CHANGELOG `[1.0.0]`, OSMods `Open WebUI.md` and README, vault note.
- Public-release prep (ADR-0024): LICENSE is MIT, NOTICE and CONTRIBUTING updated; the Wi-Fi LAN and Tailscale addresses and the admin e-mail were removed from the current docs. Git history still holds them (not rewritten). gitleaks over all history: no leaks; no key, DB, `.env` or backup tracked.
- Spend: $0.00 (docs only; build total on the key $0.0173995).
- Tests: `make check` green: 161 passed, 2 skipped, coverage 96.9 %, ruff, shellcheck, gitleaks no leaks. No testbed run (no code changed).
- Follow-ups for Nick (not OWH's): remove the AI Provider Switch key line from `~/.bash_history` and consider rotating that key; optional `chmod 600` of two old manual backups; `mise use -g shellcheck@0.11.0`; rotate the OWH key before 2027-11-13.
- No host OS changes beyond the OSMods text. No GitHub release was created.

### 2026-12-02 13:07 CST: Planning: phase 07a inserted (Planned)
- **Timeline:** started 2026-12-02 12:57 CST · finished 2026-12-02 13:08 CST
- **Request (Nick, via `/phase-add`):** only one model starts a chat with Web Search on; he wants every model to default to it on.
- **Grounding (live v0.13.5, read-only):** three model rows already list `web_search` in `defaultFeatureIds` (`qwen3:8b`, `qwen3-8b-web`, the Defiant Fable model). The eight `OR.` text models and the base Ollama models have no row, so they start with it off. The four `OR.…-image` models have `capabilities.web_search: false`; `local-image-realvisxl` defaults to `image_generation` only. Open WebUI 0.13.5's global `models.default_metadata` is `{}` and is merged into every model (a model's own values win). The phase must explain why Nick sees only one. **The live container is v0.13.5; the docs and the testbed say v0.13.3.**
- **Scope:** new `owh-openrouter web-search on|off|status` subcommand (global default via `POST /api/v1/configs/models` with the full object, per-model fixes for non-image models, snapshot, verify, undo; `remove` also restores it); the testbed follows the live image tag; rehearsal; DB backup; live change verified with Nick in the UI; spec amendment v5 (S4: DuckDuckGo queries from local chats by default); docs and OSMods.
- **Placement:** after 07, the last completed phase, so it runs next. Depends on 07. No not-started phases to rewire; 07a is now the last phase.
- **Model:** Opus 5.5. It changes the live instance, and the full-object config write and the merge rule are easy to get subtly wrong. **Gate:** `owner` (Nick types the admin credentials and checks the UI).
- **Decisions (Nick, in planning):** image models excluded (ADR-0027); CLI subcommand plus global default (ADR-0028). No owner questions left open.
- **Other files:** `prompts/OWH_phase-07a-web-search-default.md` (new); `docs/OWH_DECISIONS.md` (ADR-0027, ADR-0028, and the missing ADR-0026 index row); vault note; timeline. Nothing on the live system changed. Nick's uncommitted `README.md` edit was left alone.

### 2026-12-02 14:53 CST: Phase 07a: Web search on by default (✅ Complete)
- **Timeline:** started 2026-12-02 14:03 CST (claim commit 653c190) · finished 2026-12-02 14:53 CST · merged 2026-12-02 14:53 CST
- **Model:** ran as Opus 5.5 (plan lists Opus 5.5)
- **Nick (in session):** committed his pending README edit as-is (`d3d7aec`); the model he saw with web search on was `Qwen3 8B (Web)`; ran the live commands from a script and confirmed the UI: "Tested good" (new chats on a local model, `Qwen3 8B (Web)` and an `OR.` text model start with Web Search on, `Local Image (RealVisXL)` off).
- **"Only one" explained:** three rows already listed `web_search` (`qwen3:8b`, `qwen3-8b-web`, Defiant Fable); Nick uses only `Qwen3 8B (Web)`. Every other model had no row and started off (findings §9.5).
- Built: `owh-openrouter web-search on|off|status [--dry-run] [--exclude F]` (`websearch.py` pure logic mirroring the v0.13.5 merge and the frontend's "starts on" rule; `WebUI.get/update_models_config` refusing a partial body, `get_model`/`update_model` refusing a row without write access); `web_search` snapshot kind (`snapshot.py`); `remove` restores the web-search default after the connection; `config/web-search-exclude.txt` (image-model rule, ADR-0028 amendment); fake server with configs/models, model rows and the merge; testbed follows the live image (`OWH_TESTBED_IMAGE`, default the live container's, never pulls).
- Live (2026-12-02 14:43 CST, v0.13.5): backup `~/.local/share/open-webui-backups/webui.db.20261202-1427.pre-websearch.bak` (0600, integrity ok); dry run showed one change (`DEFAULT_MODEL_METADATA.defaultFeatureIds: None -> ['web_search']`), no per-model edits; `on` → 14 models start on, 5 image models off; second `on` no-op; `status` nothing "not as wanted"; pinned/default models, order and default params unchanged (read-only DB check). Snapshot `~/.local/state/owh/snapshots/20261202T204331.877836Z.json`.
- Acceptance: UI confirmed by Nick (above); idempotent (live and testbed); `off` restored 410 `config` rows byte-for-byte on the testbed and `remove` restored again; pinned/default/order unchanged after `on` and `off` (testbed, live after `on`); a model added after `on` starts on with no re-run (testbed, findings §9.6); backup 0600 and docs state where queries go (SECURITY, threat model T14, spec amendment v5).
- Deviations: none from the prompt. The optional local search chat and the ≤ $0.01 `OR.` chat were not sent (Nick's UI check covered the acceptance criterion). Spend: $0.00.
- Tests: `make check` green: 215 passed, 3 skipped, coverage 96.6 %, ruff, shellcheck, gitleaks no leaks. `make test-testbed` on v0.13.5: 3 passed (apply/remove, hardening, web-search rehearsal) in 211 s; testbed removed.
- Docs: findings §9; spec amendment v5; ADR-0027/0028 amended with measurements; README, user guide ("Web search by default", troubleshooting, undo, options), architecture, SECURITY, threat model T14, CHANGELOG, shared instructions and CLAUDE.md (v0.13.5 / testbed image); OSMods `Open WebUI.md` and `OSMODs README.md`; vault note.
- Follow-ups: findings §2–§8 were measured on v0.13.3; the v0.13.5 testbed suite passes, but the per-section text was not re-verified line by line. Nick may delete the older manual backup `webui.db.20261109-095529.bak` (0644) or `chmod 600` it.

### 2026-12-02 20:18 CST: Planning: phase 07b inserted (Planned)
- **Timeline:** started 2026-12-02 20:12 CST · finished 2026-12-02 20:18 CST
- **Request (Nick, via `/phase-add`):** attach MP3s of music he likes in Open WebUI, have `google/gemini-4-carbon` (OpenRouter) assess them, and get a Suno **Style** phrase and an **Exclude styles** phrase for his own original Suno songs.
- **Grounding (live v0.13.5 and OpenRouter public `/models`, read-only, $0):** Carbon exists (audio input, $4.00/$20.00 per M, audio $4.00/M) and is not on the allowlist. **Open WebUI never sends an uploaded MP3 to the model:** `files.py:process_uploaded_file` sends `audio/*` to local Whisper ("base", `audio.stt.engine=""`, supported types `[]` = default `audio/*`) and indexes only the transcript. So the user guide's "Hydrogen takes audio" is misleading in chat. No Functions are installed. Open WebUI already uses `input_audio` content parts internally (STT via chat completions), so that shape is the one to send.
- **Scope:** Carbon on the allowlist; a small audio-passthrough Filter Function (`functions/owh_suno_audio.py`) attached only to a "Suno Style Writer" Workspace model (`owh-suno-style-writer`, base `OR.google/gemini-4-carbon`, system prompt `config/suno/system-prompt.md`, Web Search off); new `owh-openrouter suno install|remove|status` with snapshot (kind `suno`) and undo; `remove` runs it first; testbed rehearsal with a generated tone; one real Carbon call; DB backup; live check with Nick's own MP3; spend cap $0.50; spec amendment v6, findings §10, threat model T15, docs, OSMods.
- **Placement:** after 07a, the last completed phase, so it runs next. Depends on 07a, because it extends `remove`, the snapshot kinds and `config/web-search-exclude.txt`. There are no not-started phases to rewire, so 07b is now the last phase. Nothing can run in parallel.
- **Model:** Opus 5.5. It changes the live instance and runs OWH code inside Open WebUI's request pipeline, and the system prompt is prompt engineering. **Gate:** `owner` (Nick types the admin credentials, uploads his MP3 and judges the result in Suno).
- **Decisions (Nick, in planning):** Filter plus Workspace model through a CLI subcommand (ADR-0029); uploaded MP3s follow the account privacy default, with no `data_collection` opt-out (ADR-0030). No owner questions left open. Phase defaults: Suno limits are verified in the phase (fallback Style ≤ 1000 characters, no artist names), and audio is sent only with the turn it is attached to.
- **Other files:** `prompts/OWH_phase-07b-suno-style-writer.md` (new); `docs/OWH_DECISIONS.md` (ADR-0029, ADR-0030); vault note; timeline. Nothing on the live system changed. The live DB was read with `mode=ro`, and the container was only grepped.

### 2026-12-02 21:38 CST: Phase 07b: Suno Style Writer (✅ Complete)
- **Timeline:** started 2026-12-02 20:28 CST (claim commit b6da6bc) · finished 2026-12-02 21:38 CST · merged 2026-12-02 21:38 CST
- **Model:** ran as Opus 5.5 (plan lists Opus 5.5)
- **Nick (in session):** dropped `openai/gpt-5-image-mini` from the allowlist (OpenRouter no longer lists it, `apply` refused the whole list; ADR-0031); kept Carbon's default reasoning after seeing that reasoning, not audio, is most of the cost; ran the live commands from two scripts in a terminal window; tested in the UI and in Suno. Verdict: "Once I tested the material in Suno It worked perfectly. It was original music. It did not plagiarize at all. However, it did have the same feel, tone, and over-all style of the sample I gave it." The no-attachment test answered "I didn't receive any audio. Attach an MP3 to this message and send it again."; the darker and upbeat follow-ups worked "well".
- Built: `functions/owh_suno_audio.py` (Filter Function 1.0.1: audio of the current message → `input_audio` parts on the last user message, audio entries dropped from `body.files`/`metadata.files`, size check before reading, clear errors, no network/writes/logging); `config/suno/system-prompt.md`; `suno.py` (forms with `meta.owh = {managed, sha256}`, `plan_install`, `plan_remove`, `status_report`); `owh-openrouter suno install|remove|status [--dry-run] [--exclude F]` with snapshot kind `suno`, verification and exit 5 on a partial change; `webui.py` Functions and model create/update/delete calls; `remove` order now Suno → web search → connection; fakes for Functions, model create/delete and an `input_audio` log without base64; `google/gemini-4-carbon` on the allowlist, `owh-suno-*` on the web-search exclusion list; `*.mp3` etc. in the ignore files.
- Findings (§10): filter inlets run after Open WebUI's per-message `<attached_files>` tagging but before the RAG file handler, so the model sets `builtin_tools: false` and `file_context: true` and the filter removes only audio entries; Functions answer 401 for a missing ID and toggles flip; a new function is inactive. Audio is about 26 tokens/s. Suno publishes no official field limits (defaults used, sources in §10.6).
- Live (2026-12-02 21:09–21:33 CST, v0.13.5): backup `~/.local/share/open-webui-backups/webui.db.20261202-2103.pre-suno.bak` (0600, integrity ok); `apply` (+Carbon, −gpt-5-image-mini) and no-op re-run; `suno install` (4 steps) and no-op re-run; `suno status` clean; `web-search status`: Carbon on, Suno model off and excluded. Container not restarted. Nick's 3:36 track: the analysis named sawtooth bass, drum machine, ~93 BPM and section timings (Style 344, Exclude 181 characters, no names).
- **Bug found live and fixed:** filter 1.0.0 re-sent the song on a UI follow-up (its `user_message` has no `files` key, and the filter fell back to the chat-wide `body.files`): 5,622 audio tokens again, $0.114. 1.0.1 uses only `user_message.files` when `user_message` is present; unit test and a testbed step for that exact request shape; updated live with `suno install` at 21:33 CST (snapshot, 1 step); the next follow-up carried 0 audio tokens.
- Acceptance: Suno Style Writer in the picker and answering from the audio (live, above); the testbed fake logged exactly one `input_audio` mp3 part and no transcript; no-attachment reply as required; `OR.google/gemini-4-carbon` in the picker; `apply` and `suno install` re-runs change nothing (live and testbed); `suno remove` and `remove` restore `function`, `model` and `config` rows byte-for-byte (testbed); backup 0600; spend recorded below; docs state that audio goes to OpenRouter and Google and may be logged or trained on.
- Deviations: (1) ADR-0031, the allowlist is 12 IDs, not 13. (2) The rehearsal ran against the fake OpenRouter through Open WebUI's chat API with the UI's request shapes, not in a browser; the browser path was verified live. (3) On the fresh testbed the API upload was indexed as text, not transcribed (cause not pinned down, findings §10.1); live uploads are transcribed. (4) Filter 1.0.0 → 1.0.1 during the live check (above).
- Spend: $0.0622 (one real Carbon call on the testbed, 5 s tone) + $0.2775 (live: analysis $0.0633, follow-up with the bug $0.1144, no-audio $0.0054, fixed follow-up $0.0943) = **$0.34** of the $0.50 cap.
- Tests: `make check` green: 259 passed, 4 skipped, coverage 96.3 %, ruff, shellcheck, gitleaks no leaks. Testbed: `tests/integration/test_suno_testbed.py` 1 passed in 287 s (v0.13.5); testbed removed.
- Docs: findings §10; spec amendment v6; ADR-0029/0030 consequences, ADR-0031; README (commands, privacy), user guide ("Suno style prompts from an MP3", Hydrogen audio correction, Carbon row, image models, undo, troubleshooting, options), architecture, SECURITY, threat model T15, CHANGELOG; OSMods `Open WebUI.md` and `OSMODs README.md`; vault note.
- Follow-ups: after any Open WebUI upgrade, run `owh-openrouter suno status` and one test chat (the filter relies on v0.13.5's request pipeline). Pitch and key judgments are unreliable (Carbon put a 440 Hz tone at about 1 kHz). If follow-up cost matters, a lower reasoning effort could be tried later (Nick kept the default). Testbed snapshots of the real call were deleted with the scratch state dir.

### 2026-12-02 22:30 CST: Planning: phase 07c inserted (Planned)
- **Timeline:** started 2026-12-02 22:21 CST · finished 2026-12-02 22:30 CST
- **Request (Nick, via `/phase-add` with the vault change request `OWH CR 07c Suno Lyric Writer.md`):** a second picker model, **Suno Lyric Writer**, used in the same chat after Suno Style Writer. It reads the Analysis, Style and Exclude styles from the history and works with Nick through a brief, three pitches, a self-scored first lyric with Suno section tags and cues, rewrite rounds and a song pack (Lyrics, Style, Exclude styles, Suno checklist). Installed by `owh-openrouter suno`.
- **Grounding (live v0.13.5 read-only, $0):** `suno.py` and `cmd_suno` handle exactly one model; `run_suno_plan` treats every non-function step as *the* model, so two models need per-ID dispatch; `restore_suno` uses the earliest suno snapshot, and the two live suno snapshots have no Lyric Writer key (a missing key must mean "did not exist"). **Found:** in the UI follow-up shape the request's `files` still list the chat's earlier MP3, and with the default `file_context` on, RAG would inject the reference song's Whisper lyrics transcript into the new model; `builtin_tools` on would add `<attached_files>` and file tools. So the Lyric Writer turns both off. In v0.13.5 the web-search toggle works only as a built-in tool (or under `function_calling: legacy`, `middleware.py` ~l. 2454–2463), which is why web search is off entirely. `owh-suno-*` already excludes the new ID from the web-search default. Both candidate base models are already on the allowlist.
- **Scope:** `config/suno/lyric-writer-prompt.md`; a two-model `suno.py`/`cli.py` (snapshot key `lyric_model`, backward compatible); a "Vocal phrasing" bullet in Style Writer's prompt; a pure pack linter in the tests; Suno tag and limit research with sources (findings §11); testbed rehearsal of the same-chat switch (no audio, transcript, `<source` or `<attached_files>`) and of the old-snapshot undo; a base-model side-by-side; DB backup; a live session with Nick; spend cap $1.00; spec amendment v7, docs, OSMods.
- **Placement:** after 07b (Nick's choice and the phase it builds on); depends on 07b. No not-started phases to rewire; 07c is now the last phase. Nothing can run in parallel.
- **Model:** Opus 5.5: live change, backward-compatible extension of snapshot/undo, the transcript-exclusion capability settings, and a long staged prompt judged by results. **Gate:** `owner` (Nick types credentials, picks the base model, runs the session and judges it in Suno).
- **Decisions (Nick, at intake 2026-12-02 22:27 CST):** two models in one chat, no filter, every capability off, web search off entirely, Vocal phrasing bullet, no syllable counter, pack linter in tests (ADR-0032); base model by side-by-side, with Sonnet 5.5 only if it shows a measurable gain (ADR-0033, owner question 5, picked in the phase); the phase agent may read the hand-run lyric chat read-only to learn its flow, never copying it into the repo. Phase defaults: lyrics hard cap 3,000 characters if Suno publishes no limit; common section tags only.
- **Other files:** `prompts/OWH_phase-07c-suno-lyric-writer.md` (new); `docs/OWH_DECISIONS.md` (ADR-0032, ADR-0033); vault note; timeline. Nothing on the live system changed; the live container was only grepped.

### 2026-12-03 18:59 CST: Phase 07c: Suno Lyric Writer (✅ Complete)
- **Timeline:** started 2026-12-02 22:53 CST (claim commit 478f8b2) · finished 2026-12-03 19:02 CST · merged 2026-12-03 19:02 CST
- **Model:** ran as Opus 5.5 (plan lists Opus 5.5)
- **Nick (in session):** picked DeepSeek v4.1 flash after the side-by-side (owner question 5, ADR-0033). Ran `suno install` live twice from the phase worktree, at 06:20 CST and, after the walk-through fix, at 10:26 CST, plus no-op re-runs. Ran a full song session (pick-up to pack) and the no-style check. Verdict on the session: "The work the system provided was pretty excellent." Feedback that became ADR-0034: the Lyric Writer "just took phase one and ran with it before I was in agreement"; it should "seek agreement from me before we push from phase 1 to 3 to 4" and let him "walk backwards through the process". No-style check: "I did the no style check and it passed." He gave no verdict on a Suno generation in this phase.
- Built:
  - `config/suno/lyric-writer-prompt.md`, the staged session: Stage 0 pick-up, 1 brief, 2 pitches, 3 a self-scored lyric with Suno tags, 4 rewrites, 5 song pack. Since ADR-0034 it runs one stage per reply and moves on only on explicit approval, with a status line first, a "Next:" gate line last, versioned briefs and drafts, and a step back to any stage.
  - Style Writer's "Vocal phrasing" bullet.
  - Two-model `suno.py`: `ModelSpec`, `STYLE` and `LYRIC`; per-ID plans, status and dispatch. The snapshot key `lyric_model`; a 07b snapshot without it means "did not exist", so undo deletes the Lyric Writer.
  - `cli.py`: `suno install|remove|status` for both models; install needs both bases in the model list.
  - Pack linter `tests/helpers/suno_pack.py`: `lint_pack`, `lint_brief`, `lint_draft` and `lint_gate`, plus a CLI.
  - Testbed test for the same-chat switch, with a control and the 07b-snapshot upgrade and undo.
  - `docs/OWH_SUNO-SONGWRITING-MANUAL.md`, a plain-language manual for non-technical users, at Nick's request.
- Findings (§11):
  - In the UI follow-up shape, the Lyric Writer gets no audio, tools, `<source>`, `<attached_files>` or file name. The plain-DeepSeek control did get `<source` and the file name.
  - Suno publishes no official tag list or limits (sources in §11.2).
  - Side-by-side, see owner question 5.
  - Live, 14 Lyric Writer turns with 0 audio tokens, $0.0373. The pack passes the linter.
  - The first live session ran ahead of Nick (§11.4), which led to ADR-0034. After the fix, an 8-turn scripted check passed (§11.5), and the live no-style reply was as specified (§11.6).
- Live (v0.13.5, container not restarted):
  - Backup `~/.local/share/open-webui-backups/webui.db.20261202-2325.pre-lyrics.bak` (0600, integrity ok).
  - Install 2026-12-03 06:20 CST (snapshot `20261203T122052.671489Z.json`: Lyric Writer created, Style Writer updated); the re-run was a no-op.
  - Gated-prompt update 10:26 CST: verified read-only, the stored prompt has "How the session moves".
- Acceptance:
  - Lyric Writer in the picker; same-chat switch with no audio, verified on the testbed and live (0 audio tokens).
  - Staged session with a linter-clean pack (live).
  - The no-style chat asks for a Style (live, 10:56 CST).
  - Install re-runs change nothing.
  - `suno remove` and `remove` restore the rows byte-for-byte, including from a 07b snapshot (testbed).
  - Backup 0600; spend under the cap.
  - Docs state what leaves the laptop.
- Deviations:
  1. The side-by-side called OpenRouter directly with the repo prompt and an invented session, not through the testbed. It measures the same thing at lower cost.
  2. The walk-through change (ADR-0034) was added after the live session, at Nick's request.
  3. The pack linter tolerates a 3 % gap between stated and real counts. The model's counts are close but rarely exact (live: 2,760 stated vs 2,754).
  4. Nick ran the live commands from the worktree (`uv run --project …`), because the launcher points at the main checkout.
  5. A non-technical manual was added at Nick's request.
- Spend:
  - Side-by-side $0.3401, gate checks $0.0243.
  - Live $0.1801: Style Writer analysis $0.1422, Lyric Writer $0.0373 in the song chat, no-style check $0.0006.
  - Total ≈ **$0.54** of the $1.00 cap.
- Tests: `make check` green: 281 passed, 4 skipped, coverage 96.25 %, ruff, ruff format, shellcheck, gitleaks no leaks. Testbed: `tests/integration/test_suno_testbed.py` passed in 290 s (v0.13.5); testbed removed.
- Docs:
  - Findings §11.1–11.6; spec amendment v7; ADR-0032 and ADR-0033 results, new ADR-0034.
  - User guide "Suno lyrics in the same chat", which links the new manual; the manual itself.
  - README, architecture, SECURITY, threat model T16, CHANGELOG.
  - OSMods `Open WebUI.md` and `OSMODs README.md`; vault note; CR note set to done.
- Follow-ups:
  - **Nick:** quote a Suno generation verdict later if wanted. None was given in this phase.
  - The walk-through is a prompt rule, not enforced by code. If DeepSeek runs ahead again, say "back to <stage>". A later phase could test other base models against `lint_gate`.
  - After any Open WebUI upgrade, run `suno status` and repeat the same-chat check: the no-transcript result depends on v0.13.5's capability handling.
  - Re-check Suno's limits now and then (§11.2).
