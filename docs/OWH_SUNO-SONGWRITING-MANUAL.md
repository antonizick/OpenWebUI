# Making Songs with Suno Style Writer and Suno Lyric Writer

*A plain-language manual. You don't need to know anything about computers, AI or music theory to follow it.*

Last updated: 2026-12-03 18:59 CST (Phase 07c)

---

## 1. What this is

Your Open WebUI (the chat page in your web browser, at `http://localhost:8080`) has two song-writing helpers. You use them one after the other **in the same chat**:

| Helper | What you give it | What it gives you |
|---|---|---|
| **Suno Style Writer** | A song you like the *sound* of (an MP3 file) | A description of that sound, in the two short texts Suno asks for: a **Style** and an **Exclude styles** |
| **Suno Lyric Writer** | Your idea for a song (a few sentences) | **Original** song words with section markers, tidied into a **song pack** that you copy into Suno |

Then **Suno** (the website at suno.com) makes the actual music from the pack. Suno is a separate service with its own account. These helpers only write the text you give it.

**What these helpers can't do:** they don't make music or play anything. Lyric Writer never hears your song: it works only from the written description Style Writer produced. Neither copies another song's words or names artists.

---

## 2. The whole journey on one page

```
 ┌──────────────────────┐     ┌───────────────────────────────────────────────┐     ┌─────────────┐
 │  1. STYLE WRITER     │     │  2. LYRIC WRITER (same chat)                  │     │  3. SUNO    │
 │  attach an MP3       │ ──► │  Brief → Pitches → Lyric → Rewrites → Pack    │ ──► │  paste,     │
 │  get Style + Exclude │     │  (it waits for your "go" at every step)       │     │  generate,  │
 └──────────────────────┘     └───────────────────────────────────────────────┘     │  listen     │
                                                                                     └─────────────┘
```

1. **Get the sound.** New chat, pick **Suno Style Writer**, attach an MP3 and send.
2. **Write the words.** In the *same* chat, switch to **Suno Lyric Writer** and send "Let's write the lyric." It walks you through six small steps and waits for your approval at each one.
3. **Make the song.** Copy the three boxes from the pack into Suno, generate two or three versions and pick the best one by listening.

Expect 20 to 40 minutes for your first song and about 10 to 15 once you know the steps. The whole thing usually costs **under 25 cents**; see section 9.

---

## 3. Words you will see

| Word | What it means here |
|---|---|
| **Style** | One line of comma-separated words describing the sound: genre, mood, speed, instruments, kind of voice. Goes in Suno's style box. |
| **Exclude styles** | One line of things Suno should *avoid* (sounds it tends to drift into that would spoil this style). |
| **Lyrics** | The song's words, with section markers such as `[Verse 1]` and `[Chorus]` on their own lines. Goes in Suno's lyrics box. |
| **Section tag** | A word in square brackets on its own line, such as `[Chorus]`. It tells Suno which part of the song this is. Suno doesn't sing it. |
| **Cue** | A short instruction in square brackets, such as `[Spoken]` or `[Guitar Solo]`. Used sparingly. |
| **Backing vocal** | Words in round brackets at the end of a line, such as `(hold on)`. Suno may sing these as an echo or a second voice. |
| **Brief** | A short form describing your song idea: who is singing, what it is about, the catchy line and so on. |
| **Pitch** | A one-paragraph proposal for how the song could go. You get three to choose from. |
| **Hook** | The catchiest line, usually at the start of the chorus. The part people remember. |
| **BPM** | Beats per minute: how fast the song is. Around 70 is slow, 120 is lively. |
| **Syllables** | The beats in a word: "sun-rise" has two. Lyric Writer counts these so the words fit the rhythm. |
| **Draft** | A version of the lyric. Draft v1 is the first one, v2 is after the first round of changes, and so on. |
| **Song pack** | The final handout: Lyrics, Style and Exclude styles, each in its own box, plus a checklist for Suno. |
| **Take** | One version of the song that Suno generates. The same pack gives different takes each time. |
| **Code block** | A grey box in the chat with a **copy** button in its corner. Everything you need to copy comes in one of these. |

---

## 4. Before you start

