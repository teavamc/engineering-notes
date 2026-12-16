# Skill activity controls

I used [Hermes Agent f62d4c15](https://github.com/NousResearch/hermes-agent/tree/f62d4c15b75469fa7724beeb0172493f7a120845) with its test dependencies installed. Copy the three Python files into `tests/tools/` in a disposable checkout, then run from its root.

```sh
python -m pytest -q -s tests/tools/test_{age,preview,reuse}.py
```

I got 8 passes and 5 expected failures against the behavior I propose. The failing cases were `test_age[edit]`, `test_age[support]`, `test_age[batch]`, `test_preview[actual]` and `test_effect[edit]`. The assertions express a hypothesis about which events should count as activity. These are local probes, separate from the upstream test suite.

The age test compares file paths and bytes. The preview test substitutes one deterministic inspection for model inference. Its controls withhold the inspection or selectively suppress accounting during that call. The reuse test reads the persisted generation after two loads under distinct task IDs. No task quality is scored.
