"""Model a dry-run inspection. Scoped mocks isolate the two telemetry updates."""

import json
import pytest
from datetime import datetime, timedelta, UTC
from tests.agent.test_curator import curator_env, _write_skill
from tools import skills_tool as st, skill_provenance as sp


@pytest.mark.parametrize("mode", ["actual", "no-read", "skip-use", "skip-both"])
def test_preview(curator_env, monkeypatch, mode):
    c, u = curator_env["curator"], curator_env["usage"]
    names = ["preview-ops", "control-ops"]
    monkeypatch.setattr(st, "SKILLS_DIR", curator_env["home"] / "skills")
    with monkeypatch.context() as m:
        m.setattr(
            u, "_now_iso", lambda: (datetime.now(UTC) - timedelta(days=365)).isoformat()
        )
        for name in names:
            _write_skill(st.SKILLS_DIR, name)
            u.mark_agent_created(name)
            u.bump_use(name)
            u.bump_patch(name)
            u.set_state(name, "stale")

    def inspect(prompt):
        assert c.CURATOR_DRY_RUN_BANNER in prompt
        token = sp.set_current_write_origin("background_review")
        try:
            with monkeypatch.context() as m:
                if mode in ("skip-use", "skip-both"):
                    m.setattr(u, "bump_use", lambda *a, **kw: None)
                if mode == "skip-both":
                    m.setattr(u, "bump_view", lambda *a, **kw: None)
                if mode != "no-read":
                    result = st._skill_view_with_bump(
                        {"name": names[0]}, task_id="review"
                    )
                    assert json.loads(result)["success"]
        finally:
            sp.reset_current_write_origin(token)
        return dict(
            final="", summary="s", model="", provider="", tool_calls=[], error=None
        )

    def snapshot():
        return [
            [
                u.get_record(name)[k]
                for k in [
                    "state",
                    "use_count",
                    "view_count",
                    "last_reused_patch_generation",
                ]
            ]
            for name in names
        ]

    before = snapshot()
    monkeypatch.setattr(c, "_run_llm_review", inspect)
    c.run_curator_review(synchronous=True, dry_run=True, consolidate=True)
    preview = snapshot()
    counts = c.apply_automatic_transitions()
    print(mode, before, preview, counts, snapshot())
    if mode == "skip-use":
        assert counts["reactivated"] == 1
        return
    assert counts["archived"] == 2
