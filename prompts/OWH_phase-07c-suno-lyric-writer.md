# OWH Phase 07c: Suno Lyric Writer (original lyrics and Suno meta tags that fit the established style)

**Model:** Opus 5.5 (`/model opus`) · **Depends on:** 07b · **Branch:** `phase-07c-suno-lyric-writer` · **Worktree:** `../OpenWebUI-phase-07c` · **Gate:** owner

**Nick must be present.** He types the admin e-mail and password at hidden prompts in a separate terminal window (the CLI refuses without a terminal, ADR-0020). He reads the base-model side-by-side and picks (ADR-0033), runs a real lyric session in the UI, and judges the result in Suno. Never run this phase in hands-off mode.

This is a post-1.0.0 change to the live Open WebUI, like 07a and 07b. It is authorised to change the live instance, but only after a consistent DB backup and a rehearsal on the testbed. **Spend cap for this phase: $1.00 on the OWH key** (side-by-side, testbed real calls and the live session). Stop and ask before going over it.

## Context
Phase 07b built **Suno Style Writer**: Nick attaches an MP3, Gemini 4 Carbon listens to it through the `owh_suno_audio` filter, and he gets an **Analysis**, a Suno **Style** block and an **Exclude styles** block. Nick tested it live and in Suno: "It worked perfectly. It was original music." He now wants the next stage of the same workflow. In the **same chat**, he switches the picker to a second workspace model, **Suno Lyric Writer**. It reads the Analysis and blocks from the history and takes him through a staged songwriting session: pick-up, brief, pitches, a scored first lyric, rewrite rounds, and a copy-ready song pack of Lyrics, Style and Exclude styles. He ran this by hand in Open WebUI the night before (CR Appendix A) and it worked very well. This phase turns that session into a repeatable, installable and tested workspace model. It adds no new filter and makes no change to Open WebUI's pipeline (ADR-0032).

## Read first
`CLAUDE.md`, `prompts/OWH_shared-instructions.md`, spec §3 (all Amendments, especially v6 §3.10, S4 and the security baseline), **ADR-0029, ADR-0030, ADR-0031, ADR-0032, ADR-0033**, ADR-0004, ADR-0015, ADR-0018, ADR-0019, ADR-0020, ADR-0027/0028, `docs/OWH_FINDINGS.md` §9 and **§10** (pipeline order §10.2, costs §10.7, Suno limits §10.6), `docs/OWH_THREAT-MODEL.md` (T15), `docs/OWH_USER-GUIDE.md` ("Suno style prompts from an MP3"), `prompts/OWH_phase-07b-suno-style-writer.md`, the 07b Phase Log entry, `src/owh_openrouter/suno.py`, the `suno` part of `src/owh_openrouter/cli.py` (`load_suno_sources` … `suno_status`), `snapshot.py`, `websearch.py`, `config/suno/system-prompt.md`, `config/web-search-exclude.txt`, `functions/owh_suno_audio.py`, `tests/test_suno.py`, `tests/test_suno_cmd.py`, `tests/fakes/server.py`, `tests/integration/test_suno_testbed.py`, `scripts/owh-testbed.sh`.

**Nick's change request (vault, not in the repo):** `/home/nick/Documents/02 Projects/OWH CR 07c Suno Lyric Writer.md`. Read it in full, including **Appendix A**, the opening of his hand-run session. The repo is public (ADR-0024). **Never copy Appendix A, Nick's lyrics, answers or briefs, or any commercial lyrics into the repo.** The system prompt may borrow the *structure* (the stages, the six brief questions, the rubric idea) in its own words. Tests and examples use invented briefs and invented lyrics.

## Nick's request (verbatim intent, 2026-12-02 22:11 CST)
> I now want the **next stage of the same workflow**: once the style is set, a second assistant works with me over several back-and-forth turns to write **original lyrics plus Suno meta tags** (section tags, delivery cues) that fit that style and a creative **brief** I fill in. […] This phase turns that session into a repeatable, installable, tested workspace model.

