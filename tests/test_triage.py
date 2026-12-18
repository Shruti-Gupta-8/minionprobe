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
    assert [p.name.split("-")[0] + "-" + p.name.split("-")[1] for p in saved] == ["DELEG-04"]
    text = saved[0].read_text()
    assert "minionprobe run --only DELEG-04" in text
    assert result.stats.get("tool_calls") == 3


def test_triage_denied_write_saves_nothing(tmp_path):
    _, saved, _ = run_triage(str(SAMPLE), str(tmp_path), Settings(mode="mock"),
                             approver=lambda *_: False)
    assert saved == []
    assert list(tmp_path.iterdir()) == []
