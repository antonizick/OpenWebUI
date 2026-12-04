# OWH: Architecture

Short and kept in sync by every phase. Details of Open WebUI and OpenRouter behaviour are in `docs/OWH_FINDINGS.md` (Phase 03).

## Before OWH (until 2026-11-13 13:03 CST)
```
Browser ──> Open WebUI (container `open-webui`, host net, :8080)
              └──> Ollama 127.0.0.1:11434 (local models)
              └──> stored OpenAI connection api.openai.com/v1, empty key (dead leftover)
```

## Live (since 2026-11-13 13:03 CST, Phase 05)
```
Browser ──> Open WebUI (unchanged container, unit, toggle, OCC)
              ├──> Ollama 127.0.0.1:11434          local models, data stays on the laptop
              └──> OpenRouter https://openrouter.ai/api/v1   allowlisted models (`model_ids`), shown as "OR.<id>" (`prefix_id: "OR"`)
                     (connection stored in webui.db; replaces the dead OpenAI entry)
```
Background tasks (titles, tags, follow-ups, search queries) run on a local model (`TASK_MODEL_EXTERNAL`), so only the chat completion goes to OpenRouter (ADR-0005, Accepted in Phase 03). Because the allowlist is applied as `model_ids`, Open WebUI never fetches OpenRouter's model list, so the picker does not wait on OpenRouter when it is offline.

## Local images (since 2026-11-16 15:18 CST, ADR-0026)
```
Open WebUI ──(Images: ComfyUI engine)──> 127.0.0.1:8189 owh-comfyui-proxy.socket (user unit)
              └─ systemd-socket-proxyd, exits after 10 idle min ──> 127.0.0.1:8190 owh-comfyui.service
                   └─ P11's ComfyUI v0.43.0 + RealVisXL 5 Lightning (read-only), under P11's GPU flock
picker model `local-image-realvisxl` = qwen3:4b-instruct + system prompt + Image on by default
```
Files: `config/local-images/` (units, run script, ComfyUI workflow), `scripts/local-images/` (installer, two helpers run inside the container). Pictures land in `~/.local/share/owh-comfyui/out/`.

## Web search on by default (since 2026-12-02 14:43 CST, Phase 07a, ADR-0028)
```
Open WebUI config `models.default_metadata` = {"defaultFeatureIds": ["web_search"]}
  merged into every model on each /api/models (a model's own non-null keys win)
  ──> new chat: Web Search on if every selected model lists it and is capable
image models (config/web-search-exclude.txt) keep capabilities.web_search = false ──> off
```
Written by `owh-openrouter web-search on` (GET then full POST of `/api/v1/configs/models`, plus per-model fixes through `/api/v1/models/model/update` when needed; none were needed live). The live Open WebUI is v0.13.5 (findings §9.1).

## Suno Style Writer (Phase 07b, ADR-0029, ADR-0030)
```
chat on "Suno Style Writer" (workspace model owh-suno-style-writer, base OR.google/gemini-4-carbon,
                             system prompt config/suno/system-prompt.md, builtin_tools off)
  MP3 upload ──> Open WebUI stores the file, local Whisper transcribes it (unchanged)
  request ──> inlet of Filter Function owh_suno_audio (functions/owh_suno_audio.py, active, not global)
              reads the file of THIS message from storage (size checked against max_mb)
              ──> appends {"type":"input_audio","input_audio":{"data":<base64>,"format":"mp3"}}
                  to the last user message
              ──> drops audio files from body.files / metadata.files (no transcript, no RAG)
          ──> OpenRouter /chat/completions ──> Google: Carbon hears the audio
follow-ups ──> text only (the filter only takes files attached to the current message)
```
Installed by `owh-openrouter suno install` over the admin API (`/api/v1/functions/...`, `/api/v1/models/create`, `/model/update`, `/model/delete`); both objects carry `meta.owh = {managed: true, sha256}` and OWH changes nothing without it. The filter runs before Open WebUI's file handler (`utils/middleware.py`, findings §10.2). `remove` takes the Suno objects out first, because the model depends on the `OR.` connection.

## Suno Lyric Writer (Phase 07c, ADR-0032, ADR-0033)
```
same chat, picker switched to "Suno Lyric Writer" (workspace model owh-suno-lyric-writer,
     base OR.deepseek/deepseek-v4.1-flash-1017, system prompt config/suno/lyric-writer-prompt.md,
     NO filter, every capability off: file_upload, file_context, builtin_tools, web_search,
     image_generation, code_interpreter; defaultFeatureIds [])
  request: history reloaded from the DB (Style Writer's Analysis/Style/Exclude as text);
           body.files still lists the earlier MP3, but file_context off ──> no RAG <source>,
           builtin_tools off ──> no <attached_files>, no file tools; no filter ──> no audio
          ──> OpenRouter /chat/completions ──> DeepSeek: text only
```
`suno install` manages both models through one `ModelSpec` table in `suno.py` (`STYLE`, `LYRIC`); each plan step names its model ID. A `suno` snapshot's `before` is `{function, valves, model, lyric_model}`; a 07b-era snapshot without `lyric_model` means the Lyric Writer did not exist, so `remove` deletes it. Both models go before the filter on remove.