Split into items (Nick's wording, condensed; the CR has the full text):
1. **Today:** Style Writer stops at Analysis + Style + Exclude styles, and for lyrics Nick re-explains everything in an ad-hoc chat. **Want:** a picker model "Suno Lyric Writer" that he switches to in the *same* chat. It reads the Analysis and the two blocks from the history and runs a staged session.
2. **Stage 0, pick-up:** it finds the latest Style, Exclude styles and Analysis in the conversation and says in one line what it is working from (genre, BPM, vocal type, structure). With none, it asks for a pasted Style or for Style Writer to be run first. It never invents a style from nothing.
3. **Stage 1, the brief:** a fill-in brief as one copyable code block, starting from the six questions of his session (who sings it, the one idea, the line that lands first, length and feel with reference tracks for his ears only, what it is not, the device). It adds only what the style or Suno needs (language, point of view, explicit or clean, and whether verses are rapped, spoken or sung, pre-filled from the Analysis). It accepts rough or partial answers and fills gaps with stated assumptions.
4. **Stage 2, pitches:** three short candidates (title, one-line idea, hook draft, structure sketch). He picks, merges or redirects.
5. **Stage 3, first full lyric:** written to the brief and the style. Line lengths and syllable targets come from the Analysis (for example 10–13 syllables for spoken or rapped verse lines and 6–7 for a sung hook, adjusted to the BPM). It uses Suno section tags and inline cues that suit the genre, and delivery or instrumental cues only where Suno honours them. It ends with a short **self-score** against a stated rubric, the **weakest lines flagged** with a reason each, and a statement that the scores are its own judgment, not measurements.
6. **Stage 4, iterate:** as many rounds as he wants. Each round shows what changed and why, keeps the brief, style and section plan consistent, and can go back a stage ("back to the brief", "new pitches").
7. **Stage 5, the song pack:** (1) **Lyrics** for Suno's lyrics field (tags + lyrics) with its character count; (2) **Style**, Style Writer's block revised only if the lyric needs it, with a one-line note of what changed; (3) **Exclude styles**, likewise; (4) a short Suno checklist: Custom mode, which field each block goes in, and "pick takes by ear: a written description of a take is a note, never a verdict".
8. **Style Writer:** add a "Vocal phrasing" bullet to its Analysis (words or syllables per bar, rhyme density and pattern, call-and-response, hook placement). Nothing else in Style Writer changes, and the audio filter is not touched.
9. **Installed like the rest of OWH:** `suno install` also installs and updates the Lyric Writer; `suno status` reports both models; `suno remove` and `remove` take both out. The same OWH marker, snapshot kind `suno`, idempotence, dry run, verification and exit codes as in 07b.

Answers given during planning (recorded 2026-12-02 22:27 CST):
1. **Base model:** "Sonnet if that's expected to be a measurable quality improvement" → the phase runs a side-by-side, and Nick picks (ADR-0033).
2. **Web search on the Lyric Writer:** off entirely (ADR-0032).
3. **Scope confirmed:** the Vocal phrasing bullet; no syllable counter (self-score only); a pack linter in the tests.
4. **Last night's chat in the live DB:** the phase agent may read it **read-only** (`mode=ro`) to learn the flow (stages, how the model responded to his answers, how it formatted tags). Nothing from it is committed or quoted in the repo.

## Decisions already made
- **ADR-0032** ([`docs/OWH_DECISIONS.md`](../docs/OWH_DECISIONS.md)): two models, one chat. A second workspace model `owh-suno-lyric-writer` ("Suno Lyric Writer"), **no filter**, managed by `owh-openrouter suno` with the same marker and snapshot kind. Original lyrics only. Capabilities: `builtin_tools`, `file_context`, `web_search`, `file_upload`, `image_generation` and `code_interpreter` all **off**, and `defaultFeatureIds: []`. Style Writer gets the Vocal phrasing bullet. No syllable-counting tool. A pure pack linter is used by the tests.
- **ADR-0033:** the base model is `OR.anthropic/claude-sonnet-5.5` **if** a side-by-side on the same invented brief shows a measurable quality improvement over `OR.deepseek/deepseek-v4.1-flash-1017` (or the model the hand-run session actually ran on). Otherwise the cheaper model is used. Nick reads both and confirms.
- ADR-0029/0030 still apply: the filter stays attached only to Style Writer, never global, behaviour unchanged. Lyric sessions follow the account privacy default (ADR-0019), with no per-model `provider` routing.
- ADR-0004: admin API only, no direct DB writes. ADR-0018: costs are measured and documented, not capped in code.

## Goal
In the live Open WebUI, after Suno Style Writer has analysed an MP3, Nick switches the same chat to **Suno Lyric Writer**. It states the style it is working from without asking him to repeat it and without the audio being sent again. It then walks him through brief → pitches → scored lyric → rewrites → song pack. The pack's Lyrics, Style and Exclude styles blocks fit Suno's fields and contain no artist, band, song or album names. `suno install|remove|status` handle both models idempotently, with snapshot and undo, and the global `remove` still undoes all of OWH.

## What exists (verified 2026-12-02 22:27 CST; re-check before relying on it)
- **`src/owh_openrouter/suno.py`** handles **one function plus one model**. The model constants are `MODEL_ID`, `MODEL_NAME`, `MODEL_DESCRIPTION`, `BASE_MODEL` (= `OR.google/gemini-4-carbon`) and `CAPABILITIES`. Then come `model_form(system_prompt)`, `model_differs`, `plan_install(fn, valves, model, content, prompt)`, `plan_remove(fn, valves, model, before)` (it handles the model before the function), `form_of_model` and `status_report(fn, valves, model, listed, content, prompt, excluded)`. The marker is `meta.owh = {"managed": true, "sha256": digest(base, name, meta, params)}`. A same-ID object without the marker raises `Foreign` on install and is "left alone" on remove.
- **`cli.py`:** `SUNO_FUNCTION` and `SUNO_PROMPT` (`config/suno/system-prompt.md`); `load_suno_sources() -> (content, prompt)`; `read_suno_state(ui) -> (fn, valves, model, listed)`; `run_suno_plan` dispatches on `obj.startswith("function")`, and every other step is assumed to be **the** model, using `suno.MODEL_ID` and `p.model_form`. `cmd_suno` checks the exclusion list and that `BASE_MODEL` is listed. It saves a snapshot `{"kind": "suno", "before": {"function", "valves", "model"}}`, runs the plan, re-reads and verifies through `status_report` (exit 5 `PartialFailure` on a mismatch). `restore_suno` uses the **earliest** suno snapshot's `before`. `cmd_remove` calls `restore_suno` first, then web search, then the connection.
- **`snapshot.py`:** `load()` requires `before.function` and `before.model` for kind `suno`. **The live state dir holds two suno snapshots** (`~/.local/state/owh/snapshots/20261203T030958.248817Z.json`: before = nothing existed; `20261203T033340.200656Z.json`: before = filter 1.0.0). They have no Lyric Writer key. A missing key must mean "did not exist", so `remove` deletes the OWH-made Lyric Writer and those snapshots stay valid.
- **`config/web-search-exclude.txt`** already has `owh-suno-*`, so `owh-suno-lyric-writer` matches. `websearch.py`: an excluded model is never edited. A model whose own `meta.defaultFeatureIds` is set (even `[]`) does not inherit the global default (findings §9.4).
- **Pipeline facts for the same-chat switch (findings §10.2, live v0.13.5, re-read 2026-12-02 22:25 CST):**
  - A saved chat's messages are reloaded from the DB on each request, so the new model sees Style Writer's earlier answers as text. The earlier user message keeps its `files` as metadata.
  - `utils/middleware.py` ~l. 2142: `use_builtin_tools` is true unless the model's `capabilities.builtin_tools` is false. With builtin tools on, `add_file_context` prefixes earlier user messages with `<attached_files>` naming the MP3, and file tools could fetch its **Whisper lyrics transcript** (commercial lyrics).
  - ~l. 2511: `files = form_data.pop('files')`. In the UI follow-up shape, the request's `files` still list **every** file of the chat (§10.7), including the earlier MP3. With `capabilities.file_context` on (the default), `chat_completion_files_handler` would then RAG-inject transcript excerpts into the Lyric Writer's prompt. **So the Lyric Writer must set both `builtin_tools: false` and `file_context: false`** (ADR-0032), and the testbed must prove that no transcript, `<source` or `<attached_files>` reaches it.
  - ~l. 2454–2463: the `web_search` feature only runs as forced RAG when `params.function_calling == "legacy"`. Otherwise it runs as a built-in tool. With builtin tools off, the toggle would do nothing, which is why web search is off entirely (ADR-0032).
- **Allowlist** (`config/openrouter-models.txt`, 12 IDs) already has `anthropic/claude-sonnet-5.5` ($2.00/$10.00 per M) and `deepseek/deepseek-v4.1-flash-1017` ($0.038/$0.50, a dated snapshot; findings §7). No `apply` change is expected.
- **Style Writer's prompt** (`config/suno/system-prompt.md`) lists the Analysis bullets: genre, era, tempo and meter, key, energy, instrumentation, vocals, production and song structure. It has no vocal-phrasing bullet yet. Editing it changes the model's `params.system`, so `suno install` will show one "update" step for Style Writer live.
- **Suno facts known so far (§10.6):** Suno publishes no official field limits. A third-party page says the lyrics field holds 5,000 characters in v5.5. Section tags and cues are not documented here yet.
- **Testbed:** `tests/integration/test_suno_testbed.py` (fake OpenRouter, `OWH_TESTBED=1`) already uploads a tone, runs Style Writer chats in the UI's request shapes and checks row-level undo byte for byte. The fake logs `input_audio` parts without base64.

## Tasks
1. **Pre-check (read-only).** `owh-openrouter status`, `suno status`, `web-search status`, the live image tag (expect v0.13.5; if it changed, re-verify §10.2 before going on). Check the live `model` table (`mode=ro`): stop if `owh-suno-lyric-writer` exists and was not made by OWH. With Nick's permission (given at planning), read the hand-run lyric chat read-only to learn its flow and **which model it ran on** (the 07b agent saw a chat titled "I am using Suno to craft original AI music…" on `OR.deepseek/deepseek-v4.1-flash-1017`). Write down only structural observations, never his text.
2. **Suno research** (web, read-only; never fabricate, shared instructions). Check against current sources and cite them with dates in findings §11:
   - which section tags current Suno versions honour (`[Intro]`, `[Verse]`, `[Pre-Chorus]`, `[Chorus]`, `[Bridge]`, `[Outro]`, `[Hook]`, `[Break]`, `[Instrumental]`, `[End]`, …);
   - which inline delivery or instrumental cues work (`[Spoken]`, `[Rap]`, `[Whispered]`, `[Guitar Solo]`, parenthesised backing vocals, …);
   - whether bracketed text is ever sung aloud;
   - the lyrics-field limit;
   - a sensible lyric length for 2:30–3:30.

   **Defaults if nothing official is found:** lyrics hard cap **3,000 characters**, aim 1,200–2,500 for 2:30–3:30. Only the common section tags above. Cues only in square brackets on their own line; backing vocals in parentheses. Say in the guide that these are conservative, unofficial defaults.
3. **Pack linter** (test helper, pure Python, no network): `tests/helpers/suno_pack.py` (or `tests/suno_pack_lint.py`; make sure pytest collects only the tests). From a model reply it extracts the Lyrics, Style and Exclude styles code blocks and the stated counts, then checks:
   - section and cue tags against an allowed list from Task 2;
   - every stated count against the real `len()`;
   - the limits (Lyrics per Task 2, Style ≤ 1000, Exclude ≤ 1000);
   - no banned names (artist, band, song or album names given by the test brief) in any block;
   - no Markdown inside the Lyrics block;
   - the presence of the Stage 1 brief block and of the Stage 3 self-score with flagged lines and the "own judgment" note.

   Unit-test it with invented replies, good and bad.
4. **Lyric Writer system prompt** `config/suno/lyric-writer-prompt.md`, in Nick's register (short, direct, no preamble). Default content to refine and test:
   - **Role:** an experienced songwriter and Suno lyric editor who writes **original** lyrics to a brief and to the established style.
   - **Stage 0:** find the latest Style, Exclude styles and Analysis blocks in the conversation (written by Style Writer or pasted). Open with one line: genre, BPM, vocal type and delivery, structure, vocal phrasing. With none: ask Nick to paste a Style or run Suno Style Writer first, then stop. Never invent a style.
   - **Stage 1:** the brief as **one** fenced code block, suggested file name `song-NN-brief.md`. The six questions in the prompt's own words, plus language, point of view, explicit or clean, and rapped/spoken/sung verses pre-filled from the Analysis. Accept partial answers. List assumptions for gaps.
   - **Stage 2:** three pitches (title, one-line idea, hook draft, structure sketch with sections and rough bars).
   - **Stage 3:** the full lyric in one code block, with tags from Task 2. Syllable targets per section derived from BPM and delivery (state them). Then a **rubric** with 3–5 named criteria and 0–100 scores, for example scansion against the targets, internal rhyme and assonance, hook strength, imagery and the device's payoff, and brief fit. Flag the 3–5 weakest lines with a reason each. Add the sentence "These scores are my own judgment, not measurements."
   - **Stage 4:** each round gives the changed lines (before → after), a reason each, and the updated full lyric. It keeps the brief, style and section plan unless asked, and honours "back to the brief" and "new pitches".
   - **Stage 5, the pack:** Lyrics block + `Lyrics: N characters`; Style block (Style Writer's unchanged, or revised with a one-line "changed: …" note); Exclude styles block (likewise); counts line; the Suno checklist. It handles both orders: style first (normal) or lyric first (no style yet: ask for one before the pack, or write one from the brief and say so).
   - **Rules:**
     - Original lyrics only. Never reuse, quote or paraphrase the reference track's lyrics or any existing song.
     - Never name artists, bands, songs, albums or labels in the Lyrics, Style or Exclude styles blocks. Reference tracks in the brief are for Nick's ears only.
     - It may mention Suno only as the target tool.
     - No web lookups (web search is off). It never claims to have listened to audio: it works from the text in the chat.
5. **Style Writer: the Vocal phrasing bullet.** In `config/suno/system-prompt.md`, add one Analysis bullet, "Vocal phrasing" (words or syllables per bar, rhyme density and pattern, call-and-response, hook placement and length), after the Vocals bullet. Change nothing else. Re-test on the testbed fake that the prompt reaches the model, and live with one of Nick's MP3s (Task 10) that Style Writer still analyses from the audio.
6. **Extend `suno.py` to two models** (backward compatible):
   - Define a small `ModelSpec` (id, name, description, base, capabilities, filterIds, prompt path key) with two entries: `STYLE` (unchanged values, so Style Writer's hash moves only because of the Task 5 prompt edit) and `LYRIC`.
   - `LYRIC` is `owh-suno-lyric-writer`, "Suno Lyric Writer", with a one-line description. Its base is per ADR-0033, defined in one constant. `filterIds: []`; capabilities all false (`file_upload`, `file_context`, `builtin_tools`, `web_search`, `image_generation`, `code_interpreter`); `defaultFeatureIds: []`.
   - `model_form(spec, prompt)`; `plan_install(fn, valves, models: dict[id, row|None], content, prompts)`; `plan_remove(fn, valves, models, before)`, where `before["lyric_model"]` is **missing in old snapshots and means "did not exist"**. Both models are handled before the function on remove. `status_report` covers both: present, managed, base, filter (Style only), capabilities, listed, excluded and matches-repo.
   - Keep the `Foreign` rule per object: a foreign same-ID Lyric Writer refuses the install and is left alone on remove.
   - Snapshot `before` becomes `{"function", "valves", "model", "lyric_model"}`. `snapshot.load` accepts a suno snapshot without `lyric_model`.
7. **`cli.py`:**
   - `load_suno_sources` also reads `SUNO_LYRIC_PROMPT`, and `read_suno_state` reads both models.
   - `run_suno_plan` dispatches model steps by **model ID**, not "the" model. Each step names its model, and the plan keeps one form per model.
   - `cmd_suno install` requires both base models in the live list (otherwise "run `apply` first") and both IDs on the exclusion list.
   - `suno status` text and `--json` show both models. The final hint mentions both models.
   - `--dry-run` shows the plan for both models. Exit codes are as in 07b.
8. **Fake server** (`tests/fakes/server.py`): only what the new flows need, for example a chat completion for a model with no filter, logged the same way. Never log the base64 audio.
9. **Rehearsal on the testbed** (v0.13.5, fake OpenRouter; extend `tests/integration/test_suno_testbed.py` or add `test_suno_lyrics_testbed.py`):
   - `apply` → `suno install` (function, Style Writer, Lyric Writer) → no-op re-run (DB identical) → `suno status --json` clean.
   - Upload the generated tone and run a Style Writer chat. Then, **in the same chat, a Lyric Writer turn in the UI's follow-up shape** (`user_message` without `files`; the request's `files` still listing the MP3; `model` switched). Assert that the fake got:
     - the Lyric Writer's system prompt;
     - Style Writer's earlier assistant text in the history;
     - **no** `input_audio` part;
     - **no** transcript text, `<source` or `<attached_files>`;
     - no tools.
   - `suno remove` → `function` and `model` rows and all `config` rows byte for byte as before install → `install` → global `remove` back to pristine.
   - **Old-snapshot compatibility:** install 07b's one-model state with a 07b-style snapshot (no `lyric_model`), then run the new `install` and `remove`. The result is pristine.
10. **Side-by-side, then live.**
    - **Side-by-side (ADR-0033), on the testbed with the real key:** one invented brief, written from an invented Style and Analysis that you write yourself (no real songs), through Stage 3 on both candidate base models with the same system prompt. Run the pack linter on both. Record cost, latency and the linter results. Show Nick both lyrics and the self-scores side by side, and ask him which reads better. **Default if Nick has no preference:** Sonnet 5.5 if its lyric passes the linter and the cheaper one does not, or if Nick judges it clearly better; otherwise the cheaper model. Record the choice in ADR-0033's Consequences.
    - **Live:**
      1. Make a consistent DB backup through SQLite's backup API to `~/.local/share/open-webui-backups/webui.db.<stamp>.pre-lyrics.bak` (0600, integrity check).
      2. Run `apply --dry-run`, which should show no change, then `suno install --dry-run`. Expect: Style Writer updated (prompt) and Lyric Writer created.
      3. Run `suno install`, a no-op re-run, `suno status` and `web-search status` (both Suno models off and excluded). Nick types the credentials in a separate terminal.
    - **With Nick in the UI:**
      1. A new chat on Style Writer with one of his MP3s. The Analysis now has Vocal phrasing.
      2. Switch to Lyric Writer: Stage 0 line, brief block, his rough answers, pitches, lyric with self-score, at least two rewrite rounds, the pack.
      3. A fresh chat on Lyric Writer with no style: it asks for one.

      Read every turn's usage from `chat_message.usage` (read-only). The Lyric Writer turns must show 0 audio tokens. Record per-turn and per-session cost. Run the pack linter on the live pack: copy the reply into a scratchpad file, **never into the repo**. Ask Nick to generate in Suno from the pack and quote his verdict.
11. **Docs:**
    - Findings §11: the same-chat switch evidence; Suno tags and limits with sources and dates; the side-by-side; cost per turn and session.
    - Spec amendment v7: Lyric Writer; capability rules; content rules.
    - User guide: a new "Suno lyrics in the same chat" section (how to switch, the stages, what to say to go back a stage, what it costs per session, what leaves the laptop, limits, troubleshooting, undo, where to tune `config/suno/lyric-writer-prompt.md`). Also the Vocal phrasing note in the Style Writer section.
    - README command table and privacy note; `docs/OWH_ARCHITECTURE.md` (two models, snapshot `lyric_model`); threat model (extend T15 or add T16: reference lyrics transcript kept out of the Lyric Writer by its capabilities); SECURITY.
    - ADR-0032 and ADR-0033 Consequences with what was measured.

## Out of scope
- Generating music, any Suno API or website automation, and audio output.
- Stems, beat maps and word timing.
- Changing the audio filter's code or attaching it to the Lyric Writer.
- A syllable-counting Tool or CLI check (ADR-0032; a possible later phase).
- Storing briefs or songs in Open WebUI Notes or files.
- Web search on the Lyric Writer (ADR-0032).
- Global Open WebUI changes: STT, RAG, content extraction, the global model default, task models and the web-search default.
- Per-model `provider` routing (ADR-0030) and direct DB writes.
- Committing Nick's session, briefs or lyrics, any commercial lyrics, or audio files.

## Tests
- **Unit:**
  - `ModelSpec` forms for both models (Lyric Writer capabilities all false, no filter, `defaultFeatureIds: []`).
  - `plan_install` for a fresh install, a no-op, and an update of one model only.
  - From 07b's one-model state: creates only the Lyric Writer, plus Style Writer's prompt update.
  - A foreign Lyric Writer refused; `plan_remove` with old snapshots (no `lyric_model` key), new snapshots, and a foreign Lyric Writer left alone; both models removed before the function.
  - `status_report` for both models; snapshot `load` with and without `lyric_model`.
  - CLI parsing, dry-run output and exit codes; `owh-suno-lyric-writer` matched by the exclusion list.
  - The pack linter (Task 3), with good and bad invented replies.
  - A prompt-file test: both prompt files are non-empty. The Lyric Writer prompt names the stages, the "own judgment" sentence, the no-names rule and the no-style fallback. The Style Writer prompt has the Vocal phrasing bullet.
- **Fake-server tests** for `suno install/remove/status` with two models and the global `remove`.
- **Testbed:** Task 9 in `make test-testbed` (`OWH_TESTBED=1`). The real side-by-side calls are manual and not in the suite.
- `make check` green (coverage gate 90 %).

## Acceptance criteria
- **Suno Lyric Writer** is in the live picker. In a chat where Style Writer has just analysed one of Nick's MP3s, switching to Lyric Writer gives a Stage 0 line stating genre, BPM, vocals and structure, without asking him to repeat them. The Lyric Writer turns show **0 audio tokens** in `chat_message.usage`.
- It gives the brief as one copyable block. From rough answers it gives three pitches, then a full lyric with section tags and cues that suit the style, a self-score with the weakest lines flagged, and the "own judgment" note.
- At least two rewrite rounds keep the brief, structure and style consistent and show what changed.
- The pack has Lyrics, Style and Exclude styles blocks whose stated counts are true and within the limits, with no artist, band, song or album names (pack linter passes on the live pack). The Style matches Style Writer's unless a change is explained.
- A chat with no style gets asked for one, not an invented one.
- The testbed shows no transcript, `<source`, `<attached_files>` or `input_audio` reaching the Lyric Writer after an MP3 was attached earlier in the same chat.
- `suno install` creates both models, and a re-run changes nothing (live and testbed). `suno status` reports both. `suno remove` and `remove` restore the prior rows exactly, including from a 07b-era snapshot (testbed).
- Style Writer still analyses from the audio and now includes Vocal phrasing.
- Nick generates a song in Suno from the pack, and his verdict is quoted in the Phase Log.
- The cost of a typical session is measured and in the user guide. The DB backup exists (0600). Phase spend ≤ $1.00.

## Phase-specific docs
`docs/OWH_FINDINGS.md` §11, spec amendment v7, ADR-0032/0033 Consequences, README, user guide, architecture, SECURITY, threat model, CHANGELOG `[Unreleased]`. OSMods `Open WebUI.md` ("Suno Lyric Writer (OWH, <TS>)": what, why, model ID, how to undo, the backup path) and `OSMODs README.md` (at a glance, section, "Where things live", "Last updated"). Vault note, plus a log line in the CR note `/home/nick/Documents/02 Projects/OWH CR 07c Suno Lyric Writer.md` (set `status: done`).

Then the standard close-out checklist.
