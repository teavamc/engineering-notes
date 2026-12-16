"""Compare complete skill file trees before and after a write, then run Curator."""

from tests.agent.test_curator import curator_env
from tests.tools.test_skill_manager_tool import _skill_dir, VALID_SKILL_CONTENT as body
from tools.skill_manager_tool import skill_manage
from datetime import datetime, timedelta, UTC
import pytest, json


@pytest.mark.parametrize(
    "change", ["none", "edit", "patch", "real", "support", "batch"]
)
def test_age(curator_env, monkeypatch, change):
    home, c, u = [curator_env[k] for k in ["home", "curator", "usage"]]
    name = "test-skill"
    with _skill_dir(home / "skills"):

        def call(action, **kw):
            r = json.loads(skill_manage(action, name, **kw))
            if change == "patch" and action == "patch":
                assert not r["success"] and "identical" in r["error"]
            else:
                assert r["success"], r

        support = dict(file_path="references/demo.md", file_content="Reference.\n")
        with monkeypatch.context() as m:
            m.setattr(
                u,
                "_now_iso",
                lambda: (datetime.now(UTC) - timedelta(days=365)).isoformat(),
            )
            call("create", content=body)
            u.mark_agent_created(name)
            call("write_file", **support)
            u.bump_use(name)
            u.set_state(name, "stale")

        def tree():
            return {
                p: p.read_bytes()
                for p in (home / "skills" / name).rglob("*")
                if p.is_file()
            }

        before = tree()
        count = u.get_record(name)["patch_count"]
        if change == "edit":
            call("edit", content=body)
        if change == "patch":
            call("patch", old_string="Do the thing.", new_string="Do the thing.")
        if change == "real":
            call("edit", content=body.replace("thing.", "thing twice."))
        if change == "support":
            call("write_file", **support)
        if change == "batch":
            call(
                "write_file",
                operations=[dict(action="write_file", name=name, **support)],
            )
        same = before == tree()
        delta = u.get_record(name)["patch_count"] - count
        result = c.apply_automatic_transitions()
        print(change, same, delta, result)
        assert result["archived"] == int(same)
