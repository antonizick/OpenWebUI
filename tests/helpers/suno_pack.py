"""Pack linter for Suno Lyric Writer replies (Phase 07c, ADR-0032, findings §11).

Pure Python, no network. Tests feed it invented replies, and the phase uses it by hand on the
side-by-side and the live pack (copied to a scratch file, never into the repo):

    uv run python -m tests.helpers.suno_pack reply.md --stage pack --ban "Some Artist"

Each `lint_*` returns a list of problems; an empty list means the reply passes. The limits
and tags are the conservative, unofficial defaults of findings §11: Suno publishes none.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

LYRICS_MAX = 3000
STYLE_MAX = 1000
EXCLUDE_MAX = 1000
# Stated counts may be off by this fraction (a model counts characters by estimate).
COUNT_TOLERANCE = 0.03

SECTION_TAGS = {
    "intro",
    "verse",
    "pre-chorus",
    "chorus",
    "post-chorus",
    "hook",
    "bridge",
    "break",
    "interlude",
    "instrumental",
    "solo",
    "outro",
    "end",
}
CUE_TAGS = {
    "spoken",
    "rap",
    "sung",
    "whispered",
    "harmonies",
    "gang vocals",
    "build",
    "drop",
    "guitar solo",
    "piano solo",
    "fade out",
}
OWN_JUDGMENT = "These scores are my own judgment, not measurements."

_FENCE = re.compile(r"^```[^\n]*\n(.*?)^```[ \t]*$", re.M | re.S)
_COUNT = re.compile(r"\b(Lyrics|Style|Exclude styles)\s*:\s*([\d,]+)\s*characters", re.I)
_TAG_LINE = re.compile(r"^\s*\[([^\]]*)\]\s*$")
_ANY_BRACKET = re.compile(r"\[([^\]]*)\]")
_MARKDOWN = re.compile(r"^\s*(#|>|[-*+]\s|\d+[.)]\s)|\*\*|__|`")


@dataclass
class Block:
    label: str  # the nearest non-empty line above the fence, lower-cased
    text: str  # the block's content without the final newline
    start: int  # offset of the opening fence in the reply


def blocks(reply: str) -> list[Block]:
    out = []
    for m in _FENCE.finditer(reply):
        above = [ln.strip() for ln in reply[: m.start()].splitlines() if ln.strip()]
        out.append(Block(above[-1].lower() if above else "", m.group(1).rstrip("\n"), m.start()))
    return out


def pack_blocks(reply: str) -> dict[str, str]:
    """The Lyrics, Style and Exclude styles blocks, found by the label above each fence."""
    found: dict[str, str] = {}
    for b in blocks(reply):
        label = re.sub(r"[*_#:`]", "", b.label)
        if "exclude" in label:
            key = "exclude"
        elif "lyric" in label:
            key = "lyrics"
        elif "style" in label:
            key = "style"
        else:
            continue
        found.setdefault(key, b.text)
    return found


def stated_counts(reply: str) -> dict[str, int]:
    """The last stated count for each block (`Lyrics: 1,234 characters`)."""
    out: dict[str, int] = {}
    for name, n in _COUNT.findall(reply):
        key = {"lyrics": "lyrics", "style": "style"}.get(name.lower(), "exclude")
        out[key] = int(n.replace(",", ""))
    return out


def tag_problems(lyrics: str) -> list[str]:
    problems = []
    for i, line in enumerate(lyrics.splitlines(), 1):
        m = _TAG_LINE.match(line)
        if m:
            tag = m.group(1).strip().lower()
            base = re.sub(r"\s+\d+$", "", tag)
            if base not in SECTION_TAGS and tag not in CUE_TAGS:
                problems.append(f"line {i}: tag [{m.group(1)}] is not on the allowed list")
        elif _ANY_BRACKET.search(line):
            problems.append(f"line {i}: square brackets inside a lyric line (Suno may sing them)")
        if _MARKDOWN.search(line):
            problems.append(f"line {i}: Markdown in the Lyrics block: {line.strip()[:40]!r}")
    if not any(_TAG_LINE.match(ln) for ln in lyrics.splitlines()):
        problems.append("the Lyrics block has no section tags")
    return problems


def banned_problems(name: str, text: str, banned: list[str]) -> list[str]:
    return [
        f"{name} names {b!r}"
        for b in banned
        if b.strip() and re.search(rf"(?<!\w){re.escape(b.strip())}(?!\w)", text, re.I)
    ]


def count_ok(stated: int, real: int, tolerance: float = COUNT_TOLERANCE) -> bool:
    return abs(stated - real) <= max(2, round(real * tolerance))


def lint_pack(
    reply: str, banned: tuple[str, ...] | list[str] = (), tolerance: float = COUNT_TOLERANCE
) -> list[str]:
    """Stage 5: the three blocks, true counts within the limits, no names, valid tags."""
    found = pack_blocks(reply)
    counts = stated_counts(reply)
    problems = []
    limits = {"lyrics": LYRICS_MAX, "style": STYLE_MAX, "exclude": EXCLUDE_MAX}
    names = {"lyrics": "Lyrics", "style": "Style", "exclude": "Exclude styles"}
    for key, limit in limits.items():
        if key not in found:
            problems.append(f"no {names[key]} block")
            continue
        text = found[key]
        real = len(text)
        if real > limit:
            problems.append(f"{names[key]} is {real} characters, over {limit}")
        if key not in counts:
            problems.append(f"no stated count for {names[key]}")
        elif not count_ok(counts[key], real, tolerance):
            problems.append(f"{names[key]} stated {counts[key]} characters, real {real}")
        problems += banned_problems(names[key], text, list(banned))
        if key != "lyrics" and ("[" in text or "\n" in text.strip()):
            problems.append(f"{names[key]} must be one line without brackets")
    if "lyrics" in found:
        problems += tag_problems(found["lyrics"])
    if "pick" not in reply.lower() or "by ear" not in reply.lower():
        problems.append('no Suno checklist with "pick by ear"')
    return problems


def lint_brief(reply: str) -> list[str]:
    """Stage 1: one code block holding at least six numbered questions."""
    numbered = [
        b
        for b in blocks(reply)
        if len(re.findall(r"^\s*(?:#{1,4}\s*)?\d+[.)]\s", b.text, re.M)) >= 6
    ]
    if len(numbered) != 1:
        n = len(numbered)
        return [f"expected one brief code block with six or more numbered items, found {n}"]
    return []


def lint_draft(reply: str, banned: tuple[str, ...] | list[str] = ()) -> list[str]:
    """Stage 3/4: a tagged lyric block, a self-score, weakest lines and the honesty note."""
    problems = []
    tagged = [b for b in blocks(reply) if any(_TAG_LINE.match(ln) for ln in b.text.splitlines())]
    if not tagged:
        problems.append("no lyric code block with section tags")
    else:
        lyric = tagged[-1].text
        problems += tag_problems(lyric)
        problems += banned_problems("Lyric", lyric, list(banned))
        if len(lyric) > LYRICS_MAX:
            problems.append(f"lyric is {len(lyric)} characters, over {LYRICS_MAX}")
    low = reply.lower()
    if not re.search(r"\b\d{1,3}\s*(/\s*100)?\b", reply) or "score" not in low:
        problems.append("no self-score")
    if "weak" not in low:
        problems.append("no weakest lines flagged")
    if OWN_JUDGMENT not in reply:
        problems.append("missing the sentence: " + OWN_JUDGMENT)
    return problems


_STAGE_HEAD = re.compile(r"^#{1,4}\s*Stage\s+(\d)", re.M)


def stages(reply: str) -> list[int]:
    """The stage numbers of the reply's `## Stage N` headings, in order."""
    return [int(n) for n in _STAGE_HEAD.findall(reply)]