## Real endpoints (Open WebUI 0.13.3, OpenRouter; see `docs/OWH_FINDINGS.md`)
| Purpose | Endpoint |
|---|---|
| Admin sign-in | `POST /api/v1/auths/signin` → Bearer token |
| Read / write connections | `GET /openai/config`, `POST /openai/config/update` (all four fields, `ENABLE_OPENAI_API` always sent) |
| Read / write task model | `GET /api/v1/tasks/config`, `POST /api/v1/tasks/config/update` (full object) |
| Merged model list | `GET /api/models` (v0.13.5: with the global default merged in, findings §9.4) |
| Global model defaults (v0.13.5) | `GET`, `POST /api/v1/configs/models` (all five fields, always; findings §9.2) |
| One model's own row (v0.13.5) | `GET /api/v1/models/model?id=` (404 = no row), `POST /api/v1/models/model/update` (full ModelForm; findings §9.3) |
| Workspace model create / delete (v0.13.5) | `POST /api/v1/models/create` (401 if the ID is taken), `POST /api/v1/models/model/delete` `{id}` (findings §10.4) |
| Functions (v0.13.5, admin) | `GET /api/v1/functions/` (list, no code), `GET /api/v1/functions/id/{id}` (401 if missing), `POST /create`, `/id/{id}/update`, `/id/{id}/toggle` and `/toggle/global` (flip, not set), `GET`, `POST /id/{id}/valves[/update]`, `DELETE /id/{id}/delete` (findings §10.4) |
| Local models installed | Ollama `GET http://127.0.0.1:11434/api/tags` |
| Key check | OpenRouter `GET https://openrouter.ai/api/v1/key` (ADR-0013) |
| Price list | OpenRouter `GET https://openrouter.ai/api/v1/models` (public; USD per token as strings) |