You need:
- **Open WebUI** open in your browser (`http://localhost:8080`) and signed in.
- A **reference song** as an audio file (MP3 is best; WAV, FLAC, M4A, OGG and AAC also work). It must be under 20 MB, which covers a normal 4-minute MP3.
- A **Suno account** (suno.com), if you want to turn the result into music.
- Optionally, a **folder for this song** on your computer (for example `Songs/01 Night Bakery/`) to keep the brief and the pack in. See section 10.

**Choosing a reference song.** Pick a song whose *sound* you want: the instruments, the speed, the mood, the kind of singing. Its words don't matter, because they're never used. Tips:
- One clear song works better than a mix of genres. You can attach two or three songs to blend them, but the result is less precise.
- Pick a song with singing if you want singing. An instrumental reference gives an instrumental-sounding style.
- **Privacy:** the whole audio file is sent to Google (through OpenRouter) to be listened to. Don't attach anything private, such as a voice memo or an unreleased recording you wouldn't hand to Google.

---

## 5. Step 1: Get the sound (Suno Style Writer)

1. Click **New Chat** (top left).
2. Click the **model name** at the top of the chat and choose **Suno Style Writer**.
3. Click the **paperclip** (or drag the file onto the chat box) and choose your MP3. Wait until the file shows as attached; it takes about 20 seconds.
4. Optionally, type a short note such as "for an upbeat summer single" or "keep it raw and live". Then press **Send**.
5. Wait about a minute to a minute and a half. You get:
   - **Analysis:** short bullet points about what it heard: genre, era, speed, key, mood, instruments, voice, **vocal phrasing** (how many words per bar, how the lines rhyme, where the catchy line sits), production and the song's structure.
   - **Style:** a box with one line of descriptions.
   - **Exclude styles:** a box with one line of things to avoid.
   - A line with the character counts of the two boxes.

**Adjusting it.** Reply in the same chat in plain words. These follow-ups are cheap because the song isn't sent again:
- "Make it darker." · "Less polished, more live." · "Slower, around 80 BPM." · "Female voice instead." · "Give me 3 variations."

If you want it to listen again (for example after you change the song file), attach the file again.

**You don't need to copy anything yet.** Lyric Writer reads the Style and Exclude styles from the chat, and the final pack repeats them for you.

---

## 6. Step 2: Write the words (Suno Lyric Writer)

### 6.1 Switch helpers in the same chat

1. Stay in the **same chat**. This matters, because it's how Lyric Writer sees the style.
2. Click the **model name** at the top and choose **Suno Lyric Writer**.
3. Type `Let's write the lyric.` and press **Send**.

You can add a rough idea in the same message, for example:

> Let's write the lyric. Rough idea: a night-shift baker who has never once seen a sunrise and wants one morning off. Keep it clean.

That idea becomes material for the brief. Lyric Writer still shows you the brief to approve before it writes anything.

