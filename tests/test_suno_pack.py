"""The pack linter (tests/helpers/suno_pack.py) on invented replies, good and bad."""

from __future__ import annotations

from tests.helpers import suno_pack as lint

LYRIC = """[Intro]

[Verse 1]
Chalk lines fading on the harbour wall
Every tide takes a little of the names
(take them)

[Chorus]
Keep the lantern lit
Keep the lantern lit for me

[Verse 2]
[Spoken]
Salt in the hinges, the gate never shuts
I count the boats like I count my luck

[Chorus]
Keep the lantern lit
Keep the lantern lit for me

[Outro]
[Fade Out]"""
STYLE = "slow folk rock, 74 BPM, warm baritone, brushed drums, upright bass, wide room reverb"
EXCLUDE = "trap hi-hats, EDM drops, autotune, stadium pop"


def pack(lyrics: str = LYRIC, style: str = STYLE, exclude: str = EXCLUDE, counts=None) -> str:
    n = counts or (len(lyrics), len(style), len(exclude))
    return f"""## Stage 5 · The song pack

**Lyrics**
```
{lyrics}
```
Lyrics: {n[0]:,} characters

**Style**
```
{style}
```
unchanged

**Exclude styles**
```
{exclude}
```
unchanged

Lyrics: {n[0]} characters · Style: {n[1]} characters · Exclude styles: {n[2]} characters

**Suno checklist**
- Create → Custom mode.
- Generate two or three takes and pick by ear: a written description of a take is a note,
  never a verdict.
"""


def test_a_good_pack_passes():
    assert lint.lint_pack(pack(), banned=["Harbour Kings"]) == []
    assert lint.pack_blocks(pack())["style"] == STYLE


def test_wrong_counts_and_limits_fail():
    text = pack(counts=(len(LYRIC) + 200, 10, len(EXCLUDE)))
    problems = "\n".join(lint.lint_pack(text))
    assert f"Lyrics stated {len(LYRIC) + 200} characters, real {len(LYRIC)}" in problems
    assert "Style stated 10" in problems
    long = "a, " * 400
    assert "Style is 1199 characters, over 1000" in "\n".join(
        lint.lint_pack(pack(style=long.strip(), counts=(len(LYRIC), 1199, len(EXCLUDE))))
    )


def test_small_miscount_is_tolerated():
    assert lint.lint_pack(pack(counts=(len(LYRIC) + 3, len(STYLE), len(EXCLUDE)))) == []


def test_banned_names_bad_tags_and_markdown_fail():
    bad_lyric = LYRIC.replace("[Outro]", "[Outro in the style of a ballad]").replace(
        "Every tide", "**Every** tide [softly] Harbour Kings"
    )
    problems = "\n".join(
        lint.lint_pack(pack(lyrics=bad_lyric, style=STYLE + ", harbour kings"), ["Harbour Kings"])
    )
    assert "Lyrics names 'Harbour Kings'" in problems
    assert "Style names 'Harbour Kings'" in problems
    assert "is not on the allowed list" in problems
    assert "square brackets inside a lyric line" in problems
    assert "Markdown in the Lyrics block" in problems


def test_missing_blocks_and_checklist_fail():
    problems = lint.lint_pack("**Lyrics**\n```\n[Verse]\nla la\n```\n")
    assert "no Style block" in problems and "no Exclude styles block" in problems
    assert "no stated count for Lyrics" in problems
    assert 'no Suno checklist with "pick by ear"' in problems
    assert "the Lyrics block has no section tags" in lint.tag_problems("just words")
    assert "must be one line" in "\n".join(lint.lint_pack(pack(style="a,\nb [x]")))


def test_brief_needs_one_numbered_block():
    brief = "## Stage 1 · The brief\n```\n" + "".join(f"{i}. Q{i}\n   A:\n" for i in range(1, 10))
    assert lint.lint_brief(brief + "```\n") == []
    assert lint.lint_brief("1. no block\n2.\n3.\n4.\n5.\n6.\n") != []


def test_draft_needs_score_weak_lines_and_honesty_note():
    good = f"""## Stage 3 · First full lyric
Targets: sung lines 6-8 syllables.
```
{LYRIC}
```
| Criterion | Score |
|---|---|
| Scansion | 78 |
Weakest lines: "Salt in the hinges" (too many stresses).
{lint.OWN_JUDGMENT}
"""
    assert lint.lint_draft(good, ["Harbour Kings"]) == []
    problems = lint.lint_draft("no lyric here")
    assert "no lyric code block with section tags" in problems
    assert "no self-score" in problems and "no weakest lines flagged" in problems
    assert any("own judgment" in p for p in problems)


def test_cli(tmp_path, capsys):
    f = tmp_path / "reply.md"
    f.write_text(pack())
    assert lint.main([str(f)]) == 0
    assert "PASS pack" in capsys.readouterr().out
    assert lint.main([str(f), "--ban", "lantern"]) == 1
    assert "Lyrics names 'lantern'" in capsys.readouterr().out
    f.write_text("```\n1. a\n2. b\n3. c\n4. d\n5. e\n6. f\n```\n")
    assert lint.main([str(f), "--stage", "brief"]) == 0


def test_brief_items_may_be_markdown_headings():
    brief = "```markdown\n" + "".join(f"## {i}. Q{i}\nhint\n\n" for i in range(1, 10)) + "```\n"
    assert lint.lint_brief(brief) == []


GATED = """Brief ✅ v2 → Pitches ▶ → Lyric · → Rewrites · → Pack ·

## Stage 2 · Pitches
1. **Lantern** ...

**Next: Stage 3, the full lyric. Say "go", pick again, or go back to the brief.**"""


def test_gate_one_stage_status_and_next_line():
    assert lint.stages(GATED) == [2]
    assert lint.lint_gate(GATED, 2) == []
    assert lint.lint_gate(GATED) == []
    assert "expected stage 3, found [2]" in lint.lint_gate(GATED, 3)


def test_gate_stage_0_may_carry_the_blank_brief_only():
    ok = (
        "Pick-up ▶ → Brief · → Pitches ·\n## Stage 0 · Pick-up\n## Stage 1 · The brief\n**Next: …**"
    )
    assert lint.lint_gate(ok, 0) == []
    ran_ahead = ok.replace("**Next: …**", "## Stage 3 · First full lyric\n**Next: …**")
    problems = lint.lint_gate(ran_ahead, 0)
    assert "more than one stage in one reply: [0, 1, 3]" in problems


def test_gate_missing_status_heading_and_next_line():
    problems = lint.lint_gate("Here is a lyric.\nEnjoy!")
    assert "no `## Stage N` heading" in problems
    assert any("status line" in p for p in problems)
    assert any("gate line" in p for p in problems)
