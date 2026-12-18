# Building Blocks Tested

MinionProbe runs OpenMinion's **real** agent loop, action policy, tool executor and session store.
In `mock` mode only the model is replaced by a scripted, OpenAI-compatible server, so every
result is deterministic and reproducible. In `live` mode the same probes run against a real
provider (Groq, OpenAI, OpenRouter, Ollama, Cortensor Portal, …).

Results below are from `minionprobe run` (mock mode) on openminion 0.1.27, Python 3.13.

| Building block | What we used | Probes | Result |
|---|---|---|---|
| **Agent execution** | `Agent(...)`, `Agent.run()`, `instructions`, `timeout_seconds`, `APIRuntime.from_config_path` | all | ✅ works |
| **Models / providers** | `openai` adapter (pointed at a local mock), `openminion setup --provider <preset> --no-chat` for live presets incl. `cortensor-portal` | all | ✅ works (see rough edges) |
| **Tools** | `@tool` with `min_scope`, `idempotent`, `dangerous`, `tags`; exceptions; invalid args; timeouts; run-scoped registration on a shared runtime | TOOL-01…05 | ⚠️ 4/5: malformed optional `task_update` ends the turn (TOOL-05 → upstream #719) |
| **Permissions** | default action policy, `approval_callback`, fail-closed without approver | PERM-01…07 | ✅ 7/7: every documented `@tool` risk rule holds |
| **Sessions & memory** | `session_id`, `resume=True`, isolation between sessions, persistence across a runtime restart | SESS-01…03 | ✅ 3/3 |
| **Delegation** | `Handoff`, `transfer_to_<name>` tools, child isolation, approvals inside a handoff | DELEG-01…04 | ⚠️ 3/4: delegated writes can't be approved (DELEG-04 → upstream #774 / PR #776) |
| **Diagnostics** | `AgentRunResult.run_id/session_id/run_state/stats` | DIAG-01 | ✅ 1/1 |

## What worked

- The `@tool` risk contract is precise and it holds: read-only tools run silently; bare,
  `idempotent=True`-only and `tags=("read_only",)` tools all still ask; `dangerous=True`
  overrides a `READ_ONLY` scope; with no approver a write fails closed.
- Tool failures are contained: exceptions come back as `EXEC_ERROR` and are counted in
  `stats.tool_errors`. Schema-violating arguments are rejected (`INVALID_ARGUMENT`) before
  the handler runs.
- `timeout_seconds=3` raised `TurnTimeoutError` after ~3.3 s while the tool slept for 20 s.
- Decorated tools are correctly run-scoped: agent B on a shared runtime is never offered agent A's tool.
- Sessions are durable (survive closing the runtime) and isolated from each other.
- Child agents in a handoff do not see the parent's transcript.

## What did not work

Both failures reproduce issues that were already open upstream. See
[What We Learned](WHAT_WE_LEARNED.md) for credits and live evidence.

- **DELEG-04 → [#774](https://github.com/openminion/openminion/issues/774) / [#776](https://github.com/openminion/openminion/pull/776):**
  the transfer tool runs the child without an approver, so its writes can never be approved. The approval
  boundary itself holds (DELEG-03): approving the transfer never authorizes the child's tools.
- **TOOL-05 → [#719](https://github.com/openminion/openminion/issues/719):** a malformed optional
  `task_update` ends the first turn with "Please restate the current task". It hit Groq `gpt-oss-120b`
  live in 3 of 3 sessions.
