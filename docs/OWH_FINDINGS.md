# OWH: Verification Findings (Phase 03, hardening in Phase 06)

**Recorded:** 2026-11-13 12:06 CST (Phase 03, verification spike). **Overrides** the "expected" endpoint list in spec R6 and any earlier assumption it contradicts (spec Amendments v2, §3.6).

**Evidence base.**
- **Source:** the backend copied out of the image `ghcr.io/open-webui/open-webui:v0.13.3` (image ID `46b59158e655`, the same image the live `open-webui` runs) with `docker create` + `docker cp /app/backend/open_webui`. File references below are relative to `/app/backend/open_webui/` in that image, as `file:line`.
- **Testbed:** every behaviour was confirmed on the throwaway testbed (`scripts/owh-testbed.sh`, container `owh-test-owu`, `127.0.0.1:18080`). `/api/version` reported `{"version": "0.13.3"}`.
- **Fake upstream:** a stdlib fake OpenAI-compatible server on `127.0.0.1:18091` stood in for OpenRouter and logged every request. A second copy on `:18092` slept 30 s per request.
- **OpenRouter:** the public API, called with no key or with an obviously invalid all-zero key. No paid calls were made, so **spend was $0.00**.
- **Secrets:** keys are shown as `<TESTKEY>` or redacted; the testbed admin password was never printed.

The live `open-webui` container was only inspected read-only. Its `StartedAt` was `2026-11-13T17:40:48.65503915Z` before and after this phase.

---

## 1. Testbed networking (task 1)
| Attempt | Result |
|---|---|
| Bridge + `--add-host=host.docker.internal:host-gateway`, `curl http://host.docker.internal:11434/api/version` from the image | **fails**: HTTP `000`, curl exit 28 (timeout). Ollama listens on `127.0.0.1:11434` only (`ss -ltnp`), so the bridge gateway cannot reach it |
| `--network host`, `HOST=127.0.0.1`, `PORT=18080` | **works**: `ss -ltn` shows `127.0.0.1:18080` only; Ollama models listed |

`start.sh` honours `HOST` (default `0.0.0.0`) and `PORT` (default `8080`) (`/app/backend/start.sh:31-32`). Binding `HOST=127.0.0.1` keeps the host-network testbed off other interfaces, which is stricter than the prompt's fallback. Recorded as ADR-0011. The image already sets `SCARF_NO_ANALYTICS=true`, `DO_NOT_TRACK=true` and `ANONYMIZED_TELEMETRY=false`. The script sets them again and adds `ENABLE_VERSION_UPDATE_CHECK=false` (`env.py:1198`).

A fresh testbed comes up in about 43 s. Its defaults match the live stored config: one `https://api.openai.com/v1` connection with key `""`, `OPENAI_API_CONFIGS={}`, and `TASK_MODEL`/`TASK_MODEL_EXTERNAL` empty.

**Consequence for Phase 04:** the integration test uses `scripts/owh-testbed.sh up|down`, `token` (prints a fresh admin token) and the admin `owh-test@localhost`. The password is in `~/.local/state/owh/testbed/admin-password` (0600), which `down` deletes. A fake OpenRouter on the host is reachable from the container at `http://127.0.0.1:<port>` because of host networking.

## 2. Open WebUI 0.13.3 connection API (task 2)

### 2.1 Sign-in
- `POST /api/v1/auths/signin` with body `{"email","password"}` (`routers/auths.py:660`, form `models/auths.py:173`) returns `{"token","token_type":"Bearer","expires_at",...,"role"}` (`routers/auths.py:229-231`). It also sets an httponly `token` cookie, which the CLI ignores.
- Authenticate with `Authorization: Bearer <token>`; the cookie is the fallback (`utils/auth.py:402-415`). Testbed: HTTP 200, `token_type: "Bearer"`, a JWT of length 433, `role: "admin"`.
- The signup used by the testbed is `POST /api/v1/auths/signup` with `{"name","email","password"}` (`routers/auths.py:849`). The first signup on an empty DB becomes the admin.

### 2.2 OpenAI-compatible connections
| Endpoint | Auth | Body / response |
|---|---|---|
| `GET /openai/config` | admin | `{"ENABLE_OPENAI_API": bool, "OPENAI_API_BASE_URLS": [..], "OPENAI_API_KEYS": [..], "OPENAI_API_CONFIGS": {..}}` (`routers/openai.py:455`). **Returns the keys in clear text** |
| `POST /openai/config/update` | admin | the same four fields (`OpenAIConfigForm`, `routers/openai.py:460-464`). Echoes the stored result |
| `POST /openai/verify` | admin | `{"url","key","config"?}`. Proxies `GET {url}/models` with the connection's headers and returns the upstream body/status (`routers/openai.py:972-1060`) |
| `GET /openai/models` | user | the merged OpenAI-side list; 503 `OpenAI API is disabled` if `openai.enable` is falsy |

`config/update` rules (`routers/openai.py:467-509`, confirmed on the testbed):
- `OPENAI_API_KEYS` is padded with `""` or truncated to the length of `OPENAI_API_BASE_URLS`.
- `OPENAI_API_CONFIGS` keeps **only string-index keys** `"0".."n-1"`. A URL-keyed entry and an out-of-range `"7"` were silently dropped (testbed: both gone from the echo and from the DB).
- **`ENABLE_OPENAI_API` is optional and defaults to `None`.** Omitting it stored `openai.enable = null`, `/openai/models` then answered 503 `OpenAI API is disabled` and no OpenAI models were listed. **The CLI must always send it explicitly.**
- The update clears the models cache, so the next `/api/models` shows the change. `MODELS_CACHE_TTL` defaults to 1 s (`env.py:1039`).

### 2.3 Per-connection `api_configs` fields
These are known to the storage layer (`models/config.py:44-58`): `enable`, `key`, `prefix_id`, `tags`, `model_ids`, `connection_type`, `provider`, `auth_type`, `headers`, `azure`, `api_type`, `api_version`, `extra_params`, `passthrough_params`. Their behaviour (`routers/openai.py:588-674`, `utils/headers.py`):

| Field | Behaviour (verified) |
|---|---|
| `enable` (default `true`) | `false`: the connection is skipped entirely |
| `model_ids` | **Non-empty: Open WebUI does not call the upstream `/models` at all.** It synthesises one entry per ID (`openai.py:605-622`). The fake upstream logged **zero** model-list requests. Empty: it fetches `{url}/models` |
| `prefix_id` | ID becomes `f"{prefix_id}.{id}"` and name becomes `f"{prefix_id}.{name}"` (`openai.py:651-654`). **The separator `.` is added by Open WebUI**, so store `prefix_id: "OR"` (not `"OR."`) to get `OR.anthropic/claude-sonnet-5.5`. The prefix is stripped before the request goes upstream (`utils/model_ids.py`; the fake received `model: "fake/alpha"` for `OR.fake/alpha`) |
| display name | With `model_ids`, the name is the ID, so the picker shows `OR.anthropic/claude-sonnet-5.5`, not OpenRouter's pretty name (testbed `/api/models`: `"name": "OR.fake/alpha"`) |
| `tags` | A list of `{"name": ...}` objects, copied onto each model (`"tags": [{"name": "cloud"}]` seen on `/api/models`) |
| `connection_type` | Default `"external"`. **This is what selects `TASK_MODEL_EXTERNAL` for background tasks** (§4). Keep it `"external"` |
| `headers` | A dict merged **last** into every upstream request (`utils/headers.py:77-79`). The fake received `X-OWH-Probe: 1` on chat and task requests. Supports `{{CHAT_ID}}`-style templates |
| `auth_type` | Absent or `"bearer"` sends `Authorization: Bearer <key>` (`utils/headers.py:56-75`). Confirmed: the fake saw `Bearer sk-or-v1-…` |

