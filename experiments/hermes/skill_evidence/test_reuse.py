"""Load a skill under two task IDs and inspect the reuse generation."""

import json, pytest
from tests.tools.test_skill_manager_tool import _skill_dir, VALID_SKILL_CONTENT as body
from tools.skill_manager_tool import skill_manage
from tools import skill_usage as u
from tools.skills_tool import _skill_view_with_bump as view


@pytest.mark.parametrize("change", ["none", "edit", "real"])
def test_effect(tmp_path, monkeypatch, change):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    name = "test-skill"
    with _skill_dir(tmp_path / "skills"):

        def call(action, **kw):
            r = json.loads(skill_manage(action, name, **kw))
            assert r["success"], r

        call("create", content=body)
        path = tmp_path / "skills" / name / "SKILL.md"
        before = path.read_bytes()
        assert json.loads(view(dict(name=name), task_id="first"))["success"]
        if change == "edit":
            call("edit", content=body)
        if change == "real":
            call("edit", content=body.replace("thing.", "thing twice."))
        assert json.loads(view(dict(name=name), task_id="second"))["success"]
        r = u.get_record(name)
        print(
            change,
            before == path.read_bytes(),
            r["patch_count"],
            r["last_reused_patch_generation"],
        )
        assert bool(r["last_reused_patch_generation"]) == (before != path.read_bytes())
