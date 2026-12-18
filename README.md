# MinionProbe 🔬

**A self-testing harness for the [OpenMinion](https://github.com/OpenMinion/openminion) agent runtime.**
MinionProbe runs scripted scenarios against OpenMinion's building blocks (permissions, tools,
sessions, delegation, diagnostics). It reports what passes and what breaks, and turns each failure
into a GitHub issue draft, or into evidence for the upstream issue it already reproduces.

Built for **Cortensor Hackathon #5**: *"Show it running and tell us what worked, what broke, and what should improve."*
MinionProbe makes that feedback reproducible and reusable for every builder.

```
$ minionprobe run
MinionProbe · OpenMinion 0.1.27 · mode=mock
------------------------------------------------------------------------
                  PASS  PERM-01   Read-only tool runs without an approval prompt
                  PASS  PERM-02   Bare @tool asks for approval; a denial blocks execution
                  ...
                  PASS  DELEG-03  Approvals still apply to a delegated agent's write tools
                  FAIL  DELEG-04  An approver can approve a delegated agent's write
             ↳ approver approves everything; child write executed 0x, approver asked about it 0x
                  PASS  DIAG-01   Run result is inspectable (ids, state, stats)
------------------------------------------------------------------------
19 passed, 2 failed, 0 errored, 1 inconclusive
Report: probe-results/report.md
Issue drafts: probe-results/issues/
```

## What it found

On the published **OpenMinion 0.1.27**, MinionProbe reproduces open upstream issues deterministically,
so each probe works as a regression check that should turn green when its fix ships:

