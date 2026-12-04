# OWH: User Guide

**Version 1.0.0**, 2026-11-13 (Phase 07). Steps were run on the live instance on 2026-11-13 13:05 CST (Phase 05). See also `docs/OWH_FINAL-REPORT.md` and `docs/OWH_THREAT-MODEL.md`.

`owh-openrouter` adds your OpenRouter account to the local Open WebUI as a second backend next to Ollama. You then pick either a local model or an `OR.`-prefixed OpenRouter model in the model picker. It changes only Open WebUI's stored settings, through its admin API. The container, its unit, `Super+Alt+O`, OCC and `open-webui-upgrade` stay as they are.

## Daily use
- Open Open WebUI as usual (`Super+Alt+O`, or `http://127.0.0.1:8080`). The model picker lists the local Ollama models and, next to them, the twelve allowlisted OpenRouter models with an `OR.` prefix (for example `OR.anthropic/claude-sonnet-5.5`). The picker shows raw IDs, not friendly names.
- Pick either kind per chat. Each chat goes to the backend of the model chosen; new chats still default to your local model.
- New chats open with **Web Search on** for every non-image model (see "Web search by default").
- **Privacy:** an `OR.` chat sends the conversation, attached files, RAG excerpts and web-search results to OpenRouter and the upstream provider, which may log or train (ADR-0019). Use a local model for anything private. Titles, tags and follow-up suggestions are always made by the local task model, so they never go to OpenRouter.
- **Check spend:** `owh-openrouter status` shows the key's limit, usage and remaining credit, and openrouter.ai Activity shows each call. OWH sets no limit itself (ADR-0018); the key's $50/month limit is yours on openrouter.ai.

## Model cheat sheet
Prices and context sizes are the live values from OpenRouter on 2026-11-13 (`owh-openrouter models` shows today's). Strengths and weaknesses come from each vendor's own description on OpenRouter, the model size and the capabilities the model reports. They are **not benchmarks**: try a model on your own task before relying on it.

**Cost key:** 🆓 free · 💲 under $0.50 per million output tokens · 💲💲 $0.50–$5 · 💲💲💲 above $5.

**Output categories** say what a model gives back, not what it can read (that is the Input column): *Text (LLM)* = written answers in a chat · *Code* = it writes and fixes programs well · *Image generation* = it draws pictures (and edits ones you attach) · *Embeddings* = it turns text into number vectors for document search and is not a chat model. The tags come from the vendor descriptions and the capabilities each model reports, not benchmarks. No model on your list outputs audio or video. **Audio input in a normal chat:** Open WebUI never sends an attached MP3 to any model; it transcribes it locally with Whisper and passes only the words (findings §10.1). The only exception is **Suno Style Writer**, whose filter sends the audio itself.

### Local models (Ollama): free, private, offline
They run on the laptop's RTX 2070 (8 GB), cost nothing per chat and send nothing off the machine. Pick them for anything private.

| Model (picker name) | Size | Context | Output categories | Good at | Not good at | Cost |
|---|---|---|---|---|---|---|
| `qwen3:8b` (the default "Qwen3 8B (Web)") | 8.2B, 5.2 GB | 41 K | Text (LLM), Code (basic) | Best local all-rounder; tool use and a "thinking" mode for harder questions; web search | Slower than the small ones; far weaker than the cloud models on hard coding, long documents and facts; no image input | 🆓 |
| `qwen3:4b-instruct` | 4.0B, 2.5 GB | 262 K | Text (LLM) | Fast; very long context for its size; tool use. Also the task model that writes titles, tags and follow-ups | Shallower reasoning than the 8B; no image input | 🆓 |
| `qwen3:1.7b` | 2.0B, 1.4 GB | 41 K | Text (LLM) | Very fast, tiny; fine for quick rewrites, simple Q&A, testing | Makes more mistakes and loses track of long chats; weak at code and facts | 🆓 |
| `gemma2:9b` | 9.2B, 5.4 GB | 8 K | Text (LLM) | Natural, readable writing and summaries; solid general chat | Short memory (8 K context, so long chats and big documents get cut); no tool use or thinking mode; older than the Qwen3 family | 🆓 |
| `nomic-embed-text` | 137M, 274 MB | 2 K | Embeddings (vectors, not chat) | Turns text into vectors for document search (RAG) | **Not a chat model**: it does not appear in the picker and cannot answer questions | 🆓 |
| `Local Image (RealVisXL)` (added 2026-11-16) | qwen3:4b-instruct + RealVisXL 5 Lightning (SDXL, 6.9 GB) | 262 K | **Image generation** | Free, private photoreal pictures; about 10 s each once warm. See "Make images locally" | First picture after a pause takes 25–50 s; cannot edit an uploaded photo; poor at readable lettering; less good than the cloud models at following long, exact instructions | 🆓 |

### OpenRouter models (`OR.` prefix): cloud, paid per use unless marked free
Your chat goes to OpenRouter and the model's provider. The first nine (text models) all accept tool calls and have a reasoning mode. The last three (**image makers**, added 2026-11-14; `gpt-5-image-mini` was dropped on 2026-12-02 because OpenRouter no longer offers it, ADR-0031) draw pictures; see "Make images" below.

| Model (picker ID) | Context | Input | Cost in / out per M tokens | Output categories | Good at | Not good at | Cost |
|---|---|---|---|---|---|---|---|
| `OR.anthropic/claude-sonnet-5.5` | 1 M | text, images, files | $2.00 / $10.00 | Text (LLM), Code | Best all-round pick: building features, fixing bugs, careful writing, well-scoped everyday work | The priciest of the eight (about 20× Haiku); overkill for quick questions | 💲💲💲 |
| `OR.anthropic/claude-haiku-5.5` | 1 M | text, images, files | $0.10 / $0.50 | Text (LLM), Code | Fast and cheap for high-volume work: summaries, quick coding help, browser-style tasks | Less depth than Sonnet on hard, multi-step problems | 💲💲 |
| `OR.google/gemini-4-hydrogen` | 1 M | text, images, files (audio and video only through the API, see below) | $1.50 / $7.50 | Text (LLM), Code | Huge inputs; agent workflows and coding at lower cost and latency than Google's larger models | Mid-priced for what it is; a "workhorse" tier, not Google's top model. An MP3 attached in a normal chat reaches it only as a lyrics transcript | 💲💲💲 |
| `OR.google/gemini-4-carbon` (added 2026-12-02) | 1 M | text, images, files (audio and video only through the API or **Suno Style Writer**) | $4.00 / $20.00 (audio $4.00 / M) | Text (LLM), Code | Google's top Gemini 4 tier; listens to music for **Suno Style Writer** (see "Suno style prompts from an MP3") | The priciest text model here; for plain chats Hydrogen or Sonnet are cheaper | 💲💲💲 |
| `OR.openai/gpt-6.1-terra` | 1 M | text, images, files | $1.00 / $5.00 | Text (LLM), Code | A second vendor's view; everyday agent, coding and writing work; understanding screenshots | Mid-tier (OpenAI's larger GPT-6.1 Sol is not on the list); replies capped at 128 K tokens | 💲💲 |
| `OR.deepseek/deepseek-v4.1-flash-1017` | 1 M | text, images | $0.038 / $0.50 | Text (LLM) | Cheapest long-input option; sparse mixture-of-experts built for cost | A dated snapshot (17 Oct 2026) that will not improve; a Chinese provider, so mind what you send | 💲💲 |
| `OR.xiaomi/mimo-v2.6-pro` | 1 M | text, images, video, audio | $0.435 / $0.87 | Text (LLM) | Xiaomi's flagship (over 1 T parameters) aimed at demanding tasks, with multimodal input, at a low price | Newest and least proven of the set; a Chinese provider | 💲💲 |
| `OR.z-ai/glm-5.3-flash` | 1 M | text, images, video | $0.04 / $0.078 | Text (LLM), Code | Cheapest paid model by far; efficient coding and long agent tasks; good for trying things out | A "flash" tier: expect less depth than Sonnet; a Chinese provider | 💲 |
| `OR.google/gemma-4-31b-it:free` | 262 K | text, images, video | **free** | Text (LLM) | Costs nothing; 31B model with a thinking mode and image input | **Rate-limited**; free endpoints may log prompts; replies capped at 32 K tokens; only about a quarter of the context of the others | 🆓 |
| `OR.google/gemini-3.1-flash-lite-image` ("Nano Banana 2 Lite") | 66 K | text, images | text $0.25 / $1.50; **images $30 / M image tokens, about 3.4¢ per picture (measured)** | **Image generation**, Text (LLM) | Cheapest and fastest image maker; quick drafts and ideas; editing an image you upload | Lower polish than the others; small context (66 K), so not for long chats | 💲💲💲 |
| `OR.google/gemini-3.1-flash-image` ("Nano Banana 2") | 131 K | text, images | text $0.50 / $3.00; **images $60 / M image tokens, about 7¢ per picture (estimate)** | **Image generation**, Text (LLM) | Google's best image quality at "Flash" speed; generating and editing pictures | About twice the price of Lite per picture | 💲💲💲 |
| `OR.openai/gpt-5-image` | 400 K | text, images, files | text $10 / $10; **images $40 / M image tokens (picture cost not measured)** | **Image generation**, Text (LLM) | The best of OpenAI's image models for careful instructions and detail | The most expensive way to make a picture; overkill for sketches | 💲💲💲 |