**Don't attach files to Lyric Writer.** It doesn't accept them. If you have text you want it to use (an earlier brief, notes, a few lines you've written), paste it into the message.

### 6.2 How it talks to you: the top line and the bottom line

Every Lyric Writer reply has the same frame.

**The top line** shows where you are in the journey:

```
Brief ✅ v2 → Pitches ▶ → Lyric · → Rewrites · → Pack ·
```

| Mark | Meaning |
|---|---|
| ✅ | Done and agreed (with its version, such as v2) |
| ▶ | The step you are on now |
| · | Not done yet |
| ↺ | Has to be redone because you changed something earlier |

**The bottom line** is bold and starts with **Next:**. It tells you what it needs from you to move on, for example:

> **Next: Stage 3, the full lyric from this direction. Say "go", or pick again, or go back to the brief.**

**The rule that matters most: it moves forward only when you say so.** Say **"go"**, "yes", "next" or "looks good, continue". Anything else (an answer, a correction, a question, a pitch number on its own) keeps it in the same step: it shows the updated version and asks again. So you can take as many tries as you like at each step.

### 6.3 Stage 0: Pick-up

Its first reply says in one line what it's working from, for example:

> Working from: indie folk · 92 BPM · warm female alto, sung, close-miked · Verse · Chorus · Verse · Chorus · Bridge · Chorus · short lines, rhyme on every second line, hook first line of chorus

Below that is the **blank brief**: a box with nine short questions. Items 7 to 9 are already filled in from the Analysis.

If you see *"I don't see a Suno style yet"*, there's no style in this chat. Either go back to Step 1 in this chat, or paste a Style line you saved earlier. (If you really want to write the words first and decide the sound later, say "lyric first, style later": it will write a Style from your brief at the end and tell you it did.)

### 6.4 Stage 1: The brief (the most important five minutes)

Click **copy** on the brief box. You can paste it into a text file to keep (`song-01-brief.md`), or answer straight in the chat. Write your answers under each question and send them back. **Rough answers are fine**: answering only 1, 2 and 4 is enough, and you can say "you decide" for the rest.

What each question is really asking, with an invented example:

| # | Question | Weak answer | Strong answer |
|---|---|---|---|
| 1 | **Who sings it:** a person, their situation, and something they want but can't have | "A singer who is sad" | "A night-shift baker, twelve years on nights, who has never seen a sunrise and wants one morning off." |
| 2 | **The one idea:** one sentence a stranger gets in five seconds | "Life, work, time, dreams and love" | "You can feed a whole town and still miss the morning." |
| 3 | **The catchy line (hook):** about 6 to 8 syllables, rough is fine | (blank) | "Save me one sunrise" |
| 4 | **Length and feel:** how long, plus two or three songs you like and *one* thing from each | "Normal length" | "About 3 minutes. Song A for the warm voice; Song B for the slow build in the last chorus." |
| 5 | **What it is not:** three things to avoid | (blank) | "Not a love song. Not self-pity. Not a bakery pun." |
| 6 | **The device:** one object or image that appears early and pays off at the end | (blank) | "The oven timer: it rings in verse 1 and is silent in the last chorus." |
| 7 | **Language and point of view** | (pre-filled) | Check it: "I" (first person) or "she" (third person)? |
| 8 | **Explicit or clean** | (blank) | "Clean." |
| 9 | **Verse delivery:** sung, rapped or spoken | (pre-filled) | Check it matches what you want. |

**Why items 1 and 2 matter most.** A song about *a specific person who wants something* almost always beats a song about a topic. "Who sings it" gives the words a voice; "the one idea" keeps every verse pointing the same way. If item 2 needs two sentences, you probably have two songs.

**Song names in item 4 stay private to the brief.** They help Lyric Writer understand what you mean, but it never puts artist or song names into the lyrics or the Suno boxes.

It answers with **brief v1**: your answers filled in, plus a numbered list of **Assumptions** (the gaps it filled). Read the assumptions: that's where it guessed. Correct anything in plain words ("assumption 2 is wrong, she's not bitter, she's amused"), and it shows brief v2. When it reads right, say **"go"**.

### 6.5 Stage 2: Three pitches

You get three different ways the song could go. Each has a **title**, the idea in one line, a draft **hook** and a **structure sketch** such as `Intro 4 · Verse 1 16 · Chorus 8 · …` (the numbers are bars of music, which sets roughly how long each part is).

You can:
- **Pick one:** "pitch 2".
- **Merge two:** "pitch 2, but with the hook from pitch 3".
- **Redirect:** "none of these; make it funnier" or "new pitches".

It then restates the direction in two or three lines and waits. Say **"go"** to have it write the full lyric. (Saying "pitch 2, go" in one message picks *and* approves.)

**How to choose:** read the three hooks out loud. Pick the one you'd still want to sing on the tenth listen.

### 6.6 Stage 3: The first full lyric (draft v1)

You get:
1. **Targets:** two or three lines saying how many syllables each line should have to fit the speed and the singing style. You can skip this.
2. **The lyric**, in one box, exactly as it will go into Suno.
3. **A self-score:** a small table of 3 to 5 things (such as "fits the rhythm", "hook strength", "imagery") scored 0 to 100 with a reason each.
4. **The weakest lines:** three to five lines it thinks are weakest, with why, and a suggestion.
5. The sentence *"These scores are my own judgment, not measurements."* Take them as a second opinion, not a grade.

**How to read a lyric that isn't sung yet:**
- **Say it out loud** at the song's speed, or tap your foot. Lines that make you stumble will make Suno stumble.
- **Does the chorus come back the same each time?** Repeated hooks are what make a song catchy.
- **Does every verse belong to the person from brief item 1?**
- **Would you say each line in real life?** Clichés ("heart of gold", "fire in my soul") are the usual weak spots.

### 6.7 Stage 4: Rewrites (as many rounds as you like)

Ask for changes in plain words. Each request is one round. You get every changed line as **before → after** with a reason, then the full new lyric (draft v2, v3…) and a fresh score.

Requests that work well, because they're specific:
- "Fix the weakest lines you flagged."
- "The second verse is too sad; make it wry."
- "The hook is too long to sing; get it under 6 syllables."
- "Swap 'heart' and 'soul' for something you could photograph."
- "Make verse 2 show the oven timer again."
- "The bridge should be the first time she speaks to someone directly."
- "Shorter overall: I want it under 2:45."

Requests that work badly, because they're vague: "make it better", "more emotional", "make it pop". If you can't say what's wrong, ask: "What are the two biggest problems with this draft?"

If a request would break the brief (for example, changing who's singing), it tells you and asks before doing it.

### 6.8 Stage 5: The song pack

When you're happy, say **"the pack"**. It uses the latest draft unless you name another ("the pack from draft v2").

You get, in this order:
1. **Lyrics:** a box with the final words and section tags, and its character count.
2. **Style:** Style Writer's line, either `unchanged` or with a `changed:` note saying what changed and why (for example, a spoken verse needs a word about it in the style).
3. **Exclude styles:** likewise.
4. One line with all three character counts.
5. A short **Suno checklist**.

**Save the pack.** Copy all three boxes into a text file in your song folder (`song-01-pack.md`), so you can come back to them without the chat.

### 6.9 Changing your mind and going back

You can go back to any earlier step at any time. Say it plainly:

| Say | What happens |
|---|---|
| "back to the brief" | Reopens the brief. The later steps get ↺ and are redone, one at a time, with your "go" each time. |
| "change the brief: she's a he" | Reopens the brief with that change already applied. |
| "back to the pitches" / "new pitches" | Reopens the pitches (the same three, or three new ones). |
| "use draft v2 instead" | Goes back to that exact earlier version and continues from it. |
| "start over" | Starts from the blank brief (the style stays). |

It tells you in a line or two what it keeps (for example, the hook, if it still fits) and what has to be redone.

---

## 7. Step 3: Make the song in Suno

Suno's screens change from time to time, so the names below may differ slightly.

1. Go to suno.com and sign in.
2. Click **Create** and switch to **Custom** mode (not the simple one-line mode).
3. Copy the **Lyrics** box from the pack into Suno's **Lyrics** field.
4. Copy the **Style** box into the **Style of Music** (style) field.
5. Copy the **Exclude styles** box into **Exclude styles**. It's usually under *More options* or *Advanced options*.
6. Type a **title** of your own.
7. Click **Create** (generate). Make **two or three takes**.
8. **Listen to every take all the way through, and pick by ear.** A written description of a take ("this one is better") is only a note; your ears decide.

### What to listen for

| Check | If it's wrong |
|---|---|
| Does it sound like the reference song's *world* (instruments, speed, mood)? | Back to Style Writer in the same chat: "less X, more Y", then ask Lyric Writer for "the pack" again with the new style. |
| Is the voice the right kind (male/female, sung/rapped)? | Tell Style Writer "female alto vocal" (or whatever you want) so it's in the Style line. |
| Do the words fit the rhythm, or are some lines rushed or crammed? | Back to Lyric Writer: "verse 2 is rushed in Suno; cut each line by 2 syllables." |
| Is any word mispronounced? | Ask Lyric Writer to swap the word, or spell it the way it sounds (for example `live` → `liv`). |
| Did Suno *sing* a section tag, such as "chorus"? | Make sure each tag is alone on its own line, in square brackets, and spelled exactly as in the pack. |
| Is the structure wrong (a missing chorus, an early ending)? | Generate again first, because takes vary a lot. If it keeps happening, ask Lyric Writer to shorten the lyric. |
| Does it run too long or too short? | Ask Lyric Writer: "trim to about 2:30" or "add a second pre-chorus". |

Generating a few takes is normal. If none is close after four or five, change one thing (style or lyric), not both.

---

## 8. Phrases to keep handy

| You want to… | Say |
|---|---|
| Approve and move on | **"go"** (or "yes", "next") |
| Answer the brief partly | "1: …, 2: …, 4: …, you decide the rest" |
| Fix the brief | "assumption 3 is wrong: …" |
| Pick a pitch and continue | "pitch 2, go" |
| Combine pitches | "pitch 1 with the hook from pitch 3" |
| Get new ideas | "new pitches" |
| Improve the lyric | "fix the weakest lines" / "rewrite the chorus to …" |
| Go back | "back to the brief" / "back to the pitches" / "use draft v2" / "start over" |
| Finish | **"the pack"** |
| Change the sound | switch back to **Suno Style Writer** in the same chat: "darker, slower" |
| Write words without a reference song | "lyric first, style later" |

---

## 9. What it costs and where your words go

**Cost** (paid from the OpenRouter account, measured in December 2026):
- **Style Writer listening to a song:** roughly 6 to 15 cents. This is the expensive part.
- **Style Writer follow-ups** without a new file: a few cents each.
- **Lyric Writer:** about a third of a cent per reply. A whole session (brief to pack, with several rewrites) measured **2 to 4 cents**.
- **Suno** charges separately, with its own credits or plan.

**Where things go:**
- **The song you attach** goes to OpenRouter and Google so it can be listened to. It may be stored or used for training under the account's settings, so only attach music you are comfortable sharing.
- **Lyric Writer** sends only the chat's text (your messages and the earlier replies) to OpenRouter and DeepSeek. It never sends the audio.
- Neither helper searches the web.

---

## 10. Good habits

- **One chat per song.** Rename the chat to the song's working title (click the chat's name in the sidebar), so you can find it again.
- **Keep a song folder** with `brief.md` (your answers) and `pack.md` (the three boxes). Then you can start a new chat later, paste the Style and brief, and carry on.
- **Spend your effort on brief items 1 and 2.** A clear singer and a one-sentence idea fix more problems than any rewrite round.
- **Read it out loud before you go to Suno.** It's free; Suno takes credits.
- **Change one thing at a time** when a Suno take is wrong, so you know what helped.
- **Keep the words yours.** The helpers write original lyrics and refuse to copy existing songs. Don't paste someone else's lyrics in and ask for "something like this". Check Suno's terms for what your plan lets you do with the songs.

---

## 11. When something goes wrong

| What you see | What to do |
|---|---|
| Style Writer: "I didn't receive any audio" | The file wasn't attached to *this* message. Attach it again and send. |
| Style Writer: "… is N MB; the limit is 20 MB" | Use a smaller MP3 (128 kbps), or ask the technical helper to shrink it. |
| Style Writer: "Convert it to MP3" | That file type isn't supported; convert it to MP3. |
| Lyric Writer: "I don't see a Suno style yet" | Run Style Writer in this chat first, or paste a Style line. |
| Lyric Writer jumped ahead without asking | Say "back to the brief" (or whichever step). It reopens it. |
| It asks the same question twice, or seems lost | Paste your latest brief and say "this is brief vN, continue from here". |
| A character count looks wrong | Ask it to recount, or trust Suno's own counter. |
| Suno says the lyrics are too long | Ask Lyric Writer: "trim the lyric under 2,500 characters". |
| Either helper is missing from the model list | Ask the technical helper (section 12). |
| The chat page doesn't load at all | Open WebUI isn't running. Ask the technical helper. |

---

## 12. For the technical helper

Everything here is managed by the `owh-openrouter` command in the OWH repository; see [`OWH_USER-GUIDE.md`](OWH_USER-GUIDE.md), sections "Suno style prompts from an MP3" and "Suno lyrics in the same chat".

```
owh-openrouter suno status     # both helpers present, active, matching the repo
owh-openrouter suno install    # (re)install or update both helpers; snapshot first; a re-run changes nothing
owh-openrouter suno remove     # take both helpers and the audio filter out again
```

- The instructions each helper follows are in `config/suno/system-prompt.md` (Style Writer) and `config/suno/lyric-writer-prompt.md` (Lyric Writer). Edit them there, then run `suno install`.
- The Lyric Writer's base model is DeepSeek v4.1 flash, set by `LYRIC_UPSTREAM` in `src/owh_openrouter/suno.py` (ADR-0033). The step-by-step walk-through is ADR-0034.
- To check a saved pack, run `uv run python -m tests.helpers.suno_pack pack.md --stage pack` from the repo.
- Suno publishes no official tag list or length limits. The limits used here (lyrics under 3,000 characters, Style and Exclude under 1,000) are cautious defaults; see `OWH_FINDINGS.md` §11.2.
