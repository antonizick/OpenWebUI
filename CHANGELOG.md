# Changelog

All notable changes are recorded here. Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Release headings carry a timestamp (`YYYY-MM-DD HH:MM TZ`).

## [Unreleased]

### Added
- 2026-12-02 23:27 CST: Phase 07c, **Suno Lyric Writer** (ADR-0032, ADR-0033): after Suno Style Writer, switch the same chat to `owh-suno-lyric-writer` for a staged session (Stage 0 pick-up of the style, a fill-in brief, three pitches, a self-scored original lyric with Suno section tags and cues, rewrite rounds, a song pack of Lyrics, Style and Exclude styles). Base `OR.deepseek/deepseek-v4.1-flash-1017`, Nick's pick after a side-by-side with Sonnet 5.5; prompt `config/suno/lyric-writer-prompt.md`; no filter and every capability off, so no audio, Whisper transcript or tool reaches it. `suno install|remove|status` manage both models (snapshot key `lyric_model`; 07b snapshots stay valid). Pack linter `tests/helpers/suno_pack.py`. DB backup `webui.db.20261202-2325.pre-lyrics.bak`. Findings §11; spec amendment v7; threat model T16; user guide "Suno lyrics in the same chat".
- 2026-12-02 21:38 CST: Phase 07b, **Suno Style Writer** (ADR-0029, ADR-0030): attach an MP3 and `google/gemini-4-carbon` listens to it and writes a Suno Style and Exclude styles phrase. New `owh-openrouter suno install|remove|status [--dry-run] [--exclude FILE]` installs the audio-passthrough Filter Function `functions/owh_suno_audio.py` (sends attached audio as `input_audio`, keeps the Whisper transcript out; active, not global) and the workspace model `owh-suno-style-writer` (prompt `config/suno/system-prompt.md`), both OWH-marked, with a `suno` snapshot, verification and undo. `google/gemini-4-carbon` on the allowlist; `owh-suno-*` on the web-search exclusion list. Live since 2026-12-02 21:10 CST (filter 1.0.1 since 21:33); DB backup `webui.db.20261202-2103.pre-suno.bak`. Testbed rehearsal `tests/integration/test_suno_testbed.py`; findings §10; spec amendment v6; threat model T15; user guide "Suno style prompts from an MP3".
- 2026-12-02 14:52 CST: Phase 07a, web search on by default (ADR-0027, ADR-0028): `owh-openrouter web-search on|off|status [--dry-run] [--exclude FILE]` sets Open WebUI's global model default so every non-image model starts new chats with Web Search on, fixes models whose own setting blocks it, snapshots first (`kind: "web_search"`), verifies, and undoes with `off`; `remove` also undoes it. `config/web-search-exclude.txt` lists the image models (never edited). Applied live 2026-12-02 14:43 CST: 14 models on, 5 image models off, one setting changed. DB backup `webui.db.20261202-1427.pre-websearch.bak`. Testbed rehearsal `tests/integration/test_web_search_testbed.py`; findings §9 (Open WebUI 0.13.5); spec amendment v5; user guide "Web search by default".

