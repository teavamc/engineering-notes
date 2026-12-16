"""On Hermes 7e19c021 copy to tests/tools/ and run scripts/run_tests.sh tests/tools/test_local_attribution.py.

The two orders use separate temporary homes, identical revisions, and distinct task IDs.
Only lifecycle hook delivery is intercepted. The scores below describe exposure, not task quality.
"""
import json

import pytest

from hermes_cli import lifecycle
from hermes_cli.observability.shared_metrics_contract import skill_load_fields
from tests.tools.test_skill_manager_tool import _skill_dir, VALID_SKILL_CONTENT
from tools.skill_manager_tool import skill_manage
from tools.skills_tool import _skill_view_with_bump


@pytest.mark.parametrize("edited", ["body", "reference"])
def test_first_reader(tmp_path, monkeypatch, edited):
    name = "test-skill"
    ref = "references/demo.md"
    loads = []
    monkeypatch.setattr(lifecycle, "has_hook", lambda hook: hook == "on_skill_lifecycle")

    def capture(hook, **facts):
        if hook == "on_skill_lifecycle" and facts["action"] == "loaded":
            loads.append(skill_load_fields(facts))

    monkeypatch.setattr(lifecycle, "invoke_hook", capture)

    def write(which, version):
        if which == "body":
            result = skill_manage("create" if version == 1 else "patch", name,
                                  content=VALID_SKILL_CONTENT + f"Body revision {version}.")
        else:
            result = skill_manage("write_file", name, file_path=ref,
                                  file_content=f"Reference revision {version}.")
        assert json.loads(result)["success"], result

    def read(which, task):
        args = {"name": name}
        if which == "reference":
            args["file_path"] = ref
        result = json.loads(_skill_view_with_bump(args, task_id=f"{edited}-{task}"))
        assert result["success"] and "content" in result
        return result["content"]

    def run(first, second):
        home = tmp_path / first
        monkeypatch.setenv("HERMES_HOME", str(home))
        with _skill_dir(home / "skills"):
            write("body", 1)
            write("reference", 1)
            paths = ("body", "reference")
            old = {key: read(key, f"{first}-prime-{key}") for key in paths}
            loads.clear()
            write(edited, 2)
            seen = []
            for key in (first, second):
                content = read(key, f"{first}-read-{key}")
                if key == edited:
                    assert "revision 2." in content
                else:
                    assert content == old[key] and "revision 2." not in content
                seen.append(content != old[key])
            assert [event["post_patch_state"] for event in loads] == ["reused_after_patch", "no_new_patch"]
            return seen, loads.copy()

    other = "body" if edited == "reference" else "reference"
    changed_first, a = run(edited, other)
    changed_last, b = run(other, edited)
    assert changed_first == [True, False]
    assert changed_last == [False, True]
    assert a == b  # All five projected load fields match, even when exposure reverses.