**R9 (attribution headers): contradicts the spec.** For any URL containing `openrouter.ai`, Open WebUI **always** adds `HTTP-Referer: https://openwebui.com/` and `X-Title: Open WebUI` (`utils/headers.py:36-49`, a hard-coded upstream identifier). Testbed: a connection URL `http://127.0.0.1:18091/openrouter.ai/v1` sent both headers on `GET /models` and on `POST /chat/completions`. A per-connection `headers` entry overrides them, because it is merged last: `{"HTTP-Referer": "", "X-Title": "OWH"}` arrived as exactly those values. They identify the app, not the user. Spec R9 is corrected in Amendments v2 and ADR-0012.

### 2.4 How `/api/models` merges the backends
`GET /api/models` (`main.py:876`) merges the Ollama list (`connection_type: "local"`, `owned_by: "ollama"`) with the OpenAI-side list (`owned_by: "openai"`, `connection_type: "external"`, `urlIdx`). After the testbed apply it listed:
`OR.fake/alpha, OR.fake/beta, nomic-embed-text:latest, gemma2:9b, qwen3:8b, qwen3:1.7b, qwen3:4b-instruct`.
A chat through `POST /api/chat/completions` with `model: "OR.fake/alpha"` reached the fake upstream as `POST /v1/chat/completions`, `model: "fake/alpha"`, HTTP 200.

### 2.5 R1: the dead `api.openai.com` connection
The pristine state (`api.openai.com`, key `""`, no `api_configs` entry) uses the "legacy" path, which fetches `https://api.openai.com/v1/models` with no auth on **every** model-list refresh (`openai.py:599-600`). The 401 body has no `data`, so the merge drops it silently: no log error, and `/api/models` took **0.19–0.26 s** (3 runs, including Ollama). It is harmless for speed, but it is an outbound request to OpenAI on every refresh. Replacing it at index 0 (R1) removes that request. R1 is confirmed as specified.

**Consequence for Phase 04:**
- Read with `GET /openai/config`.
- Write with `POST /openai/config/update`, always sending **all four fields including `ENABLE_OPENAI_API: true`**.
- Key `OPENAI_API_CONFIGS` by string index.
- Use `prefix_id: "OR"`, `model_ids: <allowlist>`, `connection_type: "external"` and `enable: true`. Optionally add `tags: [{"name": "OpenRouter"}]`.
- Do not use `/openai/verify` to validate the key (§6).
- `status` needs the admin token for `/openai/config`, because that endpoint returns keys.

## 3. Persistence (task 3, R2, ADR-0004)
- **Storage:** `config` table, one row per key: `key TEXT PK, value JSON, updated_at BIGINT` (`models/config.py:104-118`). Testbed rows after the apply (read through a `mode=ro` SQLite URI):
  ```
  openai.api_base_urls  ["http://127.0.0.1:18091/v1"]
  openai.api_configs    {"0":{"enable":true,"prefix_id":"OR","model_ids":["fake/alpha","fake/beta"],"tags":[{"name":"cloud"}],"connection_type":"external","headers":{"X-OWH-Probe":"1"}}}
  openai.api_keys       ["<TESTKEY>"]
  openai.enable         true
  ```
- **`updated_at` changes on every write**, even for an unchanged value: all four `openai.*` rows got the new timestamp. A byte-for-byte "restore" can only compare `key` + `value`, not `updated_at`.
- **Seeding:** env/defaults only fill keys that are missing; "Existing DB values take precedence over defaults" (`models/config.py` `seed_defaults`).
- **Recreate test:** `docker rm -f owh-test-owu` kept the volume. The container was then recreated with `-e OPENAI_API_BASE_URLS=http://127.0.0.1:18092/v1 -e OPENAI_API_KEYS=env-key -e TASK_MODEL_EXTERNAL=qwen3:8b`. **The stored config won:** URL `:18091`, `<TESTKEY>`, prefix and `model_ids` were kept, the task model stayed `qwen3:4b-instruct`, and `/api/models` still showed both `OR.` models.
- **When env wins:** only with `ENABLE_PERSISTENT_CONFIG=false` (`config.py:3421`; `Config.get` then returns the env defaults). Testbed: after a recreate with it, `GET /openai/config` returned the env URL `:18092` and `OPENAI_API_CONFIGS={}`. API writes then go to memory only (`Config.upsert` writes `DEFAULTS`). The live container does not set `ENABLE_PERSISTENT_CONFIG` or any `AIOHTTP_*`/`MODELS_CACHE_TTL` variable (`docker inspect`, read-only).
- **After a normal recreate,** the stored connection was back, so `open-webui-upgrade`, which recreates from env diffs, keeps it. R2 is confirmed. Phase 06 re-verifies it against the real upgrade script.

**Consequence for Phase 04:** snapshot and compare the `value` of `openai.enable`, `openai.api_base_urls`, `openai.api_keys`, `openai.api_configs` and `task.model.external`, as returned by the API (equivalently the DB `value` column). The testbed integration test's "rows byte-for-byte" check compares `key, value` only. `status` can warn if `ENABLE_PERSISTENT_CONFIG=false` is ever set.

## 4. Background tasks on a local model (task 4, R3, ADR-0005)
- **Endpoints:**
  - `GET /api/v1/tasks/config` (any verified user) returns 19 fields, among them `TASK_MODEL`, `TASK_MODEL_EXTERNAL` and `TASK_MODEL_PARAMS` (`routers/tasks.py:42-62,105`).
  - `POST /api/v1/tasks/config/update` (admin) takes `TaskConfigForm` (`routers/tasks.py:110-138`), where **every field is required**. A body with only `TASK_MODEL_EXTERNAL` got **HTTP 422** (missing `TASK_MODEL`, `ENABLE_TITLE_GENERATION`, …). The full GET body with `TASK_MODEL_EXTERNAL` changed got 200 and an echo identical to what was sent.
- **Selection rule** (`utils/task.py:17-37`): if the chat model's `connection_type` is `local`, use `TASK_MODEL` when set; otherwise use `TASK_MODEL_EXTERNAL` **if it exists in the model list**, else the chat model itself. The title, follow-up, tags, image-prompt, query, autocomplete and emoji endpoints all go through `get_task_model_generation_config` (`routers/tasks.py:169-579`). Search and retrieval query generation are covered too.
- **Baseline** (`TASK_MODEL_EXTERNAL=""`): title, tags and follow-up for `OR.fake/alpha` **all went to the upstream** (4 upstream requests: the chat plus 3 tasks, whose prompts start `### Task: Generate a concise title…`). This is the paid leak R3 predicted.
- **With `TASK_MODEL_EXTERNAL="qwen3:4b-instruct"`:** direct task calls were answered by `qwen3:4b-instruct` (title 2.97 s including model load, tags 0.36 s, follow-up 0.69 s). The upstream saw **0** requests.
- **End-to-end as the UI does it:** a saved chat (`POST /api/v1/chats/new`), then `POST /api/chat/completions` with `chat_id`, `id`, `stream: true` and `background_tasks: {title_generation, tags_generation, follow_up_generation: true}`. The upstream got **exactly one** request (the chat completion, `model: "fake/alpha"`). Within 2 s the chat had a generated title, 3 tags and 4 follow-ups, all from the local model (logs: `POST /api/v1/tasks/{title,tags,follow_up}/completions 200`).
- **ADR-0005 is Accepted** (2026-11-13 12:06 CST).