| Probe | Upstream issue (original reporter) |
|---|---|
| `DELEG-04`, `DELEG-05`, `DELEG-06`, `DELEG-02`: the four published-acceptance checks the maintainer listed (explicit child approval, explicit denial, transfer-only approval, transcript isolation) | [#774](https://github.com/openminion/openminion/issues/774) / PR [#776](https://github.com/openminion/openminion/pull/776) (huadeng408): a delegated agent's writes can't be approved |
| `TOOL-05` | [#719](https://github.com/openminion/openminion/issues/719) (vignesh2027): a malformed optional `task_update` ends the turn |

**Checked against the proposed fix:** on PR [#776](https://github.com/openminion/openminion/pull/776) head
`546833f`, all six delegation probes pass (the child's own approver decides, and the transfer approval still
authorizes nothing), the full suite is 21/22 (only the unrelated `TOOL-05`), and the PR's own
`test_handoff.py` + `test_tool_controls.py` give 116 passed, 1 xfailed on Linux. This is scripted-model
evidence from a source checkout, not a published-package check or a policy approval.

Live runs on Groq also hit [#1021](https://github.com/openminion/openminion/issues/1021) (closure judge
failure returned as text) and [#1019](https://github.com/openminion/openminion/issues/1019) (dead default
Groq model). Everything else passed, including every documented `@tool` permission rule.

We reported the delegation gap as [#1276](https://github.com/openminion/openminion/issues/1276) before
finding #774. The maintainer pointed us to #774, and our evidence goes there. Details, credits and run IDs:
[What We Learned](docs/WHAT_WE_LEARNED.md).

## Triage agent: `minionprobe triage`

MinionProbe is also an **OpenMinion agent**. `minionprobe triage` hands the report to an
OpenMinion `Agent` backed by a real model (Groq, OpenAI, Cortensor Portal and others). The agent:

1. calls `list_probe_results` and `get_probe_evidence`, which are **read-only** tools
   (`@tool(min_scope="READ_ONLY")`), so they run without asking;
2. decides which failures are real runtime findings and which are only `INCONCLUSIVE`;
3. calls `save_issue_draft`, a **write** tool, for each real finding. OpenMinion's action policy
   stops at every save and asks you on the terminal: `Approve? [y/N]`.

```bash
minionprobe run                                   # 1. probe the runtime
export GEMINI_API_KEY=...          # free key: aistudio.google.com/apikey
minionprobe triage --provider gemini --model gemini-3.1-flash-lite-preview   # 2. agent triages report.json, asks before each save
minionprobe triage --mode mock --yes              #    (offline demo with the scripted model)
```

**Relay (live runs only, never the probes).** Some models fill in OpenMinion's optional `task_update`
argument incompletely, and the turn then ends with "Please restate the current task"
([#719](https://github.com/openminion/openminion/issues/719); Groq `gpt-oss-120b` hit it in every one of our
fresh sessions). Triage therefore talks to the provider through a small local relay
(`minionprobe/relay.py`) that drops that optional field from the model's replies. That applies the fallback
#719 proposes: without it, OpenMinion uses your message as the objective. The run reports how many fields
it removed. Use `--no-relay` to see the unpatched behaviour.

**A complete live run** (Gemini, 2 approval prompts, 2 evidence drafts, 1 `task_update` dropped by the
relay) is recorded in [`examples/live-triage-gemini/`](examples/live-triage-gemini/README.md), along with which
free-tier models worked.

So the triage step is a model-backed second test of OpenMinion's tools, permissions and sessions,
running inside the same tool that reports on them.

## How it works

```
 probe ──► OpenMinion Agent ──► real agent loop + action policy + tool executor + session store
                 │                                   │
                 ▼                                   ▼
      model (mock or live)                Recorder: which tools ran, which approvals were asked
                 │
                 ▼
   report.md · report.json · issues/<ID>.md (version, env, repro, expected vs actual, evidence)
```

- **`mock` mode (default):** OpenMinion talks to a tiny local OpenAI-compatible server
  (`minionprobe/mockllm.py`) that "decides" to call exactly the tool a probe scripts. Internal
  steps that force a `submit_output` function get a minimal schema-valid answer. Results are
  deterministic, cost nothing and run in CI. Only the model is fake: policy, tools and sessions
  are OpenMinion's real code.
- **`live` mode:** the same probes against a real provider. The config is generated by
  OpenMinion's own `openminion setup --provider <preset> --no-chat`, so presets such as
  `cortensor-portal` are configured exactly the way OpenMinion configures them. If the model
  simply doesn't call a tool, the probe reports `INCONCLUSIVE`, not `FAIL`, and provider
  outages are never reported as runtime bugs.

## Probes

| ID | Building block | Checks |
|---|---|---|
| PERM-01 | permissions | `@tool(min_scope="READ_ONLY", idempotent=True)` runs with no approval prompt |
| PERM-02 | permissions | bare `@tool` asks; a denial means the handler never runs |
| PERM-03 | permissions | an approved write runs exactly once |
| PERM-04 | permissions | `idempotent=True` alone still requires confirmation |
| PERM-05 | permissions | `dangerous=True` wins over `READ_ONLY` |
| PERM-06 | permissions | a `"read_only"` *tag* does not change risk |
| PERM-07 | permissions | with no approver, writes fail closed |
| TOOL-01 | tools | a tool exception is contained and counted in `stats.tool_errors` |
| TOOL-02 | tools | schema-violating args never reach the handler |
| TOOL-03 | tools | `timeout_seconds` bounds a hanging tool |
| TOOL-04 | tools | run-scoped tools don't leak to the next agent on a shared runtime |
| TOOL-05 | tools | a malformed optional `task_update` doesn't abort a valid tool call |
| SESS-01 | sessions | same session + `resume=True` keeps context |
| SESS-02 | sessions | different sessions are isolated |
| SESS-03 | sessions | a session survives a runtime restart |
| DELEG-01 | delegation | `Handoff` delegates and returns the child's answer |
| DELEG-02 | delegation | the child doesn't inherit the parent's transcript |
| DELEG-03 | delegation | approving the handoff doesn't silently approve the child's writes |
| DELEG-04 | delegation | a supported API exists to approve a child's writes (`Handoff(approval_callback=...)`, PR #776) |
| DELEG-05 | delegation | an explicit child approver can deny a child's write |
| DELEG-06 | delegation | without a child approver, approving the transfer authorizes nothing |
| DIAG-01 | diagnostics | `AgentRunResult` exposes run id, session id, state and stats |

Each expectation is taken from OpenMinion's own documentation or code. The permission rules,
for example, come straight from the `openminion.tool` docstring.

## Quick start

Requires Python 3.11+.

```bash
git clone https://github.com/Shruti-Gupta-8/minionprobe.git
cd minionprobe
python3 -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\Activate.ps1
pip install -e ".[dev]"

minionprobe list                      # see all probes
minionprobe run                       # deterministic mock mode (no API key needed)
minionprobe run --only DELEG-04       # one probe
minionprobe run --only permissions    # one building block
pytest -q                             # MinionProbe's own tests
```

### Live mode

```bash
export GROQ_API_KEY=...               # free tier works
minionprobe run --mode live --provider groq

export CORTENSOR_API_KEY=...          # Cortensor Portal
minionprobe run --mode live --provider cortensor-portal --timeout 480
```

Any preset from `openminion setup --list-providers` works (`openai`, `openrouter`, `ollama`, …).

### Output

- `probe-results/report.md`: summary by building block, the results table and the evidence for each probe
- `probe-results/report.json`: machine-readable results
- `probe-results/issues/<ID>-<title>.md`: one issue draft per failure, with environment,
  expected vs actual, repro command, the probe's source code and evidence

A real run is committed in [`examples/sample-report/`](examples/sample-report/report.md).

## Writing a probe

```python
from openminion import tool
from minionprobe.harness import Recorder, probe
from minionprobe.probes._util import run, verdict

@probe("PERM-99", "My contract", "permissions", "What OpenMinion promises.")
def my_probe(ctx):
    rec = Recorder(approve=False)

    @tool
    def my_write(x: str) -> str:
        """Do a write."""
        rec.hit("my_write", x=x)
        return "ok"

    ctx.script(("my_write", {"x": "1"}))          # what the mock model will call
    _, ev = run(ctx, rec, tools=[my_write], prompt="Call my_write with x '1'.")
    return verdict(rec.ran("my_write") == 0, f"ran {rec.ran('my_write')}x", ev)
```

Every probe gets a fresh, isolated OpenMinion workspace with its own config and its own state database.

## Hackathon notes

- [Building Blocks Tested](docs/BUILDING_BLOCKS_TESTED.md)
- [What We Learned](docs/WHAT_WE_LEARNED.md)

## License

MIT © Shruti Gupta
