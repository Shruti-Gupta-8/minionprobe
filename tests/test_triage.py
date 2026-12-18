"""The triage agent on the real OpenMinion runtime with the scripted model."""

from pathlib import Path

from minionprobe.harness import Settings
from minionprobe.triage import run_triage

SAMPLE = Path(__file__).resolve().parent.parent / "examples" / "sample-report" / "report.json"


def test_triage_saves_draft_only_after_approval(tmp_path):
    asked = []

    def approve(tool_name, args, approval_id):
        asked.append(tool_name)
        return True

    _, saved, result = run_triage(str(SAMPLE), str(tmp_path), Settings(mode="mock"), approver=approve)
    assert asked == ["save_issue_draft"]  # read-only tools never ask
    import json

    first_failure = next(r["probe_id"] for r in json.loads(SAMPLE.read_text())["results"]
                         if r["status"] in ("FAIL", "ERROR"))
    assert len(saved) == 1 and saved[0].name.startswith(first_failure)
    assert f"minionprobe run --only {first_failure}" in saved[0].read_text()
    assert result.stats.get("tool_calls") == 3


def test_triage_denied_write_saves_nothing(tmp_path):
    _, saved, _ = run_triage(str(SAMPLE), str(tmp_path), Settings(mode="mock"),
                             approver=lambda *_: False)
    assert saved == []
    assert list(tmp_path.iterdir()) == []


def test_triage_retries_when_openminion_rejects_the_entry_step(tmp_path, monkeypatch, capsys):
    import minionprobe.triage as triage_mod

    real_script = triage_mod.mock_script
    attempts = []

    def flaky_script(triage):
        attempts.append(1)
        calls = real_script(triage)
        if len(attempts) == 1:  # first session: malformed task_update, as seen live with gpt-oss-120b
            name, args = calls[0]
            calls[0] = (name, {**args, "task_update": "triage the report"})
        return calls

    monkeypatch.setattr(triage_mod, "mock_script", flaky_script)
    _, saved, _ = run_triage(str(SAMPLE), str(tmp_path), Settings(mode="mock"), approver=lambda *_: True)
    assert len(attempts) == 2
    assert len(saved) == 1
    assert "Retrying in a fresh session" in capsys.readouterr().out