**Consequence for Phase 04:** `apply` GETs `/api/v1/tasks/config`, changes only `TASK_MODEL_EXTERNAL`, and POSTs the **whole** object back. It checks first that the model is installed (Ollama `GET /api/tags`, or its presence in `/api/models`), because a missing model silently falls back to the chat model. The snapshot keeps the prior value (`""` on the live instance). Leave `TASK_MODEL` (local chats) untouched.

## 5. Offline and slow upstream (task 5, R5)
`GET /api/models` time on the testbed, 1.2 s after each config change (cache TTL 1 s). There were 5 local models throughout.

| Upstream | `model_ids` **empty** (fetch `/models`) | `model_ids` **set** (allowlist) |
|---|---|---|
| fake, healthy | 0.11 s, 2 `OR.` | 0.10 s, 1 `OR.` |
| closed port `127.0.0.1:1` | 0.14 s, 0 `OR.` | 0.11 s, 1 `OR.` |
| unroutable `10.255.255.1` | **10.99 s**, 0 `OR.` | 0.10 s, 1 `OR.` |
| slow (30 s sleep) | **10.77 s**, 0 `OR.` | 0.10 s, 1 `OR.` |
| `api.openai.com`, empty key | 0.19 s, 0 | 0.11 s, 1 |

- **The cap:** `AIOHTTP_CLIENT_TIMEOUT_MODEL_LIST`, which falls back to the legacy name `AIOHTTP_CLIENT_TIMEOUT_OPENAI_MODEL_LIST`, **default 10 s** (`env.py:645-653`). It is applied as `aiohttp.ClientTimeout(total=…)` to model-list and verify requests (`routers/openai.py:75`).
- **Chat while OpenRouter is down** (`model_ids` set, closed port): `POST /api/chat/completions` for `OR.fake/alpha` failed fast, HTTP 500 `{"detail": "Open WebUI: Server Connection Error"}` in 0.07 s. A local `qwen3:1.7b` chat at the same time returned HTTP 200 in 2.80 s. Chat requests use `AIOHTTP_CLIENT_TIMEOUT` (default 300 s, `env.py:598-602`, `utils/session_pool.py:43-47`), so an *unroutable* upstream would make only that OR chat wait up to 300 s. Local chats are unaffected.
- **Recommendation: do not tune the timeout.** With the allowlist applied through `model_ids` (ADR-0003), the model list never contacts OpenRouter, so offline or slow OpenRouter costs **no** list delay. Tuning would need a container env change, which ADR-0004 avoids. R5 is met by construction.

**Consequence for Phase 04:** `model_ids` must never be empty for the OpenRouter connection, so `apply` refuses an empty allowlist. An empty `model_ids` would both list all ~470 models and bring back the 10 s stall when offline.

## 6. OpenRouter API facts (task 6, R6)
Fetched 2026-11-13 12:03 CST.

| Fact | Value | Evidence |
|---|---|---|
| Base URL | `https://openrouter.ai/api/v1` | auth docs (openrouter.ai/docs/api-reference/authentication); used for every probe below |
| Auth | `Authorization: Bearer <key>`, "exactly as issued, with no extra whitespace or quotes" | auth docs |
| Key format | `sk-or-v1-` + 64 lowercase hex = **73 characters** | auth docs; matches the Phase 01 shape check of the existing key |
| Models | `GET /api/v1/models`, public (no key), HTTP 200, `{"data": [...], "total_count": 470, "links": {"next": null}}`: all 470 in one page | `curl` |
| Model fields | `id`, `canonical_slug`, `name` (e.g. `"Anthropic: Claude Sonnet 5.5"`), `created`, `description`, `context_length` (int tokens), `architecture{modality,input_modalities,output_modalities,tokenizer}`, `pricing{…}`, `top_provider{context_length,max_completion_tokens,is_moderated}`, `supported_parameters`, `expiration_date`, `reasoning{…}`, `endpoints` | `models.json` |
| **Pricing units** | **strings, USD per token** (`"prompt": "0.000002"` = $2.00 per M input tokens). $/M = `float(x) * 1e6`. Keys seen: `prompt`, `completion`, `image`, `audio`, `audio_output`, `image_output`, `input_audio_cache`, `input_cache_read`, `input_cache_write`, `input_cache_write_1h`, `internal_reasoning`, `web_search`, `overrides` | `models.json` |
| Special prices | router IDs (`openrouter/auto`, `openrouter/auto-code`, …) have **negative** prices ("variable"); `:free` IDs are `"0"` (13 of them); `:batch` variants exist for many models | `models.json` |
| Key info | `GET /api/v1/key` returns `{"data": {label, limit, limit_reset, limit_remaining, include_byok_in_limit, budgets, effective_budget, usage, usage_daily, usage_weekly, usage_monthly, byok_usage…, is_free_tier, free_model_daily_requests{used,limit,remaining}}}`; `rate_limit` is deprecated | limits docs (openrouter.ai/docs/api-reference/limits) |
| No key | `GET /api/v1/key` → **401** `{"error":{"message":"No cookie auth credentials found","code":401}}` (same for `/api/v1/credits`) | `curl` |
| Invalid key | `GET /api/v1/key` and `POST /api/v1/chat/completions` → **401** `{"error":{"message":"User not found.","code":401}}` | `curl` with an all-zero `sk-or-v1-` key |
| **`/models` ignores the key** | `GET /api/v1/models` with the invalid key → **200** | `curl` |
| Error shape and codes | `{"error": {"code": int, "message": str, "metadata"?: {}}}`, HTTP status = `error.code`. 400 bad params; **401** invalid or disabled key; **402** insufficient credits (account or key limit); 403 moderation/guardrail; 408 timeout; **429** rate limited; 502 model down; 503 no provider meets routing. `Retry-After` on 429/503 and some 402 | errors docs (openrouter.ai/docs/api-reference/errors) |
| Free models | `:free` IDs: 20 req/min; 50/day if under 10 credits ever purchased, else 1000/day; 429 when exceeded | limits docs |
| Attribution headers | docs: `HTTP-Referer` (site URL) and `X-OpenRouter-Title` (site name), both optional; Open WebUI sends `X-Title` (§2.3) | auth docs |

**Only confirmable in Phase 05, with the real dedicated key:**
- the exact `/api/v1/key` body: whether `label` shows the key name, `limit` the dollar cap from owner question 2, and `limit_reset` the monthly reset;
- that a 402 actually appears when the key limit is reached (do not provoke it; read `limit_remaining`);
- that Activity shows Open WebUI chats under this key.

**Consequence for Phase 04:**
- **`set-key` validates with `GET /api/v1/key`.** Neither `/models` nor Open WebUI's `/openai/verify` (which calls `/models`) can tell a valid key from an invalid one.
- Check the format with `^sk-or-v1-[0-9a-f]{64}$`.
- `models` multiplies the per-token strings by 1e6. It shows "variable" for negative prices and "free" for `0`, and parses defensively (prices are strings; missing keys are allowed).
- Map 401 to "key rejected", 402 to "out of credit or key limit reached", and 429 to "rate limited".

