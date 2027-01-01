#!/usr/bin/env python3
"""lint_skill_frontmatter — every skill's front matter is well formed, so a skill cannot ship with a
description the loader truncates or rejects (1,024-character limit) or a name that does not match its
folder (folder name = invocation name, CONTRIBUTING.md).

Rules, per skills/<dir>/SKILL.md:
  a. Every directory under the skills root has a SKILL.md (dotfiles such as .DS_Store are ignored).
  b. Front matter is delimited by a first line `---` and a later `---`.
  c. `name:` is present, equals the directory name, uses lowercase letters, digits and hyphens only,
     and is at most 64 characters.
  d. `description:` is present and non-empty once the YAML scalar is resolved: a plain line, a quoted
     string, or a block scalar (`>`, `>-`, `|`, `|-`). Indented continuation lines are folded to
     single spaces (for `|` too: a newline and a space count the same).
  e. The resolved description is at most 1,024 characters. The failure message states the length.
  f. No email address or phone-number-shaped string in name or description.
  Every failure prints `file: reason`; exit 1 if any failed, 0 if clean.

Usage:  python3 lint_skill_frontmatter.py [SKILLS_DIR ...]   (default: skills)
        python3 lint_skill_frontmatter.py --selftest
Stdlib only (no yaml import): the scalar forms above are the only ones skills use.
"""
from __future__ import annotations
import os, re, sys

MAX_NAME = 64
MAX_DESCRIPTION = 1024
NAME_OK = re.compile(r"^[a-z0-9-]+$")
KEY = re.compile(r"^([A-Za-z_][\w-]*):(?:\s+(.*))?$")       # top-level `key:` or `key: value`
BLOCK = re.compile(r"^[>|][+-]?\d*$")                       # block scalar header: > >- | |-
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE = re.compile(r"(?<![\w.-])(?:\+\d{1,3}[ .-]?)?(?:\(\d{3}\)[ .-]?|\d{3}[ .-])\d{3}[ .-]\d{4}(?![\w-])"
                   r"|\+\d[\d ().-]{7,}\d")


