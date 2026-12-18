"""End-to-end: run selected probes against the real OpenMinion runtime + mock model."""

from minionprobe.harness import PASS, Settings, run_probes


def test_permission_contract_probes_pass():
    results = run_probes(Settings(mode="mock"), ["PERM-01", "PERM-02", "PERM-03"])
    assert [r.status for r in results] == [PASS, PASS, PASS], [r.actual for r in results]


def test_session_isolation_probe_passes():
    (result,) = run_probes(Settings(mode="mock"), ["SESS-02"])
    assert result.status == PASS, result.actual