### 6a. Confirmed in Phase 05 with the real dedicated key (2026-11-13 13:05 CST)
`GET /api/v1/key` (values shown only for the non-identifying fields):
- **Fields present:** `label`, `is_management_key`, `is_provisioning_key`, `limit`, `limit_reset`, `limit_remaining`, `include_byok_in_limit`, `budgets`, `effective_budget`, `usage`, `usage_daily`, `usage_weekly`, `usage_monthly`, `byok_usage`, `byok_usage_daily`, `byok_usage_weekly`, `byok_usage_monthly`, `is_free_tier`, `expires_at`, `creator_user_id`, `organization_id`, `workspace_id`, `allowed_data_regions`, `free_model_daily_requests`, `rate_limit`. Not documented in §6: `is_management_key`, `expires_at`, `creator_user_id`, `organization_id`, `workspace_id`, `allowed_data_regions`.
- **`label` is not the key's name.** It is OpenRouter's masked key preview (18 characters, `sk-or-v1-` + 3 chars + `...` + the last 3). OWH's scrubber therefore shows it as `sk-or-v1-… (12 chars)...275`. Cosmetic; Phase 06 follow-up.
- **`limit`** is the dollar cap in USD (`50`), `limit_reset` is `"monthly"`, and `limit_remaining` falls with `usage` (`49.99999234` after one chat costing $0.00000766). The cap is Nick's choice; OWH does not manage it (ADR-0018).
- **`expires_at`:** `2027-11-13T18:03:06.508Z`. The key stops working after one year unless it is rotated.
- **Usage accounting:** after one `OR.z-ai/glm-5.3-flash` chat with title, tags and follow-ups enabled, the key's `usage` equalled exactly that chat's cost (`7.66e-06`), and Ollama logged three `POST /api/chat` at the same second. This confirms ADR-0005 against the real OpenRouter.
- **Chat delivery:** with a `chat_id`, `POST /api/chat/completions` returns `null` and the reply arrives over the websocket; it is saved in the chat (`history.messages[*].usage` includes `cost`).
- **Testbed cold start:** a new volume downloads about 1.1 GB of embedding model (`sentence-transformers/all-MiniLM-L6-v2`) before `/health` answers; it took about 150 s, so `owh-testbed.sh` now waits up to 300 s.
- Not done on purpose: provoking a 402 (left to the docs, §6).

## 7. Proposed model shortlist (task 7, owner question 1)
From the live `GET /api/v1/models`, **fetched 2026-11-13 12:03 CST**. Prices are $ per million tokens (input / output). **A proposal only; Nick decides** (owner question 1 stays Open). It is not written to `config/openrouter-models.txt`.

| Role | Exact ID | Context | In $/M | Out $/M | Why |
|---|---|---|---:|---:|---|
| Strong general | `anthropic/claude-sonnet-5.5` | 1,000,000 | 2.00 | 10.00 | Strong all-rounder; good default cloud pick |
| Cheap and fast | `anthropic/claude-haiku-5.5` | 1,000,000 | 0.10 | 0.50 | 20× cheaper than Sonnet; fine for quick questions |
| Long context, multimodal | `google/gemini-4-hydrogen` | 1,048,576 | 1.50 | 7.50 | Takes files, audio, video and images; output up to 943,718 tokens |
| Strong coding | `openai/gpt-6.1-terra` | 1,050,000 | 1.00 | 5.00 | A second vendor, described for "agentic, coding, and writing work" at half Sonnet's price |
| Free (optional) | `google/gemma-4-31b-it:free` | 262,144 | 0 | 0 | No cost. Rate-limited (§6), and free endpoints may log prompts (see owner question 3) |

Notes for Nick's choice:
- Almost every current model has a context of about 1M tokens, so "long context" now mainly means price per long input. The cheapest long-input option is `deepseek/deepseek-v4.1-flash-1017` (1,048,576; $0.038 / $0.50), but it is a dated snapshot.
- The premium option is `anthropic/claude-opus-5.5` (1,000,000; $4.00 / $20.00). Leave it off unless wanted (spend guard S5).
- Avoid `:batch` variants and the `openrouter/auto*` routers (variable price) in an interactive picker.
- Spend guide at the $20/month default (owner question 2): about 2 M Sonnet output tokens, or about 40 M Haiku output tokens.

---

## 8. Hardening measurements (Phase 06, 2026-11-13 13:39–13:49 CST)
Raw transcripts were printed by `make test-testbed` (`tests/integration/test_hardening.py`) and by the read-only sweep. Only counts and file names are given, never key material.

### 8.1 Secret sweep (live system, read-only, 13:39 CST)
The search used the key prefix `sk-or-v1-` and the key's last 16 characters, passed to `grep` through a pipe or an fd so they were never in argv. **Hits on the OWH key** (tail):

| Place | Hits | Note |
|---|---|---|
| `~/.config/owh/openrouter.key` | 1 | expected; 0600, dir 0700 |
| live `webui.db` (read with a throwaway `--network none` container, volume mounted `:ro`, SQLite `immutable=1`) | 1 row (`config`, `openai.api_keys`) | expected; no other table and no other file in the volume; `-wal` 0 |
| `~/.local/state/owh/snapshots/*.json` (2 at the time) | 0 | snapshots hold the prior config, which had no key (ADR-0022) |
| `~/.local/state/owh/owh.log` | 0 | 11 lines carry the 9-character prefix by design |
| `~/.bash_history`, `~/.local/state/open-webui-toggle.log` | 0 | `~/.bash_history` has 1 line with a **different** real key (`ai-provider set-key sk-or-v1-…`, the AI Provider Switch key); out of scope, reported to Nick |
| `docker inspect open-webui`, `docker logs open-webui` (all and since apply, 642 lines), user journal since 12:40 | 0 | |
| repo working trees, every commit of every branch (`git grep` over `rev-list --all`), `gitleaks` | 0 | the 17 repo files that hold the prefix are docs, the scrubber, the gitleaks config and tests with `TESTKEY`/all-zero fakes |
| `~/Documents` (tail, and any `sk-or-v1-<64 hex>`) | 0 / 0 | |
| process list | 0 | |
| upgrade backups (`~/.local/share/open-webui-upgrade/backups/`, 2), manual backups (`~/.local/share/open-webui-backups/`, 3 + `-wal`/`-shm`) | 0 | all predate OWH. Dirs 0700. Files 0600, except two 2026-11-09 manual copies at 0644 inside the 0700 dir |

