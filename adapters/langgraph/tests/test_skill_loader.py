import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from skill_loader import discover_skills, make_skill_tools, skills_index_prompt  # noqa: E402

REPO_SKILLS = Path(__file__).resolve().parents[3] / "skills"


@pytest.fixture
def tmp_skills(tmp_path):
    d = tmp_path / "demo-skill"
    (d / "references").mkdir(parents=True)
    (d / "SKILL.md").write_text(
        '---\nname: demo-skill\ndescription: "Use for demos: quoted, with colon"\n---\n\n# Demo\nDo the thing.\n'
    )
    (d / "references" / "extra.md").write_text("extra notes")
    (tmp_path / "secret.txt").write_text("outside the skill")
    return tmp_path


def test_discover_and_parse(tmp_skills):
    skills = discover_skills(tmp_skills)
    s = skills["demo-skill"]
    assert s.description == "Use for demos: quoted, with colon"
    assert s.body.startswith("# Demo")
    assert s.resources() == ["references/extra.md"]


def test_index_prompt_has_descriptions_not_bodies(tmp_skills):
    p = skills_index_prompt(discover_skills(tmp_skills))
    assert "demo-skill: Use for demos" in p
    assert "Do the thing" not in p


def test_path_traversal_blocked(tmp_skills):
    s = discover_skills(tmp_skills)["demo-skill"]
    assert s.read_resource("references/extra.md") == "extra notes"
    with pytest.raises(FileNotFoundError):
        s.read_resource("../secret.txt")


def test_repo_skills_load():
    skills = discover_skills(REPO_SKILLS)
    assert {"homeserver", "humanizer", "interview-question-generator"} <= set(skills)
    for s in skills.values():
        assert s.body.strip() and not s.body.lstrip().startswith("---")


def test_langchain_tools(tmp_skills):
    pytest.importorskip("langchain_core")
    load_skill, read_file = make_skill_tools(discover_skills(tmp_skills))
    out = load_skill.invoke({"name": "demo-skill"})
    assert "Do the thing" in out and "references/extra.md" in out
    assert "Unknown skill" in load_skill.invoke({"name": "nope"})
    assert read_file.invoke({"name": "demo-skill", "path": "references/extra.md"}) == "extra notes"
    assert "not a file" in read_file.invoke({"name": "demo-skill", "path": "../secret.txt"})
