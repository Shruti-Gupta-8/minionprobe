# What We Learned

Feedback from building MinionProbe against OpenMinion **0.1.27** (the published package).

**Status note.** Before filing anything we should have searched the tracker. When we did, every
problem below was already reported, mostly by other Hackathon #5 builders. So this file does not
claim new discoveries. It records that each issue **still reproduces on the published 0.1.27
package**, with a deterministic probe or a live run, and links the original report. OpenMinion keeps
fixed issues open until a fix is verified on a published package; MinionProbe automates that
check, and each probe should turn green when its fix ships.

Our own report, [#1276](https://github.com/openminion/openminion/issues/1276), turned out to overlap
#774. The maintainer pointed us there, and we're adding evidence to that thread instead of opening
a competing PR.

## Confirmed on 0.1.27, already tracked upstream

| Problem | Upstream (original reporter) | Our evidence on 0.1.27 |
|---|---|---|
| A delegated agent's write tools can never be approved: `build_delegate_tool` calls `target.run(message)` without an approver. Approving the transfer must not authorize the child's tools (pinned by `test_handoff_approval_does_not_authorize_child_tools`), so the accepted direction is an **explicit per-handoff** child `approval_callback`. | [#774](https://github.com/openminion/openminion/issues/774) / PR [#776](https://github.com/openminion/openminion/pull/776) (huadeng408) | `DELEG-04` fails deterministically; `DELEG-03` confirms the approval boundary holds |
| A malformed optional `task_update` on the first turn ends the turn with "Please restate the current task", and no tool runs. | [#719](https://github.com/openminion/openminion/issues/719) (vignesh2027), related [#870](https://github.com/openminion/openminion/issues/870) | `TOOL-05` reproduces it with a scripted model; live on Groq `openai/gpt-oss-120b` it happened in 3 of 3 fresh sessions (run IDs `41a9f2bf…`, `043b8357…`) |
| "closure judgment unavailable; turn marked unverified" comes back as `result.text`. | [#1021](https://github.com/openminion/openminion/issues/1021) (Cezar-Tosta) | live: Groq `openai/gpt-oss-120b`, run `cdf30de5…` (1 tool call, then the judge failed) |
| Groq preset recommends `llama-3.3-70b-versatile`, which returns 404. | [#1019](https://github.com/openminion/openminion/issues/1019) (Cezar-Tosta) | live: request ID `req_01ma4a4gyhe8pbmv879py2re87` |
| The `echo` provider never calls tools, so it can't test tool wiring or policy. | [#808](https://github.com/openminion/openminion/issues/808), [#934](https://github.com/openminion/openminion/issues/934), [#1042](https://github.com/openminion/openminion/issues/1042) | we worked around it with `minionprobe/mockllm.py` |
| One tool call costs several model requests, including a duplicate freshness classification. | [#777](https://github.com/openminion/openminion/issues/777), [#635](https://github.com/openminion/openminion/issues/635), [#1277](https://github.com/openminion/openminion/issues/1277) | about 7 requests for one read-only tool call in our mock logs |
| `config init --provider cortensor-portal` is rejected while `setup` accepts it. | [#876](https://github.com/openminion/openminion/issues/876) | reproduced on 0.1.27 |

**Verification of the proposed fix (PR #776, head `546833f`, source checkout, scripted model):**
`DELEG-04` passes (`Handoff(target, approval_callback=approve)`: child write runs once, child approver asked
once, parent asked only about the transfer), `DELEG-05` passes (a denying child callback blocks the write),
`DELEG-06` passes (no child callback: still fails closed even when the parent approves everything). The full
suite is 21/22 (only the unrelated `TOOL-05`), and the PR's own `tests/api/test_handoff.py` +
`tests/api/test_tool_controls.py` give 116 passed, 1 xfailed on Linux / Python 3.13. This is not a
published-package check, and scripted probes are not a permission-policy approval.

A correction to our first report: when the child stops at a confirmation, the handoff result does
carry `data.run_state` when the child supplies one. What's missing is a dedicated
confirmation-required result, not all structured state.

## What we'd tell another builder

- **Search the tracker first.** Over 1,200 issues exist, many from this hackathon. Turning a probe
  into evidence on an existing issue helps more than a new report.
- **Expect model variance at the entry and judge steps.** OpenMinion asks the model for structured
  side outputs (`task_update`, the closure judge). With Groq `gpt-oss-120b`, both failed in our live
  runs. `minionprobe triage` retries in a fresh session when that happens.
- **A wire-level workaround for #719 works.** `minionprobe triage` relays provider replies and drops the
  optional `task_update` field. In a scripted test where the model *always* sends a malformed one, triage
  saves nothing without the relay and completes with it. That's evidence for the fallback #719 proposes.
- **Test the policy with a scripted model.** The default `@tool` risk contract held in every probe,
  and a scripted model makes that cheap to check in CI.

## What we'd keep exactly as is

The action-policy contract in the `@tool` docstring is clear and precise, and the runtime follows it
exactly, including edge cases like `dangerous=True` beating a `READ_ONLY` scope and a `read_only`
*tag* not changing risk. The approval boundary for handoffs also held: approving a transfer never
authorized the child's tools.