The live container was **stopped** during the sweep (exited cleanly at 13:37:14 CST after a start at 13:31:45 CST; Nick's doing, before this phase). The stored config survived that restart: the key row was present.

### 8.2 Upgrade survival (R2), testbed
`up` → `apply` (fake key, the real eight-ID allowlist served by the fake OpenRouter) → recreate the container with `make_recipe` and `create_from_recipe` **sourced from `~/.local/bin/open-webui-upgrade`** (stop, rename to `-prev`, create, start, the same image) → compare.
- The recipe carried `network: host`, the bind `owh-test-owu-data:/app/backend/data`, and the env diff `WEBUI_SECRET_KEY, HOST, PORT, OLLAMA_BASE_URL, ENABLE_VERSION_UPDATE_CHECK`. The new container ID was different; `/health` came back after 20 s.
- The 5 OWH rows (`openai.enable`, `openai.api_base_urls`, `openai.api_keys`, `openai.api_configs`, `task.model.external`) were byte-identical. `status --json` was identical for connections, task model, model counts and the enable switch: 8 `OR.` and 5 local models, task model `qwen3:4b-instruct`.
- **The script's post-upgrade checks** (`run_test`) are `/health`, `/api/version`, `/api/config`, Ollama `/api/version`, `PRAGMA integrity_check` and the log grep for tracebacks or migration errors. None of them touches the OpenAI connection, and with `model_ids` set no model-list fetch can log a traceback. **R2 holds; the script needs no change.**

### 8.3 Offline (R5), testbed, real allowlist (8 IDs)
The connection URL was changed through the admin API. Each value is the median of 3 `GET /api/models`, each 1.2 s after the previous one (cache TTL 1 s):

| Upstream | `/api/models` | listed | Phase 03 (`model_ids` set) |
|---|---|---|---|
| fake, healthy | 0.12 s | 8 `OR.` + 5 local | 0.10 s |
| closed port `127.0.0.1:1` | 0.13 s | 8 + 5 | 0.11 s |
| unroutable `10.255.255.1` | 0.12 s | 8 + 5 | 0.10 s |

- **Local chat** on `qwen3:4b-instruct` with OpenRouter unroutable: HTTP 200 in 3.02 s (model load included).
- **`OR.` chat with the port closed:** HTTP 500 `Open WebUI: Server Connection Error` in 0.04 s, so it fails fast.
- R5 is met with the real-size allowlist: an unreachable OpenRouter adds no measurable delay to the picker.

### 8.4 Out of credit or key limit (spend guard), testbed
OWH manages no spend (ADR-0018). The live key's `/api/v1/key` reports `limit` 50 (USD), `limit_reset` `monthly`, and a `limit_remaining` that falls with `usage` (§6a). We did not exhaust it. Instead, the fake OpenRouter answered chat completions with **HTTP 402** in OpenRouter's error shape (`{"error":{"code":402,"message":…}}`):
- Open WebUI passed it through: **HTTP 402 in 0.03 s with the upstream's `message` as `detail`**, which the chat shows as the error. With the real OpenRouter, that is its own insufficient-credits text (errors docs, §6).
- Local models are unaffected. `owh-openrouter set-key` and `status` map a 402 on the key check to "out of credit or the key's spending limit is reached".

### 8.5 Exposure (S6), read-only, 13:45 CST
Host networking, with no `HOST` in the container env, so uvicorn binds `0.0.0.0:8080` while it runs. Interfaces: a Wi-Fi LAN interface, `tailscale0`, Docker bridges. `ufw`: active, `DEFAULT_INPUT_POLICY="DROP"`, no rule for 8080. Open WebUI: 1 user (admin), `ui.enable_signup=false`, `ui.default_user_role="pending"`, `auth.enable_api_keys=false`. Decision: keep as is (ADR-0021, threat model §5).

## 9. Open WebUI 0.13.5: web search on by default (Phase 07a, 2026-12-02 14:51 CST)
Code read from the live image `ghcr.io/open-webui/open-webui:v0.13.5` (throwaway `docker run --network none`, read-only), then verified on the v0.13.5 testbed (`tests/integration/test_web_search_testbed.py`) and on the live instance.

### 9.1 Version drift
The live container runs **v0.13.5** (Nick upgraded with `open-webui-upgrade` after 1.0.0; v0.13.4 is also on disk). Everything in §2–§8 was measured on v0.13.3. `scripts/owh-testbed.sh` now takes its image from `OWH_TESTBED_IMAGE`, else from the live container (`docker inspect open-webui`), else v0.13.3, and never pulls. On v0.13.5 the whole testbed suite (apply/remove, upgrade survival, offline, 402, web search) passes: 3 passed in 211 s.

### 9.2 `GET`/`POST /api/v1/configs/models` (admin)
Body `ModelsConfigForm {DEFAULT_MODELS, DEFAULT_PINNED_MODELS, MODEL_ORDER_LIST, DEFAULT_MODEL_METADATA, DEFAULT_MODEL_PARAMS}`. The first three have no default (a body without them is a 422). The POST upserts **every** field it gets (`Config.upsert(config_updates(form_data.model_dump(), …))`), null included, so a body without `DEFAULT_PINNED_MODELS` would wipe the pinned model. `WebUI.update_models_config` therefore refuses a body missing any of the five fields, and `web-search` always reads the object first and sends it all back with only `DEFAULT_MODEL_METADATA` changed. Storage keys: `ui.default_models`, `ui.default_pinned_models`, `ui.model_order_list`, `models.default_metadata`, `models.default_params`. A fresh v0.13.5 DB already has rows for all five, so a byte-for-byte `config` table comparison works on the testbed. `GET /api/v1/configs/models/defaults` (any user) returns the metadata too.

### 9.3 Per-model rows
`GET /api/v1/models/model?id=…`: the row with `write_access`; **404** if the model has no row; 401 if the caller has no access. Without write access `params` is stripped from the answer. `POST /api/v1/models/model/update` takes a full `ModelForm` (`id`, `name`, `meta`, `params` required; `base_model_id`, `is_active`, `access_grants` optional). An omitted `is_active` keeps the stored state (a disabled model stays disabled), and access grants are untouched on update. OWH sends `id, base_model_id, name, meta, params` and refuses a row without write access. Every update writes a model-history entry and a new `version_id`, and the stored `meta` gains the `ModelMeta` fields as explicit nulls; `defaultFeatureIds` and `capabilities` round-trip exactly.

### 9.4 The merge and the frontend rule
`utils/models.py` (~l. 369, run on every `/api/models`): with a non-empty `models.default_metadata`, a model with no `info` gets `info = {"meta": copy(default)}`; otherwise each default key fills the model's own `meta` only where that is `None`, and `capabilities` merge key by key with the model's own keys winning. A row's `info` is the row itself and carries its `id`; a no-row model's `info` (after the merge) holds only `meta`. That is how `web-search` tells the two apart. A new chat starts with Web Search on when every selected model has `web_search` in its effective `defaultFeatureIds` **and** its effective `capabilities.web_search` is not false (`capabilities[f] ?? true`), the admin switch `web.search.enable` is on (live: on, engine DuckDuckGo) and the user may use it. So the image models, which have no `defaultFeatureIds` of their own but `capabilities.web_search: false`, inherit the list yet still start off. A model with its own `defaultFeatureIds` (even `[]`) keeps it, which is why `on` adds `web_search` to such lists. The change shows after a page reload; no restart.

### 9.5 Live, before and after (2026-12-02 14:43 CST)
Before: `models.default_metadata = {}`. Rows listing `web_search`: `qwen3:8b`, `qwen3-8b-web`, the Defiant Fable model. **Why Nick saw "only one"**: he uses `Qwen3 8B (Web)` every day; the Defiant Fable model and base `qwen3:8b` also start on but he rarely opens them. Everything else (eight `OR.` text models, `qwen3:4b-instruct`, `qwen3:1.7b`, `nomic-embed-text`) has no row, so it started off; `status` listed 11 models "not as wanted". The plan was one change, `DEFAULT_MODEL_METADATA.defaultFeatureIds: None -> ['web_search']`, with no per-model edits. After `on`: 14 non-image models start on, the 5 image models off; a second `on` wrote nothing; `ui.default_pinned_models`, `ui.default_models`, `ui.model_order_list` and `models.default_params` unchanged (read-only DB check). Nick checked new chats in the UI: `qwen3:4b-instruct`, `Qwen3 8B (Web)`, an `OR.` text model on; `Local Image (RealVisXL)` off.

### 9.6 Testbed rehearsal (v0.13.5)
Pinned model set, a workspace model with `defaultFeatureIds: ["code_interpreter"]`, a base-model row with `capabilities: {web_search: false, vision: true}`, an image-style model. `on` (global default plus the two per-model fixes; the image model untouched; `params`, name, base, `is_active`, owner, other capabilities and access grants unchanged) → no-op re-run (DB identical) → `status --json` with nothing "not as wanted" → a workspace model created afterwards starts on with no re-run → `off`: all 410 `config` rows byte-for-byte as before and every model's web-search fields restored → `on` → `remove`: restored again.

## 10. Open WebUI 0.13.5: audio to Gemini 4 Carbon for the Suno Style Writer (Phase 07b, 2026-12-02 21:36 CST)
Code read in the live container `open-webui` (v0.13.5, `docker exec`, read-only), then measured on the v0.13.5 testbed (`tests/integration/test_suno_testbed.py`) and live. Web sources are cited with the date they were read.

### 10.1 Before: an attached MP3 reaches no model as audio
`routers/files.py:process_uploaded_file` matches `audio/*` against `audio.stt.supported_content_types` (live `[]`, which `utils/misc.py:strict_match_mime_type` turns into `audio/*`, `video/webm`), transcribes with the local faster-whisper (`audio.stt.engine = ""`, model `base`) and indexes the transcript; the raw file stays in storage. Live config, unchanged by this phase: `audio.stt.allowed_extensions = [mp3, wav, m4a, webm, ogg, flac, mp4, mpga, mpeg]`, `rag.file.max_size = null`, `rag.bypass_embedding_and_retrieval = false`, `rag.full_context = false`. **Measured.** Testbed (API upload of a generated 5 s tone, then a chat on plain `OR.google/gemini-4-hydrogen` with the file attached): the fake OpenRouter received **no `input_audio` part**; the user message held Open WebUI's RAG template with a `<source name="owh-tone.mp3">` block. On that fresh testbed the API upload was indexed as text (the MP3's bytes decoded), not transcribed; the cause was not pinned down (the part was sent as `audio/mpeg`). Live, Nick's UI upload of a 9.2 MB, 3:36 MP3 went through Whisper (about 21 s from upload to `completed`, a 2,821-character transcript in `file.data.content`). Either way a normal chat model gets text, never the sound. The user guide's earlier claim that Hydrogen "takes audio" in chat was wrong and is corrected.