### Changed
- 2026-12-03 10:03 CST: Suno Lyric Writer walks one stage per reply and moves on only on explicit approval ("go"), with a status line, a "Next:" gate line and stepping back to any stage ("back to the brief", "use draft v2"). Nick's feedback after the live session (ADR-0034, findings §11.5). Pack linter gains `lint_gate()`.
- 2026-12-02 23:27 CST: Suno Style Writer's Analysis gains a "Vocal phrasing" bullet (syllables per bar, rhyme pattern, call-and-response, hook placement); nothing else in it or the filter changes. `suno status` (text and `--json`) now reports both models: `models` keyed by ID replaces `model` in the JSON.
- 2026-12-02 21:38 CST: `remove` now undoes the Suno model and filter first, then the web-search default, then the connection (it used to restore the connection before web search).
- 2026-12-02 21:38 CST: `openai/gpt-5-image-mini` removed from the allowlist: OpenRouter no longer lists it, and `apply` refused the whole list (ADR-0031). 12 IDs.
- 2026-12-02 21:38 CST: user guide: the claim that `OR.google/gemini-4-hydrogen` "takes audio" in chat is corrected; Open WebUI sends attached audio to no model, only a local transcript (findings §10.1).
- 2026-12-02 14:52 CST: `scripts/owh-testbed.sh` runs the live container's image (now v0.13.5) unless `OWH_TESTBED_IMAGE` says otherwise; it still never pulls. The whole testbed suite passes on v0.13.5.
- 2026-12-02 14:52 CST: `remove` restores the web-search default too; `remove --snapshot` refuses a web-search snapshot.
- 2026-11-16 15:18 CST: free, private local image generation (ADR-0026): Open WebUI's Images set to ComfyUI with RealVisXL 5 Lightning, run on P11's installed ComfyUI and started on demand by user units on `127.0.0.1:8189` (stops after 10 idle minutes; shares P11's GPU lock); picker model `Local Image (RealVisXL)`; `scripts/local-images/owh-local-images.sh install|uninstall|status`, the units and workflow in `config/local-images/`; user guide "Make images locally".
- 2026-11-14 06:04 CST: four image-generation models in the allowlist (`google/gemini-3.1-flash-lite-image`, `google/gemini-3.1-flash-image`, `openai/gpt-5-image-mini`, `openai/gpt-5-image`; ADR-0025); user guide: "Make images" and the four models in the cheat sheet. Measured cost of one Lite picture: $0.0336.
- 2026-11-13 18:21 CST: user guide: model cheat sheet (local Ollama and OpenRouter models: strengths, weaknesses, prices, free ones highlighted).


### Fixed
- 2026-12-02 21:38 CST: Suno filter 1.0.1: a follow-up message in the UI no longer re-sends the song attached earlier in the chat (the follow-up's `user_message` has no `files` key; 1.0.0 then fell back to the chat's file list). Found in the live test; the follow-up cost $0.11 instead of about $0.05.
- 2026-11-16 17:24 CST: `Local Image (RealVisXL)` failed on its first real chat with "request (5976 tokens) exceeds the available context size (4096 tokens)": the model now sets `num_ctx` 8192, and the installer updates an existing model in place (ADR-0026).

## [1.0.0] - 2026-11-13 17:28 CST

### Added
- Phase 07: licence MIT and repo made public on Nick's confirmation (ADR-0024, owner question 4 answered); host addresses and admin e-mail removed from the current docs; final `docs/OWH_USER-GUIDE.md` (daily use, add or remove a model, spend, troubleshooting, full undo), `docs/OWH_FINAL-REPORT.md` (Definition of done with evidence, spend, residual risks, generated timeline), README and SECURITY final, plan Definition of done ticked.
- Phase 06: `docs/OWH_THREAT-MODEL.md` (assets, key stores, threats, S6 options); `docs/OWH_FINDINGS.md` §8 (secret sweep, upgrade survival, offline timings, 402 behaviour, exposure facts); testbed test `tests/integration/test_hardening.py` (recreate with `open-webui-upgrade`'s own recipe, dead-upstream timings, local chat offline, 402 pass-through); `set-key`/`status` warn when the key expires within 30 days (`status --json`: `openrouter_key.warning`); ADR-0021…0023; spec Amendments v4; dev licence audit in THIRD_PARTY_NOTICES.
- Phase 00: specification with amendments, ADR log, implementation plan, shared instructions, phase prompts, `/phase` and `/phase-add` commands, `CLAUDE.md`.
- Phase 01: README, LICENSE, NOTICE, THIRD_PARTY_NOTICES, SECURITY, CONTRIBUTING, CODE_OF_CONDUCT, ignore files, `.editorconfig`, gitleaks config, pre-commit hook (`scripts/git-hooks/pre-commit` and pre-commit framework), GitHub CI/templates/Dependabot, `docs/OWH_ARCHITECTURE.md`.
- Phase 02: `owh-openrouter` scaffold (uv project, argparse CLI with `set-key`, `models`, `apply`, `status`, `remove` stubs), implemented `paths`, `secrets` (redaction, 0600 key file) and `allowlist`, fake Open WebUI and OpenRouter test servers, `Makefile` (`check`, `test`, `lint`, `install`, `uninstall`), CI jobs for pytest, ruff and shellcheck, Dependabot for uv, empty `config/openrouter-models.txt`.
- Phase 03: `scripts/owh-testbed.sh` (throwaway Open WebUI v0.13.3 testbed: `up`, `down`, `status`, `reset`, `token`; host network bound to `127.0.0.1:18080`), `docs/OWH_FINDINGS.md` (verified Open WebUI connection/task APIs, persistence, offline behaviour, OpenRouter API facts, priced model shortlist), ADR-0011…0013, spec Amendments v2, real-endpoint table in `docs/OWH_ARCHITECTURE.md`.

- Phase 04: working `owh-openrouter`:
  - `set-key`: hidden prompt or `--from-file`, control characters rejected, format check, live check via `GET /api/v1/key`, atomic 0600 write, overwrite only with confirmation or `--force`.
  - `models`: live prices in $/M, unknown IDs flagged (exit 1), `--search` and `--json`.
  - `apply`: `--dry-run`, R1 placement, `prefix_id: "OR"`, `model_ids` = allowlist, local task model per ADR-0005, snapshot before the first write, verify after, no-op on re-run.
  - `status`: `--json` and `--no-login`.
  - `remove`: surgical restore from the earliest snapshot of the same Open WebUI, `--snapshot`, `--delete-key`.
  - Exit codes 0–5, action log `~/.local/state/owh/owh.log`, secret scrubbing, no redirects, loopback-only Open WebUI unless `--allow-remote`.
  - New modules `net`, `plan`, `errors`.
  - Testbed integration test (`make test-testbed`), coverage gate 90 % (`pytest-cov`), `docs/OWH_USER-GUIDE.md` draft, ADR-0015…0017.

- Phase 05: OpenRouter live on the real Open WebUI (eight allowlisted `OR.` models next to the local ones, local task model `qwen3:4b-instruct`); launcher `~/.local/bin/owh-openrouter` installed; confirmed allowlist in `config/openrouter-models.txt`; real `/api/v1/key` fields in `docs/OWH_FINDINGS.md` §6a; ADR-0018…0020; spec Amendments v3; user guide with the steps as run.

### Changed
- Phase 06: `set-key` and `status` no longer show OpenRouter's `label` (a masked key preview) and now show `expires_at`. The fake OpenRouter gains `expires_at` and a `chat_status` failure switch. `owh-testbed.sh down` removes an empty `~/.local/state/owh/`. The stale testbed rehearsal snapshot is deleted. SECURITY (snapshots, rotation, network exposure), user guide (rotation steps, offline and out-of-credit behaviour), README and architecture are updated.
- Phase 05: hidden prompts refuse with exit 3 instead of a traceback (or an echoing fallback) when there is no terminal; `owh-testbed.sh` waits up to 300 s for a cold start and creates the admin on an existing container; owner questions 2 and 3 answered (no spend management in OWH; OpenRouter privacy allows logging/training providers); SECURITY, README and architecture updated.
- Phase 04: fakes aligned with the Phase 03 findings (full 19-field task config with 422 on a partial update, `null` on a missing `ENABLE_OPENAI_API`, OpenRouter error shape, public `/models`). `secrets.write_key` is now atomic (temp file and rename). The Phase 05 prompt now uses the real command syntax.
- Phase 03: ADR-0005 (local task model) Accepted; spec R9 corrected (Open WebUI always sends OpenRouter attribution headers); Phase 04 and 06 prompts and the shared instructions updated with the findings.