**Roughly what one chat costs** (about 2,000 words in, 700 out; 2 K tokens in, 1 K out): Sonnet 1.4¢, Gemini 1.1¢, GPT Terra 0.7¢, MiMo 0.17¢, Haiku 0.07¢, DeepSeek 0.06¢, GLM 0.016¢, Gemma free. Long conversations cost more because the whole history is sent each turn.

**Which one?**
| I want to… | Use |
|---|---|
| Keep it private, offline or free | `qwen3:8b` (or `qwen3:4b-instruct` for speed) |
| A quick answer, cheaply | `OR.anthropic/claude-haiku-5.5` or `OR.z-ai/glm-5.3-flash` |
| My best answer on code or writing | `OR.anthropic/claude-sonnet-5.5` |
| A second opinion | `OR.openai/gpt-6.1-terra` |
| Work with a huge file | `OR.google/gemini-4-hydrogen` |
| Turn an MP3 into a Suno Style and Exclude styles phrase | `Suno Style Writer` |
| Try a cloud model for nothing | `OR.google/gemma-4-31b-it:free` |
| Make a picture, free and private | `Local Image (RealVisXL)` |
| Make a picture with exact instructions, text in it, or by editing a photo | `OR.google/gemini-3.1-flash-lite-image` (cheapest), then the other two |

Every `OR.` model, free or paid, sends your chat off the laptop (ADR-0019). Local models are the only ones that stay private.

## Make images
Four of the `OR.` models draw pictures. You ask in plain words; there is no separate image button. This is **not free**: every picture is billed by OpenRouter, and none of this is private (the prompt goes to OpenRouter and Google or OpenAI).