### 10.2 Where the filter runs, and how the transcript gets in
`utils/middleware.py:process_chat_payload` (v0.13.5), in order:
1. ~l. 2150: for a saved chat, the messages are reloaded from the DB with each message's `files` (`MESSAGE_REPLAY_KEYS`); images become `image_url` parts; audio does not.
2. ~l. 2290: `process_messages_with_output(..., include_file_context)`: when native tools are in use (`metadata.include_file_context`, i.e. a UI session, not `function_calling: legacy`, and the model's `capabilities.builtin_tools` not false), `add_file_context` prefixes each user message with `<attached_files><file … name="song.mp3"/></attached_files>`, so the model can read the file (its transcript) through the built-in file tools. Then every message's `files` key is dropped.
3. ~l. 2426: **filter inlets** (`utils/filter.py:process_filter_functions`), with `__metadata__` = the request metadata, whose `user_message.files` are the files of the message being sent (`main.py` ~l. 1291).
4. ~l. 2511: `files = form_data.pop('files')`, then ~l. 2721 `metadata['files'] = files`.
5. ~l. 2965: if `is_file_context_enabled` (`capabilities.file_context`, default: legacy function calling or no session) `chat_completion_files_handler` runs RAG over `metadata.files` and injects the matching transcript excerpts.

So the filter (step 3) can still remove the audio from `body.files` before steps 4 and 5, which stops the RAG transcript; a filter with `file_handler = True` would drop all files, non-audio ones too, so the OWH filter removes only the audio entries. Step 2 happens before any filter, so the Suno model sets `capabilities.builtin_tools: false` (no `<attached_files>` tag with the file name, no file tools that could fetch the transcript) and `capabilities.file_context: true` (non-audio attachments still arrive as text). The filter takes the audio from `user_message.files` (the UI), else `body.files` (API callers), so a follow-up turn carries no audio.

### 10.3 The `input_audio` part
Open WebUI already builds `{"type": "input_audio", "input_audio": {"data": <base64>, "format": "mp3"}}` for speech-to-text through a chat-completions provider (`routers/audio/__init__.py` ~l. 1256). `routers/openai.py` rewrites content parts only for connections with `api_type: "responses"` (~l. 1300–1340); OWH's connection is chat completions, so the part goes to OpenRouter unchanged (shown on the testbed, §10.5). OpenRouter's audio guide (read 2026-12-02 20:33 CST, https://openrouter.ai/docs/guides/overview/multimodal/audio): audio must be base64 (raw, not a data URI), URLs are not accepted, Chat Completions accepts any format string the provider supports (`wav`, `mp3`, `aiff`, `aac`, `ogg`, `flac`, `m4a`, …); no size limit is stated. `google/gemini-4-carbon` (public `/models`, 2026-12-02 20:30 CST): input `audio, file, image, text, video`, context 1,048,576, prompt $4.00/M, completion $20.00/M, audio $4.00/M, `input_audio_cache` $0.20/M.

### 10.4 Functions and workspace models (admin API, v0.13.5)
- `POST /api/v1/functions/create` `{id, name, content, meta}`: the ID must be an identifier (lower-cased); the type comes from the code (`class Filter` = `filter`); `meta.manifest` is set from the docstring frontmatter; extra `meta` keys are kept (`FunctionMeta` allows extra), which is where OWH keeps `meta.owh = {managed, sha256}`. A new function is **inactive**. The content passes through `replace_imports`, so OWH compares its own hash, not the stored text.
- `GET /api/v1/functions/` lists without code; `GET /id/{id}` returns the code, and a missing ID answers **401** "not found" (so OWH checks the list first). `/id/{id}/toggle` and `/toggle/global` **flip** the flag (OWH reads it first). `/id/{id}/valves/update` validates against the `Valves` class and stores only set fields. `DELETE /id/{id}/delete`.
- A model's filters are `meta.filterIds`; inactive filters are skipped; a filter without a `toggle` attribute always runs.
- `POST /api/v1/models/create` takes a `ModelForm` (401 if the ID is taken); `POST /api/v1/models/model/delete` `{id}` (401 if missing).

### 10.5 Testbed rehearsal (v0.13.5)
`tests/integration/test_suno_testbed.py` (fake OpenRouter on the host, the shipped allowlist): `apply` → 5 s tone uploaded (processing 6.4 s) → plain Hydrogen chat: no audio (§10.1) → `suno install` (function created inactive, then activated, valves set, model created) → second `install` writes nothing (DB identical) → `suno status --json` clean → chat on Suno Style Writer: the fake logged **exactly one** `input_audio` part, `format: mp3`, base64 length 54,116 = the file's 40,585 bytes, the system prompt present, no transcript, no `<source` and no `<attached_files>` → a follow-up without files: no audio → **the UI's follow-up shape** (`user_message` without a `files` key while the request's `files` still list the earlier MP3, see §10.7): no audio → a message with no attachment: no audio → `suno remove`: `function` and `model` rows and all `config` rows byte-for-byte as before `install` → `install` → global `remove`: Suno deleted first, then the connection; `function`, `model` and `config` back to the pristine testbed. 1 passed in about 270 s; the testbed was removed.

**One real call** (testbed, real key, 12-ID allowlist, the same tone, 2026-12-02 20:56 CST): Carbon answered "minimalist drone, pure sine wave, …, sustained single pitch oscillator, …" (Style 292, Exclude styles 209 characters, no names) in 37.9 s. Usage: 940 prompt tokens of which **136 audio** (5 s, about 27/s), 2,921 completion tokens of which **2,630 reasoning**; cost **$0.06218** ($0.00376 input, $0.05842 output). It placed the 440 Hz tone at "approx. 1 kHz / B5", so pitch and key judgments are not reliable; the prompt asks for a key only when clear.

### 10.6 Suno's field limits (read 2026-12-02 20:33 CST)
Suno's help center has no official character limit for **Style of Music** or **Exclude styles** and no rule on artist names: "What's new in v6?" (https://help.suno.com/en/articles/13924801), "v6 FAQ" (https://help.suno.com/en/articles/13924481) and "How do I exclude elements of a song?" (https://help.suno.com/en/articles/3161921, "Enter any information (instruments, etc) that you do not want in your track") give none. A third-party lexicon (https://calrogk.de/mastering/en/lexicon/fields-and-limits/) reports about 200 characters for Style in v5.5 and "up to 1000" in v6, and Exclude styles as a short list (3 to 5 terms), and warns that Suno changes these often. So OWH uses the phase's defaults: Style at most 1000 characters (aim 200–600), Exclude styles at most 1000 (aim 150–400), no artist, band, song or album names in either; Nick checks the counter in Suno's composer.

### 10.7 Live and cost
Live change 2026-12-02 21:09–21:33 CST (Nick in a terminal window): DB backup `~/.local/share/open-webui-backups/webui.db.20261202-2103.pre-suno.bak` (0600, integrity ok, 413 config rows, 144 chats, 0 functions, 10 models); `apply` (model_ids: `+ google/gemini-4-carbon`, `- openai/gpt-5-image-mini`, ADR-0031), no-op re-run; `suno install` (4 steps), no-op re-run; `suno status` clean; `web-search status`: Carbon starts on, `owh-suno-style-writer` "(empty) cap=off", off, excluded. The container was not restarted.

Nick's UI test on a 3:36 alternative hip-hop track (usage from Open WebUI's `chat_message.usage`, which carries OpenRouter's `cost`):

| Turn | Prompt tokens (audio) | Completion (reasoning) | Cost | Time |
|---|---|---|---|---|
| Analysis with the MP3 | 6,501 (5,622) | 1,867 (1,412) | $0.0633 | about 90 s |
| "Darker variation" follow-up, filter 1.0.0 | 7,162 (**5,622**) | 4,287 (4,082) | $0.1144 | |
| No attachment | 983 (0) | 75 (51) | $0.0054 | 6 s |
| "More upbeat" follow-up, filter 1.0.1 | 5,761 (**0**) | 3,561 (3,349) | $0.0943 | about 50 s |

The analysis named instruments (sawtooth synth bass, drum machine kick and claps, synth pads), about 93 BPM, vocal delivery and section timings, which no transcript could give. The no-attachment message answered exactly "I didn't receive any audio. Attach an MP3 to this message and send it again." **Bug found and fixed:** with filter 1.0.0 the follow-up re-sent the song. The UI's follow-up `user_message` has **no `files` key**, while the request's `files` still list every file of the chat, and the filter fell back to them. 1.0.1 uses only `user_message.files` whenever `user_message` is present; updated live with `suno install` at 21:33 CST (snapshot, 1 step, no-op re-run), and the next follow-up carried no audio.

**Cost per analysis.** Audio is about **26 tokens per second** (5,622 for 216 s; 136 for 5 s), so $0.0063 per minute of audio at $4.00/M. Most of the cost is Carbon's reasoning at $20.00/M: a full-song analysis is about **6–10¢**, a follow-up about 5–10¢ (text history plus reasoning), a no-audio message about 0.5¢. Nick kept default reasoning (session decision). Phase spend: $0.0622 (testbed real call) + $0.2775 (live, four turns) = **$0.34** of the $0.50 cap.

**Nick's verdict (2026-12-02 21:30 CST):** "Once I tested the material in Suno It worked perfectly. It was original music. It did not plagiarize at all. However, it did have the same feel, tone, and over-all style of the sample I gave it."

## 11. Suno Lyric Writer (Phase 07c, 2026-12-02 23:26 CST)

### 11.1 The same-chat switch: what reaches the Lyric Writer (testbed v0.13.5, fake OpenRouter)
`tests/integration/test_suno_testbed.py` uploads a generated 5 s MP3, runs a Style Writer chat with it, then sends a Lyric Writer turn in the UI's follow-up shape: `model` switched, `user_message` without `files`, and the request's `files` still listing the MP3 (§10.7). The history holds an invented Style Writer answer.

| Request (same body) | System prompt | Earlier answer in history | `input_audio` | Tools | `<attached_files>` | `<source` | File name |
|---|---|---|---|---|---|---|---|
| `owh-suno-lyric-writer` (every capability off) | Lyric Writer's | yes | none | none | no | no | no |
| Control: plain `OR.deepseek/deepseek-v4.1-flash-1017` (default capabilities) | none | yes | none | none | no | **yes** | **yes** |

The control shows that, with default capabilities, Open WebUI RAG-injects the earlier upload's extracted content into the new model's prompt as a `<source>` block naming the file. On a real song that is its Whisper lyrics transcript. `file_context: false` on the Lyric Writer is what stops it (ADR-0032). The upstream model is the Lyric Writer's base (`deepseek/deepseek-v4.1-flash-1017`).

### 11.2 Suno tags and limits (web, read 2026-12-02 23:26 CST)
- **Official:** Suno's help center has nothing on section tags, bracket cues, whether bracketed text is sung, lyric-field limits or lyric length. The "Lyrics & Creative Controls" category (https://help.suno.com/en/categories/2827585-lyrics-creative-controls) has one lyrics article, "Can I use my own lyrics?" (https://help.suno.com/en/articles/2415873), which says only to choose Custom for "a space to enter your own lyrics". §10.6 found no official Style or Exclude limits either.
- **Lyrics limit, third-party:** several guides report 5,000 characters for v4.5/v5/v5.5 and 3,000 for v4 and older, for example https://hookgenius.app/learn/suno-character-limits/ and https://blakecrosley.com/guides/suno-ai-music-generation. A third-party API's docs give 3,000 for V3.5/V4 (https://docs.sunoapi.org/suno-api/generate-music). One guide warns against relying on any single number (https://jackrighteous.com/de-us/blogs/guides-using-suno-ai-music-creation/custom-lyrics-in-suno-v5).
- **Tags, third-party consensus:** section tags in square brackets on their own line: Intro, Verse (numbered), Pre-Chorus, Chorus, Post-Chorus, Bridge, Outro, plus Hook, Break, Instrumental and End (https://jackrighteous.com/pages/suno-ai-meta-tags-guide, https://niller2005.github.io/suno/guide/meta-tags.html, https://dev.to/promptmaster/suno-metatags-the-structure-tricks-most-people-never-find-3cad). The guides agree that tags are suggestions, not commands.
- **Sung brackets:** community notes say short imperative bracket text is read as direction, while lyric-like bracket text may be sung, and that parentheses hold sung backing vocals and echoes. One guide reverses the parentheses convention, so the sources conflict (https://www.skool.com/ai-music-hive-5712/meta-in-the-lyric-box).
- **OWH defaults (spec v7):** Lyrics at most **3,000** characters (the conservative figure, which also works on older models), aim **1,200–2,500** for 2:30–3:30; only the common section tags; cues short, imperative, in square brackets on their own line; backing vocals in parentheses. These are unofficial, and Suno's composer counter is the real check.

### 11.3 Base-model side-by-side (ADR-0033, 2026-12-02 23:26 CST)
**Which model the hand-run session used** (live DB, `mode=ro`, structure only): `OR.deepseek/deepseek-v4.1-flash-1017`, three turns (opening, brief, one follow-up), with attached documents (about 292k prompt tokens per turn). It never reached a lyric.

**Method:** the same `config/suno/lyric-writer-prompt.md`, called directly on OpenRouter with the OWH key, on the same invented conversation: an invented Style Writer answer (alt-country/hip-hop, 88 BPM, with a Vocal phrasing bullet), then "let's write the lyric" → rough answers to items 1, 2, 4 and 6 (invented reference artists and songs as banned names) → "pitch 2, but keep the toll booth from pitch 1" → "the pack". Replies were kept in the session scratchpad, not in the repo.

| | DeepSeek v4.1 flash | Sonnet 5.5 |
|---|---|---|
| Linter: brief / draft / pack | pass / pass / pass | pass / pass / pass |
| Lyric length in the pack | 1,647 characters | 2,510 characters |
| Tokens, 4 turns (prompt / completion) | 13,417 / 12,273 | 20,668 / 29,218 |
| Cost, 4 turns | **$0.0066** | **$0.3335** |
| Latency per turn | 4–27 s | 6–109 s |

Sonnet's draft turn produced 14,765 completion tokens for about 5,000 characters of reply, so most of its tokens were hidden reasoning. The reviewer's read: Sonnet kept the brief's singer and had the stronger device payoff. DeepSeek wrote a tighter hook but switched the narrator to a different character. **Nick picked DeepSeek** (the ADR-0033 default when both pass). Change made after the test: the prompt now keeps brief item 1's singer as the narrator through pitches, merges and rewrites.

### 11.4 Live (Nick, install 2026-12-03 06:20 CST, session 06:31–07:43 CST)
`suno install` at 06:20 CST (Nick in a terminal window, from the phase worktree; snapshot `~/.local/state/owh/snapshots/20261203T122052.671489Z.json`): Style Writer updated (prompt with Vocal phrasing), Lyric Writer created; the re-run was a no-op. Read back from the live DB (`mode=ro`): `owh-suno-lyric-writer` based on `OR.deepseek/deepseek-v4.1-flash-1017`, no filter, every capability off; `owh-suno-style-writer` unchanged apart from the prompt. The container was not restarted.

Nick's session (one chat, 18 messages; usage from `chat_message.usage`, OpenRouter's `cost`):

| Turn | Model | Prompt (audio) tokens | Completion | Cost |
|---|---|---|---|---|
| Analysis of his MP3 | Style Writer (Carbon) | 9,064 (7,815) | 5,295 | $0.1422 |
| Pick-up, brief and (unasked) first lyric | Lyric Writer | 3,083 (0) | 6,178 | $0.0033 |
| Brief received and pitches | Lyric Writer | 4,859 (0) | 2,479 | $0.0018 |
| First full lyric | Lyric Writer | 5,600 (0) | 6,770 | $0.0039 |
| Rewrite rounds 1–4 | Lyric Writer | 6,970–12,853 (0) | 3,348–4,610 | $0.0016–$0.0028 each |
| The pack | Lyric Writer | 14,342 (0) | 9,687 | $0.0041 |

**Every Lyric Writer turn had 0 audio tokens.** Its eight turns cost **$0.0226** in all (about 0.3¢ per turn, rising slowly with the history); the Style Writer analysis before it cost more than six times that. The pack (copied to the session scratchpad, never into the repo) passes the pack linter: Lyrics 2,754 characters (stated 2,760), Style 524 (stated 527), Exclude styles 228 (stated 228), all tags on the allowed list. Nick's verdict: "The work the system provided was pretty excellent." **Finding:** the first reply ran Stage 0 → 1 → 3 in one go, and the second ran from the received brief into pitches, both before Nick had agreed (§11.5).

### 11.5 The walk-through fix (ADR-0034, 2026-12-03 10:03 CST)
The prompt now opens with "How the session moves": one stage per reply, forward only on explicit approval, a status line first, a "Next:" gate line last, step back to any stage, and versioned briefs and drafts. Checked on the real base model with the same invented style and an 8-turn scripted session. Each reply was checked by `lint_gate()` against the stage it should be in:

| User says | Expected | Got |
|---|---|---|
| "let's write the lyric" | pick-up and blank brief only | ✓ |
| rough answers to items 1, 2, 6 | brief v1 with assumptions, no pitches | ✓ |
| a correction to item 1 | brief v2, no pitches | ✓ |
| "go" | pitches | ✓ |
| "Pitch 2." | restated pick, no lyric | ✓ |
| "go" | the lyric (draft passes `lint_draft`) | ✓ |
| "Back to the brief: make it clean, new hook" | brief v3; pitches and lyric marked ↺ | ✓ |
| "go" | fresh pitches | ✓ |

Cost $0.0094. A first run had one miss: the pick turn's last line was a question, not a "Next:" line. The prompt now requires every gate line to start with "Next:".

### 11.6 Live, after the walk-through fix (Nick, 2026-12-03)
Read-only check of the live DB (`mode=ro`, throwaway container, nothing copied):

| Check | Result |
|---|---|
| Nick re-ran `suno install` from the phase worktree | Lyric Writer updated 2026-12-03 10:26 CST; its stored prompt contains "How the session moves"; Style Writer unchanged since 06:20 CST (already had "Vocal phrasing") |
| No-style check: a fresh chat with Suno Lyric Writer and no style (10:56 CST) | One reply: "I don't see a Suno style yet …", a status line and a "Next:" line; no brief, no lyric. $0.0006 (3,196 prompt tokens). Nick: "I did the no style check and it passed." |
| Nick continued the 06:31 chat before the re-install (10:08–10:23 CST, the old prompt) | 6 more Lyric Writer turns, $0.0147, 0 audio tokens |

The 14 Lyric Writer turns in Nick's first song chat cost $0.0373 in all. Nick gave no verdict on a Suno generation in this phase; the plain-language manual `docs/OWH_SUNO-SONGWRITING-MANUAL.md` covers the whole workflow for a non-technical user.

## Summary of spec impact
| Spec item | Finding | Action |
|---|---|---|
| A3 prefix `OR.` | Open WebUI adds the `.`; store `prefix_id: "OR"` | Amendment v2 (A3 clarified) |
| R1 | Confirmed: dead entry harmless (0.2 s) but makes an outbound request; replace at index 0 | none |
| R2 | Confirmed: DB wins over env, survives recreate; except `ENABLE_PERSISTENT_CONFIG=false` | none (Phase 06 re-checks the real upgrade) |
| R3 / ADR-0005 | Confirmed: `TASK_MODEL_EXTERNAL` = local model keeps every task local | ADR-0005 Accepted |
| R5 | With `model_ids` set, no model-list delay at all; timeout tuning unnecessary | Amendment v2 (R5 refined) |
| R6 | Facts above; key validation must use `/api/v1/key` | ADR-0013 |
| S4 (Phase 07b) | Audio attached to Suno Style Writer goes whole to OpenRouter/Google; other models get only a local transcript | Amendment v6, ADR-0029/0030 |
| S4 (Phase 07c) | A later model in the same chat gets the earlier upload as a RAG `<source>` unless `file_context` is off; the Lyric Writer has every capability off | Amendment v7, ADR-0032/0033 |
| R9 | **Contradicted:** Open WebUI always sends `HTTP-Referer`/`X-Title` to openrouter.ai; overridable via `headers` | Amendment v2 (R9 corrected), ADR-0012 |
