"""Copy into tests/agent/ at f62d4c15 or 53d2c727 and run scripts/run_tests.sh tests/agent/test_skill_visibility.py."""
import pytest
from agent.skills_index_delta import index_entries
from tests.agent.test_skills_index_delta import _agent, _home, _turn, _write_skill, pb


@pytest.mark.parametrize("fresh", [False, True], ids=["retained", "reconstructed"])
@pytest.mark.parametrize("edit", ["add", "remove", "edit-prompt", "edit-announced", "body", "clipped"])
def test_visible_change(tmp_path, monkeypatch, fresh, edit):
    skills = _home(tmp_path, monkeypatch)
    name = "terraform-ops"
    prefix = "Plan infrastructure changes and inspect deployment history before "
    original = prefix + "release." if edit == "clipped" else "Plan infra."
    _write_skill(skills, "docker-ops", "Run containers.")
    if edit not in ("add", "edit-announced"):
        _write_skill(skills, name, original)
    prompt = pb.build_skills_system_prompt()
    agent, history = _agent(tmp_path), []

    def turn():
        return _turn(_agent(tmp_path) if fresh else agent, prompt, history)

    assert turn() == ""
    if edit == "edit-announced":
        _write_skill(skills, name, original)
        assert "terraform-ops: Plan infra." in turn()
        assert turn() == ""

    def row():
        return index_entries(pb.build_skills_system_prompt()).get(name, "").strip()

    before = row()
    file = skills / "devops" / name / "SKILL.md"
    if edit == "remove":
        file.unlink()
    elif edit == "body":
        with file.open("a", encoding="utf-8") as out:
            out.write("Check the last deployment.\n")
    elif edit == "clipped":
        _write_skill(skills, name, prefix + "rolling back.")
    else:
        _write_skill(skills, name, "Diagnose deployment rollbacks.")

    after = row()
    note = turn()
    if edit in ("body", "clipped"):
        assert before == after and after
        assert note == ""
    else:
        assert before != after
        assert (after or "No longer available: terraform-ops") in note
        assert "docker-ops" not in note
    assert turn() == ""