**One-time step (after the allowlist change on 2026-11-14):** the four models are in `config/openrouter-models.txt`, but Open WebUI only learns of them when you run, in a real terminal window:
```
owh-openrouter apply --dry-run     # shows the four new model IDs being added
owh-openrouter apply               # asks for the admin e-mail and password (hidden)
```
Then refresh the browser tab. `owh-openrouter status` should now show 12 OpenRouter models.

**Second one-time step: turn off Built-in Tools for each image model.** Open WebUI adds helper tools (for example `get_current_timestamp`) to every chat, and the image models do not support tools. Without this step OpenRouter refuses the request with *"No endpoints found that support tool use. Try disabling \"get_current_timestamp\""* (found on 2026-11-14; nothing is billed for that error). For each of the four image models:
1. Click your name (bottom left) → **Admin Panel** → **Settings** → **Models**.
2. Click the model (for example `OR.google/gemini-3.1-flash-lite-image`) to edit it.
3. Under **Capabilities**, untick **Builtin Tools** (also leave Web Search, Code Interpreter and any tools off). Save.
4. Start a **new chat** with that model; an old chat keeps its old settings.

**To make a picture**
1. Start a **new chat** and choose `OR.google/gemini-3.1-flash-lite-image` in the model picker (cheapest; try this first).
2. Type what you want, as you would to a person: *"Draw a lighthouse on a cliff at sunset, watercolour style, wide format."*
3. The picture appears in the reply. Tell the model what to change ("make the sky stormier", "add a small boat") and it draws a new version. You can also attach a photo with the paperclip and ask for an edit ("put a hat on the dog").
4. Save it with right-click, "Save image as".

**Tips**
- Be specific about subject, style (photo, watercolour, flat icon, pixel art), mood, colours and shape (square, wide, tall).
- For writing inside a picture (a sign, a logo) try `OR.openai/gpt-5-image`; OpenAI's image models are the strongest here at following exact instructions. The Gemini models are the cheaper way to draw ideas.
- Keep image chats short. Every turn resends the whole chat, and the earlier pictures count as input.
- Use a fresh chat for each new picture idea, and check the cost on openrouter.ai Activity after your first few.

**Cost.** One 1,024-pixel picture on the Lite model cost **$0.0336** (measured on 2026-11-14: 1,120 image tokens at $30 per million). The full Nano Banana 2 is twice the per-token price (about 7¢ a picture, an estimate), and the two OpenAI models are priced per image token as in the table (not measured). Ten pictures on Lite are about 34¢.

**If you get "No endpoints found that support tool use"**, the second one-time step above has not been done for that model (or the chat is an old one). Do not turn off tools in the chat's `+` menu only: use the model's Capabilities.

**If no picture shows up.** Open WebUI 0.13.3 was not tested with image replies. OpenRouter returns the picture in a separate `images` field of the reply (checked directly on 2026-11-14), and your Open WebUI may or may not draw it. If the reply is blank or only text, you were still billed: tell Claude Code, and the next step is Open WebUI's built-in Image Generation settings (Admin Settings, Images) or a small addition to display the picture. Do not keep retrying, since each try costs money.

**Undo.** Delete the four image lines at the bottom of `config/openrouter-models.txt` and run `owh-openrouter apply`. That removes them from the picker.