Testbed for rehearsals: `scripts/owh-testbed.sh` (image `$OWH_TESTBED_IMAGE`, else the live container's, never pulled; container `owh-test-owu`, volume `owh-test-owu-data`, host network, `127.0.0.1:18080`; ADR-0007, ADR-0011).

## What `owh-openrouter` touches
| Thing | Where | Notes |
|---|---|---|
| Dedicated key | `~/.config/owh/openrouter.key` (dir 0700, file 0600) | outside the repo |
| Allowlist | `config/openrouter-models.txt` | in the repo, one model ID per line |
| Pre-apply snapshots | `~/.local/state/owh/snapshots/*.json` (0600 in 0700; hold the prior connection config, so a prior key if there was one; retention ADR-0022) | one per writing `apply`, tagged with the Open WebUI URL; `remove` uses the earliest one for that URL (ADR-0015) |
| Web-search snapshots | same directory, `"kind": "web_search"` | one per writing `web-search on`; `off` and `remove` restore from all of them for that URL, oldest value per setting |
| Web-search exclusions | `config/web-search-exclude.txt` | shell-style ID patterns (image models, `owh-suno-*`); listed models are never edited |
| Suno snapshots | same directory, `"kind": "suno"` | one per writing `suno install`: the prior function (code, valves, flags), `model` (Style Writer) and `lyric_model` (since 07c), or null; `suno remove` and `remove` use the earliest for that URL |
| Suno filter and prompts | `functions/owh_suno_audio.py`, `config/suno/system-prompt.md`, `config/suno/lyric-writer-prompt.md` | in the repo; `suno install` re-applies after an edit (content hashes in `meta.owh.sha256`) |
| Action log | `~/.local/state/owh/owh.log` (0600) | one line per run, no secrets (ADR-0016) |
| Open WebUI config | `webui.db` config table, via the admin API only | never edited directly by `owh-openrouter`; the local-images installer writes the Images rows directly (ADR-0026) |
| Launcher | `~/.local/bin/owh-openrouter` (`make install`) | an OS modification, in OSMods |

Nothing in the container, its systemd unit, `Super+Alt+O`, OCC or `open-webui-upgrade` changes. The live Open WebUI is changed only in Phase 05; earlier phases use the throwaway testbed.

## Code map (`src/owh_openrouter/`)
| Module | Role |
|---|---|
| `cli.py` | argparse and the seven commands (`web-search` since 07a, `suno` since 07b); prompts (`getpass`, `--password-stdin`); prints and logs only through `scrub()`; maps errors to exit codes 0–5 |
| `plan.py` | pure functions: R1 placement (`update`/`replace`/`append`), desired state for `apply` and `remove`, task-model choice, redacted `view()` and `diff()` |
| `webui.py` | Open WebUI client: sign-in, `/openai/config[/update]` (always all four fields), `/api/v1/tasks/config[/update]` (whole object), `/api/models`, `/api/version`; v0.13.5 `/api/v1/configs/models` (all five fields), `/api/v1/models/model[/update]`, model create/delete and Functions |
| `websearch.py` | pure functions for `web-search`: the exclusion list, Open WebUI's merge and "starts on" rules, `plan_on`, `plan_off`, snapshot merging, diff views |
| `suno.py` | pure functions for `suno`: the `ModelSpec` table (Style Writer, Lyric Writer), the function and model forms with OWH's marker and hashes, `plan_install`, `plan_remove`, `status_report` |
| `openrouter.py` | `GET /key` (401/402/429 mapped) and public `GET /models`; `per_million()` price formatting; `expiry_warning()` (ADR-0023) |
| `net.py` | JSON over urllib: timeouts, no redirects, no proxy for loopback, scrubbed `HttpError`/`Unreachable`, URL checks (loopback Open WebUI, https OpenRouter) |
| `snapshot.py` | 0600 snapshots in a 0700 dir, filtered by Open WebUI URL and kind (`apply`, `web_search`, `suno`) |
| `secrets.py` | key format check and cleaning, `redact()`, `register()`/`scrub()`, atomic 0600 key file |
| `paths.py`, `allowlist.py`, `errors.py` | XDG dirs and permission checks; allowlist parsing; exit-code exceptions |

```
apply:  allowlist + key file ──> OpenRouter /key, /models (validate)
        ──> Open WebUI signin, GET config/tasks/models ──> plan_apply ──> diff
        ──> (no change: stop) ──> snapshot ──> POST config, POST tasks ──> re-read and compare
remove: signin ──> as suno remove ──> if any web-search snapshot exists: as web-search off
        ──> earliest apply snapshot for this URL ──> GET ──> plan_remove ──> POST ──> re-read
suno install: exclusion list has both owh-suno-* IDs ──> signin ──> Carbon and DeepSeek in
        /api/models? ──> GET function, valves, both model rows ──> plan_install (refuse non-OWH
        objects) ──> snapshot ──> create/update function, activate, valves, create/update each
        model ──> re-read, status_report must be clean
suno remove: earliest suno snapshot (or none = "did not exist"; no lyric_model = "did not exist")
        ──> plan_remove ──> delete both models, then the function (only OWH-marked) or put the
        prior versions back ──> re-read
web-search on:  signin ──> GET configs/models, /api/models, rows ──> plan_on ──> diff ──> snapshot
        ──> POST configs/models (whole object), POST model/update per fix ──> re-read, check every model
web-search off: all web-search snapshots for this URL ──> plan_off ──> POST ──> re-read
```

Tests live in `tests/` (`make check`, coverage gate 90 %). `tests/fakes/server.py` holds the fake Open WebUI and the fake OpenRouter (127.0.0.1, in-memory state, request log, failure injection), aligned with `docs/OWH_FINDINGS.md`. `tests/integration/test_testbed.py` (`make test-testbed`, `OWH_TESTBED=1`) runs apply → no-op apply → remove on the real testbed (v0.13.3 then, v0.13.5 now) with a fake OpenRouter on the host and compares the `config` table's `key, value` rows. `tests/integration/test_hardening.py` (same switch) recreates the testbed with `open-webui-upgrade`'s own recipe functions (R2), times `/api/models` against dead upstreams (R5) and records what a 402 looks like (findings §8). `tests/integration/test_web_search_testbed.py` (same switch) rehearses `web-search` on → no-op → off (byte-for-byte) → on → `remove`, plus a model added after `on` (findings §9.6). `tests/integration/test_suno_testbed.py` (same switch) uploads a generated MP3 and shows that a plain `OR.` chat gets no audio while Suno Style Writer sends exactly one `input_audio` part and no transcript, then switches the same chat to Suno Lyric Writer and shows that it gets no audio, transcript, `<source>`, `<attached_files>`, file name or tools while a plain base model would get a `<source>` (findings §11.1); `suno remove` and `remove` restore the rows byte-for-byte, also from a 07b-era snapshot (findings §10.5). `tests/helpers/suno_pack.py` is the pure pack linter (tags, counts, limits, banned names) used by `tests/test_suno_pack.py` and by hand on real replies. The testbed runs the live image (v0.13.5). Threats and key stores: `docs/OWH_THREAT-MODEL.md`.