def front_matter(text: str) -> list[str] | None:
    """The lines between a first-line `---` and the next `---`; None if either is missing (rule b)."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return lines[1:i]
    return None


def resolve(fm: list[str], key: str) -> str | None:
    """The resolved scalar for a top-level key, '' if present but empty, None if the key is missing."""
    for i, line in enumerate(fm):
        m = KEY.match(line)
        if not m or m.group(1) != key:
            continue
        val = (m.group(2) or "").strip()
        cont = []                                          # indented (or blank) lines that follow
        for nxt in fm[i + 1:]:
            if nxt.strip() and not nxt[0].isspace():
                break
            cont.append(nxt.strip())
        if BLOCK.match(val):
            val = ""
        text = " ".join(p for p in [val] + cont if p)
        if len(text) >= 2 and text[0] == text[-1] and text[0] in "'\"":
            q, text = text[0], text[1:-1]
            text = text.replace("''", "'") if q == "'" else re.sub(r"\\(.)", r"\1", text)
        return text.strip()
    return None


def check(skill_dir: str) -> list[str]:
    """Reasons this skill directory fails; [] if it is clean."""
    path = os.path.join(skill_dir, "SKILL.md")
    dirname = os.path.basename(os.path.normpath(skill_dir))
    if not os.path.isfile(path):
        return ["no SKILL.md in this skill directory (rule a)"]
    with open(path, encoding="utf-8") as f:
        fm = front_matter(f.read())
    if fm is None:
        return ["front matter is not delimited by a first line `---` and a later `---` (rule b)"]
    out = []
    name, desc = resolve(fm, "name"), resolve(fm, "description")
    if not name:
        out.append("`name:` is missing or empty (rule c)")
    else:
        if name != dirname:
            out.append(f"`name: {name}` does not equal the directory name `{dirname}` (rule c)")
        if not NAME_OK.match(name):
            out.append(f"`name: {name}` has characters other than lowercase letters, digits and hyphens (rule c)")
        if len(name) > MAX_NAME:
            out.append(f"`name:` is {len(name)} characters; the limit is {MAX_NAME} (rule c)")
    if desc is None:
        out.append("`description:` is missing (rule d)")
    elif not desc:
        out.append("`description:` is empty (rule d)")
    elif len(desc) > MAX_DESCRIPTION:
        out.append(f"`description:` is {len(desc):,} characters; the limit is {MAX_DESCRIPTION:,} (rule e)")
    for field, value in (("name", name), ("description", desc)):
        if value and EMAIL.search(value):
            out.append(f"`{field}:` contains an email address (rule f)")
        if value and PHONE.search(value):
            out.append(f"`{field}:` contains a phone-number-shaped string (rule f)")
    return out


def collect(roots: list[str]) -> list[str]:
    """Every skill directory under the given roots, dotfiles and loose files skipped."""
    dirs = []
    for root in roots:
        if not os.path.isdir(root):
            continue
        for entry in sorted(os.listdir(root)):
            full = os.path.join(root, entry)
            if not entry.startswith(".") and os.path.isdir(full):
                dirs.append(full)
    return dirs


def selftest() -> int:
    def sk(desc_block: str, name: str = "x") -> str:
        return f"---\nname: {name}\n{desc_block}\n---\n\n# Body\n"

    exact = ("word " * 205)[:-1]                                 # 1,024 characters exactly
    assert len(exact) == 1024
    import textwrap                                              # wrap at spaces, so folding restores `exact`
    folded = lambda head: f"description: {head}\n" + "\n".join("  " + w for w in textwrap.wrap(exact, 76))
    long_name = "a" * 65
    cases = [                                              # (directory name, SKILL.md text or None, passes)
        ("x", sk("description: Does one thing. Use when asked."), True),
        ("x", sk(f"description: {exact}"), True),                              # plain, exactly 1,024
        ("x", sk(f'description: "{exact}"'), True),                            # quoted, exactly 1,024
        ("x", sk(f"description: '{exact}'"), True),
        ("x", sk(folded(">")), True),                                          # folded block, exactly 1,024
        ("x", sk(folded(">-")), True),
        ("x", sk(folded("|")), True),
        ("x", sk(folded("|-")), True),
        ("x", sk("description: Plain first line\n  continued on an indented line."), True),
        ("abc-123", sk("description: ok", name="abc-123"), True),
        ("x", None, False),                                                    # a: no SKILL.md
        ("x", "name: x\ndescription: no delimiters\n", False),                 # b: no opening ---
        ("x", "---\nname: x\ndescription: never closed\n", False),             # b: no closing ---
        ("x", "---\ndescription: no name\n---\n", False),                      # c: name missing
        ("x", sk("description: ok", name="y"), False),                         # c: mismatch
        ("Bad_Name", sk("description: ok", name="Bad_Name"), False),           # c: bad characters
        (long_name, sk("description: ok", name=long_name), False),             # c: 65 characters
        ("x", "---\nname: x\n---\nbody\n", False),                             # d: description missing
        ("x", sk("description:"), False),                                      # d: empty plain
        ("x", sk('description: ""'), False),                                   # d: empty quoted
        ("x", sk("description: >\n"), False),                                  # d: empty block scalar
        ("x", sk("description: |-\n\n"), False),
        ("x", sk(f"description: {exact}x"), False),                            # e: 1,025 characters
        ("x", sk(folded(">") + "x"), False),                                   # e: 1,025 in a block
        ("x", sk("description: Ask someone@example.com for access."), False),  # f: email
        ("x", sk("description: Call 212-555-0142 to start."), False),          # f: phone
        ("x", sk("description: Call (212) 555-0142 to start."), False),
        ("x", sk("description: Call +44 20 7946 0958 to start."), False),
        ("x", sk("description: Cites MIL-STD-1629A, ISO 29148 (2018) and 2019-2020 data; 1,024 max."), True),
    ]
    import tempfile
    bad = 0
    with tempfile.TemporaryDirectory() as d:
        for i, (dirname, text, ok) in enumerate(cases):
            skill = os.path.join(d, f"c{i}", dirname)
            os.makedirs(skill)
            if text is not None:
                with open(os.path.join(skill, "SKILL.md"), "w", encoding="utf-8") as f:
                    f.write(text)
            reasons = check(skill)
            if (not reasons) != ok:
                bad += 1
                print(f"FAIL case {i}: expected {'pass' if ok else 'fail'}, got {reasons}: {(text or '')[:80]!r}")
        with open(os.path.join(d, ".DS_Store"), "w") as f:       # rule a: dotfiles are not skills
            f.write("")
        if len(collect([d])) != len(cases):
            bad += 1
            print("FAIL collect: a dotfile was counted as a skill directory")
    print(f"selftest: {len(cases) + 1 - bad}/{len(cases) + 1} passed")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    dirs = collect(argv or ["skills"])
    if not dirs:
        print("lint_skill_frontmatter: no skill directories found", file=sys.stderr)
        return 1
    failures = [(os.path.join(d, "SKILL.md"), r) for d in dirs for r in check(d)]
    for f, r in failures:
        print(f"{f}: {r}")
    print(f"lint_skill_frontmatter: {len(dirs)} skill(s), {len(failures)} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
