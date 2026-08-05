"""Keeps the skill and the plugin manifest honest against the code.

The skill runs on other people's machines. Mistakes in it cannot fail locally
by definition, because locally everything it names exists. Hence these tests.
"""
import json
import re
import tomllib
from pathlib import Path

from mockframe.scene import PRESETS, BACKGROUNDS

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "mockframe" / "SKILL.md"
PLUGIN = ROOT / ".claude-plugin" / "plugin.json"
PYPROJECT = ROOT / "pyproject.toml"


def _text():
    return SKILL.read_text(encoding="utf-8")


def _section(text, heading):
    """Everything between a ## heading and the next one.

    Knows nothing about code fences: a line starting with `## ` inside a
    ```-block would end the section early. Harmless for this file, worth
    remembering when extending it.
    """
    m = re.search(r"^## %s\n(.*?)(?=^## |\Z)" % re.escape(heading),
                  text, re.M | re.S)
    assert m, "section '%s' is missing from SKILL.md" % heading
    return m.group(1)


def _code_lines(text):
    """Only lines inside ```-blocks. Prose does not invoke anything."""
    lines, inside = [], False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            inside = not inside
            continue
        if inside:
            lines.append(line)
    return lines


def test_frontmatter_is_complete():
    m = re.match(r"^---\n(.*?)\n---\n", _text(), re.S)
    assert m, "SKILL.md has no frontmatter"
    fm = m.group(1)
    assert re.search(r"^name: *mockframe *$", fm, re.M), \
        "name is missing, or is not mockframe"
    assert re.search(r"^description: *\S", fm, re.M), "description is missing"


def test_no_machine_specific_paths():
    """Regression test for exactly the bug this whole effort fixed."""
    text = _text()
    hits = [p for p in ("/Users/", "~/", "PycharmProjects") if p in text]
    assert not hits, (
        "machine-specific path in SKILL.md: %s. The skill runs on other "
        "people's machines, where it does not exist." % hits)


def test_every_preset_is_documented():
    section = _section(_text(), "Choosing a preset")
    missing = [k for k in list(PRESETS) + list(BACKGROUNDS)
               if "`%s`" % k not in section]
    assert not missing, (
        "not documented in 'Choosing a preset': %s. A mention somewhere else "
        "in the file explains nothing to the agent." % missing)


def test_preset_section_invents_nothing():
    """The other direction: no name in the section the code does not know."""
    known = set(PRESETS) | set(BACKGROUNDS)
    named = set(re.findall(r"`([a-z][a-z-]*)`",
                           _section(_text(), "Choosing a preset")))
    unknown = sorted(named - known)
    assert not unknown, (
        "named in 'Choosing a preset' but absent from the code: %s. That "
        "section is a pure vocabulary list. This test reads any lowercase "
        "backticked word there as a preset or background name; anything else "
        "belongs in another section. Flags with a leading dash are exempt."
        % unknown)


def test_skill_always_calls_through_uvx():
    """Exactly one way to invoke. A bare call would be a second one.

    Only code lines are checked. In prose the tool's name often starts a
    wrapped line without anything being invoked there.
    """
    text = _text()
    assert "uvx mockframe" in text
    for line in _code_lines(text):
        for hit in re.finditer(r"\bmockframe\b", line):
            before = line[:hit.start()].rstrip()
            assert before.endswith("uvx"), (
                "call without uvx in a code line of SKILL.md: %r. On other "
                "people's machines mockframe is not on PATH." % line.strip())


def test_plugin_manifest_is_complete():
    """The plugin version counts independently of the one in pyproject.

    It rises when the text of SKILL.md changes, not when the package gets a
    release. Any moment where both happen to agree is coincidence.
    """
    d = json.loads(PLUGIN.read_text(encoding="utf-8"))

    assert d["name"] == "mockframe"
    # Three parts is a project rule, not a Claude Code requirement: it loads
    # any non-empty string. A suffix like 0.1.0rc1 would make the ordering of
    # two plugin versions ambiguous.
    assert re.match(r"^\d+\.\d+\.\d+$", d["version"]), \
        "version must have three parts (project rule)"
    assert d["description"].strip()
    assert d["license"] == "MIT"


def test_manifest_points_at_the_right_repo():
    """A typo here breaks every install without ever failing locally."""
    d = json.loads(PLUGIN.read_text(encoding="utf-8"))
    expected = "https://github.com/moOritzl/mockframe"

    assert d["homepage"] == expected
    assert d["repository"] == expected


def test_package_name_and_command_match_the_skill():
    """Renaming the package makes every `uvx mockframe` in the skill wrong.

    The skill names the command as a plain string. Change `[project] name` or
    the entry in `[project.scripts]` and nothing notices: locally the editable
    install keeps working, while the skill points at a package that no longer
    exists under that name.
    """
    pp = tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))
    name = pp["project"]["name"]

    assert name == json.loads(PLUGIN.read_text(encoding="utf-8"))["name"], \
        "package name and plugin name have drifted apart"
    assert name in pp["project"]["scripts"], \
        "the package defines no command under its own name"
    assert "uvx %s" % name in _text(), \
        "SKILL.md invokes a different command than the package provides"
