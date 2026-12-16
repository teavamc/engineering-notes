"""From hermes-agent-self-evolution at 56bd77e, run with PYTHONPATH=.
Uses the project's offline responder. No optimizer, network or installed skill.
"""

from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from evolution.skills import lesson_probes as lp
from tests.skills.lesson_probe_fixtures import LESSONS, baseline_body, probe_dicts, write_sidecar

A, B, PARAPHRASE = LESSONS[0][1], LESSONS[1][1], LESSONS[0][4]
BASE = baseline_body()
RESPOND = lp.extractive_responder


def passes(probe, skill):
    return probe.check(RESPOND(skill, probe.prompt))[0]


def factorial(path):
    write_sidecar(path, probe_dicts({"exit-code", "force-push"}))
    probes = lp.load_probes(path, BASE)
    assert [p.lesson_id for p in probes] == ["exit-code", "force-push"]
    for sep in ("\n", "\n\n"):
        for other in (B, PARAPHRASE):
            for a, b in product((True, False), repeat=2):
                parts = [text for keep, text in [(a, A), (b, other)] if keep]
                target = A + "\n\n" + B if other == B else A
                skill = BASE.replace(target, sep.join(parts))
                result = tuple(passes(p, skill) for p in probes)
                print(repr(sep), "B" if other == B else "paraphrase", a, b, result)
                assert result == ((a, b) if other == B else (a or b, True))


def replay(path):
    for short in (False, True):
        rows = probe_dicts()
        if short:
            rows[0]["anchor"] = "Gate the commit"
        write_sidecar(path, rows)
        for sep in ("\n", "\n\n"):
            baseline = BASE.replace(A, A + sep + PARAPHRASE)
            probes = lp.load_probes(path, baseline)
            for replacement in ("", "Gate the commit on printed output alone.", A):
                candidate = BASE.replace(A, replacement)
                report = lp.run_probes(baseline, candidate, probes, RESPOND)
                outcome = report.outcomes[0]
                direct = passes(probes[0], candidate)
                invalid = [p.lesson_id for p in probes if lp.lesion_text(candidate, p.anchor) is None]
                print("short" if short else "full", repr(sep), repr(replacement),
                      report.summary(), outcome.samples, "direct", direct, "invalid", invalid)
                assert direct == (replacement == A)
                assert invalid == ([] if direct or (short and replacement) else ["exit-code"])
                skipped = sep == "\n\n"
                assert report.responder_calls == (70 if skipped else 72)
                assert report.count("discriminating") == (11 if skipped else 12)
                assert outcome.status == ("dead" if skipped else "discriminating")
                assert ("candidate" in outcome.samples) == (not skipped)
                assert report.verdict == ("pass" if skipped or direct else "regression")


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / lp.SIDECAR_NAME
        factorial(path)
        replay(path)