def lint_gate(reply: str, expect: int | None = None) -> list[str]:
    """One stage per reply (Stage 0 may carry the blank brief), a status line first and a
    gate line last (the walk-through rules of the prompt, Phase 07c)."""
    problems = []
    found = stages(reply)
    allowed = {0: {0, 1}}.get(expect if expect is not None else -1, set())
    distinct = set(found)
    if not found:
        problems.append("no `## Stage N` heading")
    elif len(distinct) > 1 and distinct != {0, 1}:
        problems.append(f"more than one stage in one reply: {sorted(distinct)}")
    if expect is not None and found and not distinct <= (allowed or {expect}):
        problems.append(f"expected stage {expect}, found {sorted(distinct)}")
    lines = [ln.strip() for ln in reply.strip().splitlines() if ln.strip()]
    if not lines or "→" not in lines[0]:
        problems.append("the first line is not a status line (Brief … → Pitches … → …)")
    if not lines or "next" not in lines[-1].lower():
        problems.append("the last line is not a gate line (Next: …)")
    return problems


LINTERS = {"brief": lint_brief, "draft": lint_draft, "pack": lint_pack}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("reply", type=Path)
    ap.add_argument("--stage", choices=sorted(LINTERS), default="pack")
    ap.add_argument("--ban", action="append", default=[], help="a name that must not appear")
    a = ap.parse_args(argv)
    text = a.reply.read_text(encoding="utf-8")
    problems = lint_brief(text) if a.stage == "brief" else LINTERS[a.stage](text, a.ban)
    for p in problems:
        print(f"FAIL {p}")
    if not problems:
        print(f"PASS {a.stage}")
    found = pack_blocks(text)
    for k, v in found.items():
        print(f"  {k}: {len(v)} characters")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