## Make images locally (free, private)
Set up 2026-11-16 15:18 CST (ADR-0026). Pictures are drawn on the laptop's GPU by **RealVisXL 5 Lightning**, a photoreal SDXL model that Project1111 (P11) had already downloaded. It runs on P11's installed ComfyUI engine. Nothing leaves the machine and nothing is billed. Ollama itself cannot draw pictures on this setup (0.40.7 has no image endpoint, and Open WebUI cannot call Ollama's experimental image models), so Open WebUI talks to ComfyUI directly.

**To make a picture**
1. Start a **new chat** and choose **`Local Image (RealVisXL)`** in the model picker.
2. Describe what you want: *"A cozy cabin by a mountain lake at sunrise."* The small local model (`qwen3:4b-instruct`) turns that into a detailed image prompt and calls the image generator.
3. The picture appears in the reply (1024×1024). Ask for changes ("make it winter", "from further away") and it draws a new version from scratch, not an edit of the last one.
4. Save it with right-click, "Save image as". Pictures are also kept under `~/.local/share/owh-comfyui/out/`.

**Speed.** The image engine starts on demand: the first picture after a pause takes about **25–50 s** (ComfyUI starts in ~20 s, then loads the 6.9 GB model). After that it takes about **10–12 s** (measured 2026-11-16: 11.7 s with `qwen3:4b-instruct` loaded at the same time). After 10 minutes with no picture requests, the engine stops and gives the GPU memory back to Ollama.

**Other local models.** Image generation is now switched on in Admin Settings → Images, so the **Image** toggle in the chat box's integrations menu works with other local models too. `qwen3:8b` already had Image among its default features, so in a `qwen3:8b` chat you can just say "draw …" and it calls the same generator; it does not draw unless asked. `Local Image (RealVisXL)` is the dependable choice, because its instructions always call the generator.

**Limits.** It cannot edit a photo you attach (use an `OR.` image model for that). Writing inside pictures (signs, logos) comes out garbled. It is best at photos; ask for "illustration", "watercolour" or "3D render" for other styles. Exact, many-part instructions are followed less faithfully than by the cloud models.

**P11 Studio and this share the GPU.** Both use P11's GPU lock (`~/.cache/p11/gpu.lock`), so they never load SDXL at the same time. If P11 Studio is generating, a picture request here fails after 20 s (the reply says image generation failed): try again when P11 is idle. While this engine is warm (up to 10 minutes after the last picture), P11 Studio waits for the GPU. `systemctl --user stop owh-comfyui` frees it at once.

**How it is wired** (all under `config/local-images/` and `scripts/local-images/` in this repo):
- `owh-comfyui-proxy.socket` (user unit, enabled) listens on `127.0.0.1:8189`. The first connection starts `owh-comfyui-proxy.service` (`systemd-socket-proxyd --exit-idle-time=10min`), which pulls in `owh-comfyui.service`. That runs `~/.local/bin/owh-comfyui-run`: P11's ComfyUI v0.43.0 from `~/.local/share/p11/engine/` on `127.0.0.1:8190`, offline, no custom nodes, with its own output, input, temp and user folders under `~/.local/share/owh-comfyui/`. P11's engine and models are only read, never changed.
- Open WebUI Admin Settings → Images: engine ComfyUI, URL `http://127.0.0.1:8189`, model `RealVisXL_V5.0_Lightning_fp16.safetensors`, 1024×1024, 5 steps, the workflow `config/local-images/comfyui-realvisxl-lightning.json` (dpmpp_sde/karras, CFG 1.5, SDXL fp16-fix VAE: P11's tuned defaults), with "image prompt generation" on.
- The workspace model `local-image-realvisxl`: base `qwen3:4b-instruct`, Builtin Tools on, Image on by default, a system prompt that always calls `generate_image`, and a context of 8,192 tokens (`num_ctx`). Ollama's default 4,096 is too small: the system prompt plus Open WebUI's built-in tool definitions are about 6,000 tokens, which gave *"request (5976 tokens) exceeds the available context size (4096 tokens)"* on the first real chat (fixed 2026-11-16 17:24 CST).

**Install, check, undo**
```
scripts/local-images/owh-local-images.sh install     # idempotent; take a DB backup first (below)
scripts/local-images/owh-local-images.sh status      # is the engine running, GPU memory
scripts/local-images/owh-local-images.sh uninstall   # removes the units, turns Images off, deletes the picker model
```
The DB backup taken before the live change is `~/.local/share/open-webui-backups/webui.db.20261116-1512.pre-local-images.bak` (made with the backup command in "What was run on the live instance" below). `uninstall` leaves P11, its models and the pictures already made in place.

**If you see "exceeds the available context size"**, the model's `num_ctx` was lost (for example after editing the model in Admin Settings): rerun `owh-local-images.sh install`, which restores it.

**If no picture appears:** run `owh-local-images.sh status`. Check `journalctl --user -u owh-comfyui -n 50` for the engine log (an exit code of 75 means P11 held the GPU), and `docker logs open-webui 2>&1 | grep -i comfy` for Open WebUI's side.

## Web search by default
Since 2026-12-02 14:43 CST (Phase 07a, ADR-0027, ADR-0028), a **new chat on any non-image model opens with Web Search already on**: the local Ollama models, workspace models like `Qwen3 8B (Web)` and all nine `OR.` text models. The four image models (`OR.…-image`, `Local Image (RealVisXL)`) and **Suno Style Writer** stay off, since a search would only slow them down.
- **Per chat:** click Web Search in the input bar to switch it off (or on) for that chat. When you pick several models at once, it starts on only if all of them would.
- **What leaves the laptop:** with Web Search on, the local task model writes a short query from your prompt and Open WebUI sends it to DuckDuckGo, even on a local model. Switch it off for anything private (SECURITY.md).
- **New models** (an `ollama pull`, a new workspace model, a new `OR.` ID) start with it on automatically: OWH sets Open WebUI's *global model default* (Admin Settings › Models, the defaults for all models), which fills in every model that has no setting of its own.
- **Which models are excluded:** the patterns in `config/web-search-exclude.txt` (`OR.*-image`, `OR.*-image-*`, `local-image-*`, `owh-suno-*`). Those models are never edited. They stay off because their own settings have Web Search switched off. If you add an image model that does not match, add a line there.

```
owh-openrouter web-search status            # global default, and per model: own setting, new chat on/off, excluded
owh-openrouter web-search on --dry-run      # what would change
owh-openrouter web-search on                # snapshot, write, verify; a re-run changes nothing
owh-openrouter web-search off               # put back exactly what `on` changed (from its snapshots)
```
Run them in a terminal window (hidden password prompt). `on` also fixes a non-image model whose own settings would keep it off (its own Default Features list without Web Search, or the Web Search capability unticked). If you later turn Web Search off for one model on purpose in its own settings, `on` would turn it back on; leave `on` alone afterwards, or add that model to the exclusion file.

The DB backup taken before the live change is `~/.local/share/open-webui-backups/webui.db.20261202-1427.pre-websearch.bak` (0600; same backup command as in "What was run on the live instance" below).

## Suno style prompts from an MP3
> **New to this?** [`OWH_SUNO-SONGWRITING-MANUAL.md`](OWH_SUNO-SONGWRITING-MANUAL.md) is a plain-language, step-by-step manual for the whole song workflow (Style Writer → Lyric Writer → Suno), written for someone non-technical. This section and the next are the technical reference.

Since Phase 07b (ADR-0029, ADR-0030), the picker has **Suno Style Writer**. Attach one or more songs and it writes the two things Suno's Custom mode asks for: a **Style** phrase and an **Exclude styles** phrase. Google's Gemini 4 Carbon listens to the actual audio (instruments, tempo, vocals, production), not a transcript.

**How to use it**
1. New chat, pick **Suno Style Writer**.
2. Attach an MP3 (paperclip or drag and drop; WAV, FLAC, M4A, OGG and AAC work too), type a short note if you like ("upbeat, for a summer single"), and send. Several files give one blended style.
3. You get a short **Analysis** (since Phase 07c it includes a **Vocal phrasing** line: syllables per bar, rhyme pattern, call-and-response, hook placement, which the Lyric Writer uses), then two code blocks, **Style** and **Exclude styles**, and their character counts. Copy each block into the matching Suno field (Custom mode; Exclude styles is under Advanced Options).
4. Follow up in the same chat to adjust: "darker", "less polished", "give me 3 variations". Follow-ups are text only and cheap: the audio is sent only with the message it was attached to. To have it listen again, attach the file again.

**What it costs:** audio is billed as input tokens at $4.00 per M, plus the written answer at $20.00 per M. Measured on a 3:36 song (2026-12-02): about **6¢ per analysis** (the audio itself is only about 0.6¢ per minute; most of the cost is Carbon's hidden reasoning), **5–10¢ per follow-up** and about 0.5¢ for a message without audio. Upload takes about 20 s (local Whisper) and an answer about 1–1½ minutes.

**What leaves the laptop:** the whole audio file goes to OpenRouter and Google and may be logged or used for training (the account default, ADR-0019 and ADR-0030). Do not attach anything you would not hand to Google. The upload itself also runs the local Whisper transcription, as for any audio file; the transcript stays in Open WebUI and is not sent to Carbon.

**Limits:** 20 MB per file (a 4-minute 320 kbps MP3 is about 10 MB). Suno's Style field takes up to about 1000 characters in current versions and Exclude styles is best kept short; Suno publishes no official limit, so check the counter in Suno's composer (findings §10.6). The writer never names artists, bands or songs and never quotes lyrics.

**Troubleshooting**
| Symptom | Fix |
|---|---|
| "I didn't receive any audio" | You sent a message with no audio attached, or a follow-up. Attach the MP3 to this message. |
| "… is N MB; the limit is 20 MB" | Export a 128 kbps MP3 or trim the song (any audio editor or `ffmpeg -i in.mp3 -b:a 128k out.mp3`). |
| "Convert it to MP3" | The file type is not one the filter sends. Convert it to MP3. |
| Suno Style Writer is missing from the picker | `owh-openrouter suno status` in a terminal window; then `owh-openrouter apply` (if Carbon is missing) and `owh-openrouter suno install`. |
| The answer describes only lyrics | The filter did not run: `suno status` shows whether it is active and attached. Run `suno install`. |

**Tune it:** the instructions are in `config/suno/system-prompt.md` and the filter in `functions/owh_suno_audio.py` (main checkout). After editing either, run `owh-openrouter suno install` in a terminal window: it updates the model and filter in place (snapshot first) and a re-run changes nothing. Edits made in Open WebUI's admin screens are overwritten by the next `install`.

```
owh-openrouter suno status               # filter and both models present, active, not global, match the repo
owh-openrouter suno install --dry-run    # what would change
owh-openrouter suno install              # snapshot, write, verify; needs Carbon and DeepSeek in the model list (run apply first)
owh-openrouter suno remove               # delete both models and the filter (only what OWH made)
```
**Undo:** `owh-openrouter suno remove` (or the full `remove`, which does it first). The live DB backup taken before the change is `~/.local/share/open-webui-backups/webui.db.20261202-2103.pre-suno.bak` (0600; same backup command as in "What was run on the live instance" below).

## Suno lyrics in the same chat
Since Phase 07c (ADR-0032, ADR-0033), the picker also has **Suno Lyric Writer**. Once Style Writer has given you a style, switch the **same chat** to Lyric Writer. It reads the Analysis, Style and Exclude styles from the chat and writes **original** lyrics with you, with Suno section tags, ending in a copy-ready song pack. It runs on DeepSeek v4.1 flash (`OR.deepseek/deepseek-v4.1-flash-1017`).

**How it walks you through (ADR-0034).** One stage per reply, and it waits for you. Every reply starts with a status line such as `Brief ✅ v2 → Pitches ▶ → Lyric · → Rewrites · → Pack ·` (✅ locked, ▶ now, ↺ to redo) and ends with a bold **Next:** line saying what it needs. It moves on only when you approve: **"go"**, "yes", "next", or "pitch 2, go". Answers, corrections and a pitch pick on their own keep it in the same stage, showing the new version and asking again. You can go back at any time: **"back to the brief"**, "back to the pitches", "new pitches", "use draft v2", "start over". It says what stays and what gets redone, and walks forward again from there.

**How to use it**
1. Run Suno Style Writer on your MP3 as above.
2. In the same chat, switch the model picker at the top to **Suno Lyric Writer** and send something like "let's write the lyric".
3. **Stage 0:** it says in one line what it is working from (genre, BPM, vocals, structure, phrasing) and shows the blank **brief** as one code block. **Stage 1:** copy it into your own file (`song-01-brief.md`), answer what you like ("just 1, 2 and 4" is fine) and paste your answers back. It shows brief v1 with what it assumed for the gaps; correct it, or say **"go"**.
4. **Stage 2:** three pitches. Pick one, merge two ("pitch 2 with the hook from 3") or redirect. It restates your pick; say **"go"** to have it write the lyric.
5. **Stage 3:** the full lyric in one block with its syllable targets, a **self-score** (3–5 criteria, 0–100), the weakest lines with reasons, and "These scores are my own judgment, not measurements."
6. **Stage 4:** ask for rewrites ("fix the flagged lines", "darker second verse", "new hook"). Each round shows `before → after` with reasons and the full updated lyric. Say **"back to the brief"**, **"new pitches"** or **"start over"** to go back a stage.
7. **Stage 5:** say **"the pack"**. You get **Lyrics** (for Suno's lyrics field), **Style** and **Exclude styles** (Style Writer's, unchanged unless the lyric needed a change, which it states), a counts line and a short Suno checklist. In Suno: Create → Custom; paste each block into its field; generate two or three takes and **pick by ear**.

Without a style in the chat, it asks you to paste one or run Style Writer first; it does not invent one. If you ask to write the lyric first, it says so and writes the Style from the brief in the pack.

**What it costs:** about 0.3¢ per turn. Your first real session (pick-up, brief, pitches, lyric, four rewrite rounds, pack: eight turns) cost **$0.0226**, and every turn had 0 audio tokens (findings §11.4); with six more rewrite turns the chat's Lyric Writer total was $0.0373 (§11.6). The Style Writer analysis before it is the expensive part (6–14¢).

**What leaves the laptop:** only the chat's text (your messages and the earlier answers, including Style Writer's Analysis) goes to OpenRouter and DeepSeek, under the account default (ADR-0019). **No audio and no transcript:** Lyric Writer has no filter and every capability off, so the earlier MP3 is never re-sent and its local Whisper transcript is never added (shown on the testbed, findings §11.1). It has no web search and accepts no attachments; paste any facts you want into the brief.

**Rules it follows:** original lyrics only, never the reference track's or any existing song's words; no artist, band, song, album or label names in the Lyrics, Style or Exclude styles blocks (reference tracks in your brief are for your ears only); only common Suno section tags (`[Intro]`, `[Verse 1]`, `[Pre-Chorus]`, `[Chorus]`, `[Bridge]`, `[Outro]`, …), short cues such as `[Spoken]` or `[Guitar Solo]` on their own line, backing vocals in parentheses.

**Limits:** Suno publishes no official limits or tag list. Lyric Writer keeps the lyrics under 3,000 characters (aiming for 1,200–2,500 for 2:30–3:30), and Style and Exclude styles under 1,000. These are conservative, unofficial defaults (third-party guides report 5,000 for lyrics in v5/v5.5; findings §11.2), so check Suno's counter. The self-scores are the model's opinion, not syllable counts.

**Troubleshooting**
| Symptom | Fix |
|---|---|
| "I don't see a Suno style yet" | Run Style Writer in this chat first, or paste a Style block. |
| It asks you to repeat the style | The chat's Style Writer answer is missing or was edited away; paste the Style block. |
| Lyric Writer is missing from the picker | `owh-openrouter suno status` in a terminal window; then `owh-openrouter apply` (if `OR.deepseek/deepseek-v4.1-flash-1017` is missing) and `owh-openrouter suno install`. |
| It runs ahead without asking | Say "back to <stage>"; it reopens that stage. The walk-through is a prompt rule, not enforced by code (ADR-0034). |
| A count looks wrong | Ask it to recount, or trust Suno's counter. To check a reply yourself, save it to a file outside the repo and run `uv run python -m tests.helpers.suno_pack reply.md --stage pack --ban "Artist Name"` in the repo. |

**Tune it:** the instructions are in `config/suno/lyric-writer-prompt.md`, and the base model is `LYRIC_UPSTREAM` in `src/owh_openrouter/suno.py` (ADR-0033). After an edit, run `owh-openrouter suno install` in a terminal window. A new base model must be on the allowlist and applied first.

**Undo:** `owh-openrouter suno remove` takes out both Suno models and the filter (or the full `remove`). The live DB backup taken before this change is `~/.local/share/open-webui-backups/webui.db.20261202-2325.pre-lyrics.bak` (0600).

## Add or remove a model
1. Edit `config/openrouter-models.txt` in the main checkout (one OpenRouter ID per line, `#` comments allowed). Find IDs and prices with `owh-openrouter models --search TEXT`.
2. `owh-openrouter models` (unknown IDs are flagged, exit 1), then `owh-openrouter apply --dry-run`, then `owh-openrouter apply`, all in a terminal window. Refresh the browser tab; no restart is needed.
3. Never empty the allowlist: `apply` refuses, because Open WebUI would then list every OpenRouter model and wait up to 10 s on OpenRouter whenever it is offline.

## 1. Install
```
cd /home/nick/Work/OpenWebUI
make install                 # writes ~/.local/bin/owh-openrouter (runs the repo in place, ADR-0010)
owh-openrouter --help
```
Without installing: `uv run --project /home/nick/Work/OpenWebUI owh-openrouter …`.

Run `make install` from the **main checkout**: the launcher hard-codes the directory it was installed from.

**Use a real terminal window.** `set-key`, `apply`, `status` and `remove` read the key or the admin password at a hidden prompt. Without a terminal (for example through Claude Code's `!` prefix) they refuse with exit 3 rather than read a secret that could be echoed. In scripts, use `--from-file` or `--password-stdin`.

## 2. Store the key: `set-key`
Create a **new, dedicated** key on openrouter.ai for Open WebUI. Do not reuse the Claude Code provider key. Any spending limit is yours to set there; OWH does not manage spend (ADR-0018). Keys expire (the live one on 2027-11-13), so rotate before then (§7). Then run:
```
owh-openrouter set-key
```
The key is read at a hidden prompt. The command trims whitespace and rejects control characters (stray arrow keys) or anything that is not `sk-or-v1-` + 64 hex characters. It checks the key live with OpenRouter (`GET /api/v1/key`). Only then does it write `~/.config/owh/openrouter.key` (directory 0700, file 0600, atomic). It prints the first 9 characters, the length, and the key's limit, usage and `expires_at`, and warns when the key expires within 30 days (ADR-0023).
- A different stored key is replaced only after you confirm, or with `--force`.
- `--from-file PATH` reads the key from a 0600 file instead of the prompt.
- Errors: "key rejected" (401), "out of credit or the key's spending limit is reached" (402), "rate limited" (429).

## 3. Choose models: `models`
The allowlist is `config/openrouter-models.txt`, one OpenRouter model ID per line, with `#` comments allowed.
```
owh-openrouter models                     # table of the allowlisted models: ID, name, context, $/M in and out
owh-openrouter models --search claude     # search all ~470 models; * marks the allowlisted ones
owh-openrouter models --json
```
Prices come live from OpenRouter in dollars per million tokens. `free` means a `:free` model, and `variable` means a router. An ID that OpenRouter does not know is flagged, and the command exits 1. An empty allowlist is refused: Open WebUI would then list every model and wait up to 10 s on OpenRouter whenever it is offline.

## 4. Connect: `apply`
```
owh-openrouter apply --dry-run      # show what would change (keys redacted), write nothing
owh-openrouter apply                # asks for the admin e-mail (or --email) and password (hidden)
```
What `apply` does:
1. It checks the allowlist (all IDs known to OpenRouter) and the stored key (live).
2. It signs in to Open WebUI as an admin.
3. It puts OpenRouter in the slot of the unused `https://api.openai.com/v1` entry (R1). A connection with a key or another URL is never overwritten; OWH then appends and says so. The connection gets `prefix_id: "OR"` and `model_ids` = your allowlist.
4. It sets the task model for cloud chats to a local model (`qwen3:4b-instruct`, else `qwen3:8b`), so titles, tags and follow-ups never go to OpenRouter (ADR-0005). It keeps a local task model you already chose. `--task-model ID` picks one.
5. Before the first write, it saves the exact prior values to `~/.local/state/owh/snapshots/<time>.json` (0600). It then writes and re-reads to verify.

Running `apply` again with nothing changed prints "already up to date; nothing written". No restart of Open WebUI is needed: the change is live at once (refresh the browser tab). After you edit the allowlist, `apply` updates the model list in place.

## 5. Check: `status`
```
owh-openrouter status           # asks for the admin password; shows everything
owh-openrouter status --no-login
owh-openrouter status --json
```
`status` shows:
- the Open WebUI version;
- each connection: URL, on or off, prefix, number of allowlisted models, redacted key, and whether it matches the key file;
- the task model, and whether it is local;
- how many OpenRouter and local models the picker lists;
- the OpenRouter key's limit, usage and expiry, with a warning from 30 days before `expires_at` (ADR-0023);
- the number of snapshots.

## 6. Undo: `remove`
```
owh-openrouter remove                    # restore from the earliest snapshot of this Open WebUI
owh-openrouter remove --snapshot FILE    # or a specific one (one step back)
owh-openrouter remove --delete-key       # also delete ~/.config/owh/openrouter.key (asks first; --yes skips the question)
```
`remove` restores only what OWH changed, in this order: the Suno Style Writer model and filter (deleted), the web-search default, then its connection slot, the OpenAI on/off switch and the cloud task model. Connections you added later stay. The snapshot is kept. A second `remove` does nothing. If you delete the key file, also revoke the key on openrouter.ai.

## 7. Rotate the key
Do this before `expires_at` (the live key expires 2027-11-13; `status` warns from 30 days before).
1. Create a new key on openrouter.ai (set its limit there if you want one).
2. In a terminal window: `owh-openrouter set-key` (confirm the replacement), then `owh-openrouter apply`. `apply` saves a new snapshot that holds the **old** key.
3. Check one `OR.` chat, then revoke the old key on openrouter.ai.
4. Delete the snapshots newer than the earliest one in `~/.local/state/owh/snapshots/` (keep the earliest: it is the undo point for `remove`, ADR-0022).

## 8. When OpenRouter is down or out of credit
- **OpenRouter unreachable:** the model list is unaffected (the allowlist means Open WebUI never asks OpenRouter for it); local models work as usual. An `OR.` chat fails at once with "Open WebUI: Server Connection Error" when the connection is refused; an unreachable network can make that one chat wait up to 300 s. Measured in `docs/OWH_FINDINGS.md` §8.3.
- **Key limit reached or credit used up:** OpenRouter answers chats with HTTP 402, and Open WebUI shows the error in the chat (§8.4 of the findings has the exact text). Local models keep working. Raise the limit or add credit on openrouter.ai; `owh-openrouter status` shows `limit_remaining`, and `set-key`/`status` report "out of credit or the key's spending limit is reached" for a 402 on the key check.

## What was run on the live instance (2026-11-13 13:05 CST, Phase 05)
1. `set-key` in a terminal window (the `!` attempt refused; see §1). The key is 0600, separate from `~/.config/ai-provider/openrouter.key`, which was untouched.
2. `make install` from the main checkout.
3. Rehearsal on the testbed with the real key: `owh-testbed.sh up`; `owh-openrouter --webui-url http://127.0.0.1:18080 apply --email owh-test@localhost --password-stdin < ~/.local/state/owh/testbed/admin-password`; one chat on `OR.z-ai/glm-5.3-flash` ("OK", $0.0000077); `remove`; `owh-testbed.sh down`.
4. A consistent DB backup through SQLite's backup API (the live DB is in WAL mode, so a plain `docker cp webui.db` misses recent writes):
   ```
   docker exec open-webui python3 -c "import sqlite3; s=sqlite3.connect('file:/app/backend/data/webui.db?mode=ro',uri=True); d=sqlite3.connect('/tmp/owh-pre.bak'); s.backup(d)"
   docker cp open-webui:/tmp/owh-pre.bak ~/.local/share/open-webui-backups/webui.db.<stamp>.pre-owh.bak && docker exec open-webui rm /tmp/owh-pre.bak
   chmod 600 ~/.local/share/open-webui-backups/webui.db.*.pre-owh.bak
   ```
5. `apply --dry-run`, `apply`, `apply` again (no-op), `status`, all in a terminal window.
6. Checked in the browser: both backends answer from the picker.

**Full restore from that backup** (also discards chats made since): `open-webui-stop`, then `docker run --rm -v open-webui:/data -v ~/.local/share/open-webui-backups:/b alpine sh -c 'cp /b/webui.db.<stamp>.pre-owh.bak /data/webui.db && rm -f /data/webui.db-wal /data/webui.db-shm'`, then `open-webui-start`.

## Troubleshooting
| Symptom | Cause and fix |
|---|---|
| A command exits 3 with "no terminal" | `set-key`, `apply`, `status` and `remove` need a hidden prompt. Run them in a real terminal window, not through the Claude Code `!` prefix (ADR-0020). |
| No `OR.` models in the picker | Run `owh-openrouter status`. If connection 0 is missing or off, run `apply`. Refresh the tab. If you restored the pre-OWH backup, the connection is gone by design. |
| An `OR.` chat fails at once with "Server Connection Error" | OpenRouter is unreachable or the connection is refused. Local models are unaffected (findings §8.3). |
| An `OR.` chat shows HTTP 402 | The key's limit or the account credit is used up. Raise the limit or add credit on openrouter.ai (findings §8.4). |
| `set-key` says "key rejected" (401) | The key is wrong, revoked or expired. Create a new one (§7). |
| `status` warns about expiry | Rotate the key (§7); the live one expires 2027-11-13. |
| `apply` exits 5 | A partial change. Run `owh-openrouter remove`, then `apply` again. |
| The launcher fails after the repo moved | `make install` hard-codes the directory it ran from. Run it again from the main checkout. |
| A new chat starts with Web Search off on a text model | Reload the tab. Run `owh-openrouter web-search status`: if the model is "not as wanted", run `web-search on`. If you combined it with an image model, that is expected. |
| `web-search on` exits 5 | A partial change. Run `owh-openrouter web-search off`, then `on` again. |
| `suno install` exits 5 | A partial change. Run `owh-openrouter suno remove`, then `install` again. |
| `suno install` exits 3 "not made by OWH" | A Function `owh_suno_audio` or model `owh-suno-style-writer` already exists that OWH did not create. Rename or delete it in Open WebUI first. |
| The setup vanished after an Open WebUI upgrade | It should not: it is stored in the volume and survives `open-webui-upgrade` (findings §8.2). Run `status`, then `apply`. |

## Full undo
Do as much as you want, in this order:
1. `owh-openrouter remove`: deletes the Suno Style Writer and Suno Lyric Writer models and the filter (as `suno remove` does), restores the web-search default (as `web-search off` does), then the connection slot, the OpenAI on/off switch and the cloud task model (surgical, ADR-0015). To undo only one part, run `owh-openrouter suno remove` or `owh-openrouter web-search off`.
2. `owh-openrouter remove --delete-key`: also deletes `~/.config/owh/openrouter.key`. Then revoke the key on openrouter.ai.
3. `make uninstall` (from the main checkout): removes `~/.local/bin/owh-openrouter`.
4. Last resort: restore the pre-OWH database backup (see "Full restore" below). This discards chats made since 2026-11-13 12:58 CST.

## Options for every command
| Option | Meaning |
|---|---|
| `--webui-url URL` | default `http://127.0.0.1:8080`; must be on this machine unless `--allow-remote` |
| `--openrouter-url URL` | default `https://openrouter.ai/api/v1`; https unless it is a loopback URL (tests) |
| `--state-dir`, `--config-dir` | default `~/.local/state/owh`, `~/.config/owh` |
| `--timeout S` | seconds per request (default 15) |
| `--json` | machine-readable output (`models`, `status`, `web-search status`, `suno status`) |
| `--email`, `--password-stdin` | admin login for `apply`, `status`, `remove`, `web-search`, `suno`; `--password-stdin` reads one line from stdin (for scripts) |

Global options go **before** the command: `owh-openrouter --webui-url http://127.0.0.1:18080 apply`.

**Exit codes:**
- 0 ok;
- 1 validation (bad key, unknown model, empty allowlist);
- 2 usage;
- 3 refused (remote URL, open permissions, key already stored, no snapshot);
- 4 failed, nothing changed;
- 5 failed after a partial change (run `owh-openrouter remove`, `web-search off` after a failed `web-search on`, or `suno remove` after a failed `suno install`).

## Where things are
| What | Where |
|---|---|
| Key | `~/.config/owh/openrouter.key` (0600), plus Open WebUI's `webui.db` and its backups after `apply` (SECURITY.md) |
| Snapshots | `~/.local/state/owh/snapshots/*.json` (0600; the prior connection config, so the prior key if there was one; the live one holds none, ADR-0022) |
| Action log | `~/.local/state/owh/owh.log` (one line per run, no secrets) |
| Allowlist | `config/openrouter-models.txt` in the repo |
| Web-search image exclusions | `config/web-search-exclude.txt` in the repo |
| Web-search snapshots | `~/.local/state/owh/snapshots/*.json` with `"kind": "web_search"` (0600; the prior global default and each edited model's prior settings, no key) |
| Suno Style Writer | `config/suno/system-prompt.md` (instructions), `functions/owh_suno_audio.py` (audio filter) in the repo; snapshots with `"kind": "suno"` (0600; prior filter and models, no key) |
| Songwriting manual (non-technical) | `docs/OWH_SUNO-SONGWRITING-MANUAL.md` |
| Suno Lyric Writer | `config/suno/lyric-writer-prompt.md` (instructions) and `LYRIC_UPSTREAM` in `src/owh_openrouter/suno.py` (base model); pack linter `tests/helpers/suno_pack.py` |
