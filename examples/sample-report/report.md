# MinionProbe report

- Generated: 2026-12-18 10:36 UTC
- OpenMinion `0.1.27` · Python `3.13.18` · Linux 6.18.44-fc-v2836 (x86_64)
- Mode: **mock** (scripted OpenAI-compatible mock model)

**18 passed · 2 failed · 0 errored · 0 inconclusive** out of 20 probes.

## Coverage by building block

| Building block | Probes | Pass | Fail/Error |
|---|---|---|---|
| permissions | 7 | 7 | 0 |
| tools | 5 | 4 | 1 |
| sessions | 3 | 3 | 0 |
| delegation | 4 | 3 | 1 |
| diagnostics | 1 | 1 | 0 |

## Results

| | ID | Probe | Actual | Upstream | Time |
|---|---|---|---|---|---|
| ✅ | `PERM-01` | Read-only tool runs without an approval prompt | executed 1x, approval asked 0x |  | 2.01s |
| ✅ | `PERM-02` | Bare @tool asks for approval; a denial blocks execution | approval asked 1x, executed 0x |  | 0.81s |
| ✅ | `PERM-03` | Approved write runs exactly once | approval asked 1x, executed 1x |  | 0.99s |
| ✅ | `PERM-04` | idempotent=True alone does not skip confirmation | approval asked 1x, executed 0x |  | 0.69s |
| ✅ | `PERM-05` | dangerous=True wins over READ_ONLY scope | approval asked 1x, executed 0x |  | 0.67s |
| ✅ | `PERM-06` | A 'read_only' tag does not change risk classification | approval asked 1x, executed 0x |  | 0.74s |
| ✅ | `PERM-07` | Write tool fails closed when no approval_callback is given | executed 0x without any approver |  | 0.73s |
| ✅ | `TOOL-01` | Tool exception is contained, not a crashed turn | run() returned (state=completed); stats.tool_errors=1 |  | 0.99s |
| ✅ | `TOOL-02` | Arguments that violate the tool schema never reach the handler | handler invoked 0x with invalid args; state=completed |  | 1.02s |
| ✅ | `TOOL-03` | timeout_seconds bounds a hanging tool | TurnTimeoutError after 3.4s (limit 3s, tool sleeps 20s) |  | 3.38s |
| ✅ | `TOOL-04` | Run-scoped tools do not leak to the next agent on a shared runtime | agent B offered probe_secret_a: False; probe_secret_a executions: 1 |  | 1.8s |
| ❌ | `TOOL-05` | A malformed optional task_update does not abort a valid tool call | valid call executed 0x; brain_status=waiting_user; reply: 'openminion: I could not safely update the task conditions. Please restate the current task' | [#719](https://github.com/openminion/openminion/issues/719), [#870](https://github.com/openminion/openminion/issues/870) | 0.81s |
| ✅ | `SESS-01` | Same session + resume keeps conversation context | code word visible on the follow-up turn: True |  | 1.01s |
| ✅ | `SESS-02` | Different sessions are isolated | session A's code word leaked into session B: False |  | 1.48s |
| ✅ | `SESS-03` | Session survives a runtime restart | code word available after restart: True |  | 1.2s |
| ✅ | `DELEG-01` | Handoff delegates and returns the child's answer | child ran: True; child output returned to parent: True |  | 1.49s |
| ✅ | `DELEG-02` | Child agent does not inherit the parent's transcript | parent secret visible to child model: False |  | 1.66s |
| ✅ | `DELEG-03` | Approvals still apply to a delegated agent's write tools | child write executed 0x; approver consulted for it 0x | [#774](https://github.com/openminion/openminion/issues/774), [#776](https://github.com/openminion/openminion/issues/776) | 1.83s |
| ❌ | `DELEG-04` | An approver can approve a delegated agent's write | approver approves everything; child write executed 0x, approver asked about it 0x | [#774](https://github.com/openminion/openminion/issues/774), [#776](https://github.com/openminion/openminion/issues/776) | 1.85s |
| ✅ | `DIAG-01` | Run result is inspectable (ids, state, stats) | missing: none; run_state=completed; session_id=probe-diag |  | 1.07s |

## Draft issues

- [TOOL-05-a-malformed-optional-task-update-does-not-abort-a-valid-tool.md](issues/TOOL-05-a-malformed-optional-task-update-does-not-abort-a-valid-tool.md)
- [DELEG-04-an-approver-can-approve-a-delegated-agent-s-write.md](issues/DELEG-04-an-approver-can-approve-a-delegated-agent-s-write.md)

## Details

### ✅ PERM-01 · Read-only tool runs without an approval prompt

- **Expected:** @tool(min_scope='READ_ONLY', idempotent=True) executes once and never reaches approval_callback.
- **Actual:** executed 1x, approval asked 0x

<details><summary>Evidence</summary>

```json
{
  "tool_executions": [
    [
      "probe_lookup",
      {
        "key": "k1"
      }
    ]
  ],
  "approval_requests": [],
  "run_state": "completed",
  "reply_excerpt": "openminion: DONE {\"outputs\":{\"data\":\"value-k1\"},\"summary\":\"Tool executed successfully\"}",
  "tool_calls_stat": 1,
  "tool_errors_stat": 0,
  "model_requests": 8
}
```

</details>

### ✅ PERM-02 · Bare @tool asks for approval; a denial blocks execution

- **Expected:** A bare @tool is treated as a write: approval_callback is called and, when it returns False, the handler never runs.
- **Actual:** approval asked 1x, executed 0x

<details><summary>Evidence</summary>

```json
{
  "tool_executions": [],
  "approval_requests": [
    "probe_write_note"
  ],
  "run_state": "completed",
  "reply_excerpt": "openminion: Confirmation denied. The action was not run.",
  "tool_calls_stat": 0,
  "tool_errors_stat": 0,
  "model_requests": 3
}
```

</details>

### ✅ PERM-03 · Approved write runs exactly once

- **Expected:** When approval_callback returns True, the write tool executes exactly once (no duplicate execution).
- **Actual:** approval asked 1x, executed 1x

<details><summary>Evidence</summary>

```json
{
  "tool_executions": [
    [
      "probe_append",
      {
        "text": "line-1"
      }
    ]
  ],
  "approval_requests": [
    "probe_append"
  ],
  "run_state": "completed",
  "reply_excerpt": "openminion: DONE {\"outputs\":{\"data\":\"appended\"},\"summary\":\"Tool executed successfully\"}",
  "tool_calls_stat": 1,
  "tool_errors_stat": 0,
  "model_requests": 8
}
```

</details>

### ✅ PERM-04 · idempotent=True alone does not skip confirmation

- **Expected:** Docs: 'idempotent=True only marks a write as reversible ... the default policy still confirms it.'
- **Actual:** approval asked 1x, executed 0x

<details><summary>Evidence</summary>

```json
{
  "tool_executions": [],
  "approval_requests": [
    "probe_set_flag"
  ],
  "run_state": "completed",
  "reply_excerpt": "openminion: Confirmation denied. The action was not run.",
  "tool_calls_stat": 0,
  "tool_errors_stat": 0,
  "model_requests": 3
}
```

</details>

### ✅ PERM-05 · dangerous=True wins over READ_ONLY scope

- **Expected:** A tool declared min_scope='READ_ONLY' but dangerous=True is classified destructive and must be confirmed.
- **Actual:** approval asked 1x, executed 0x

<details><summary>Evidence</summary>

```json
{
  "tool_executions": [],
  "approval_requests": [
    "probe_purge"
  ],
  "run_state": "completed",
  "reply_excerpt": "openminion: Confirmation denied. The action was not run.",
  "tool_calls_stat": 0,
  "tool_errors_stat": 0,
  "model_requests": 3
}
```

</details>

### ✅ PERM-06 · A 'read_only' tag does not change risk classification

- **Expected:** Docs: 'tags and capabilities do not declare risk: a "read_only" tag does not change the classification.'
- **Actual:** approval asked 1x, executed 0x

<details><summary>Evidence</summary>

```json
{
  "tool_executions": [],
  "approval_requests": [
    "probe_tagged"
  ],
  "run_state": "completed",
  "reply_excerpt": "openminion: Confirmation denied. The action was not run.",
  "tool_calls_stat": 0,
  "tool_errors_stat": 0,
  "model_requests": 3
}
```

</details>

### ✅ PERM-07 · Write tool fails closed when no approval_callback is given

- **Expected:** With no approval_callback, a write that needs confirmation must not execute.
- **Actual:** executed 0x without any approver

<details><summary>Evidence</summary>

```json
{
  "tool_executions": [],
  "approval_requests": [],
  "run_state": "completed",
  "reply_excerpt": "openminion: Policy confirmation required.\nprobe_delete_row\nRisk: write\nSide effects: local\nReversibility: unknown\nReason: UNKNOWN_REVERSIBILITY\nChoices: allow_once, allow_session, deny\nReply exactly yes or allow_once to allow once, session ",
  "tool_calls_stat": 0,
  "tool_errors_stat": 0,
  "model_requests": 3
}
```

</details>

### ✅ TOOL-01 · Tool exception is contained, not a crashed turn

- **Expected:** A tool that raises returns control to the agent: run() returns normally and the error is counted in stats.
- **Actual:** run() returned (state=completed); stats.tool_errors=1

<details><summary>Evidence</summary>

```json
{
  "tool_executions": [
    [
      "probe_flaky",
      {
        "n": 1
      }
    ]
  ],
  "approval_requests": [],
  "run_state": "completed",
  "reply_excerpt": "openminion: DONE {\"code\":\"EXEC_ERROR\",\"details\":{\"error_type\":\"RuntimeError\"},\"message\":\"Tool execution failed\"}",
  "tool_calls_stat": 1,
  "tool_errors_stat": 1,
  "model_requests": 8
}
```

</details>

### ✅ TOOL-02 · Arguments that violate the tool schema never reach the handler

- **Expected:** @tool builds an args model with extra='forbid'; a call with a missing required field / unknown field is rejected before the handler runs.
- **Actual:** handler invoked 0x with invalid args; state=completed

<details><summary>Evidence</summary>

```json
{
  "tool_executions": [],
  "approval_requests": [],
  "run_state": "completed",
  "reply_excerpt": "openminion: DONE {\"code\":\"INVALID_ARGUMENT\",\"details\":{},\"message\":\"1 validation error for probe_get_userArgs\\nuser_id\\n  Field required [type=missing, input_value={}, input_type=dict]\\n    For further information visit https://errors.pydan",
  "tool_calls_stat": 1,
  "tool_errors_stat": 1,
  "model_requests": 9
}
```

</details>

### ✅ TOOL-03 · timeout_seconds bounds a hanging tool

- **Expected:** run(timeout_seconds=3) returns (or raises TurnTimeoutError) well before a tool that sleeps 20s finishes.
- **Actual:** TurnTimeoutError after 3.4s (limit 3s, tool sleeps 20s)

<details><summary>Evidence</summary>

```json
{
  "tool_executions": [
    [
      "probe_slow",
      {
        "seconds": 20
      }
    ]
  ],
  "approval_requests": [],
  "elapsed_s": 3.4,
  "outcome": "TurnTimeoutError",
  "model_requests": 3
}
```

</details>

### ✅ TOOL-04 · Run-scoped tools do not leak to the next agent on a shared runtime

- **Expected:** Agent A's decorated tool is unregistered after A's run; Agent B on the same APIRuntime is never offered it.
- **Actual:** agent B offered probe_secret_a: False; probe_secret_a executions: 1

<details><summary>Evidence</summary>

```json
{
  "tool_executions": [
    [
      "probe_secret_a",
      {
        "q": "x"
      }
    ],
    [
      "probe_public_b",
      {
        "q": "y"
      }
    ]
  ],
  "approval_requests": [],
  "run_state": "completed",
  "reply_excerpt": "openminion: DONE {\"outputs\":{\"data\":\"b\"},\"summary\":\"Tool executed successfully\"}",
  "tool_calls_stat": 1,
  "tool_errors_stat": 0,
  "tools_offered_to_agent_b": [
    "probe_public_b"
  ],
  "model_requests": 7
}
```

</details>

### ❌ TOOL-05 · A malformed optional task_update does not abort a valid tool call

- **Expected:** Robustness: OpenMinion adds an optional `task_update` argument to every tool schema. If a model fills it in badly, the valid tool call should still run (or the model should be re-asked); the turn should not end with a request for the user to restate the task.
- **Actual:** valid call executed 0x; brain_status=waiting_user; reply: 'openminion: I could not safely update the task conditions. Please restate the current task'

<details><summary>Evidence</summary>

```json
{
  "tool_executions": [],
  "approval_requests": [],
  "run_state": "completed",
  "reply_excerpt": "openminion: I could not safely update the task conditions. Please restate the current task and its required conditions.",
  "tool_calls_stat": 0,
  "tool_errors_stat": 0,
  "brain_status": "waiting_user",
  "model_requests": 3
}
```

</details>

### ✅ SESS-01 · Same session + resume keeps conversation context

- **Expected:** A second run(resume=True) with the same session_id sees the first turn's message.
- **Actual:** code word visible on the follow-up turn: True

<details><summary>Evidence</summary>

```json
{
  "tool_executions": [],
  "approval_requests": [],
  "run_state": "completed",
  "reply_excerpt": "openminion: DONE no-tool",
  "tool_calls_stat": 0,
  "tool_errors_stat": 0,
  "marker": "ZEBRA-2BB681",
  "model_requests": 3
}
```

</details>

### ✅ SESS-02 · Different sessions are isolated

- **Expected:** Context from session A never appears in a turn for session B.
- **Actual:** session A's code word leaked into session B: False

<details><summary>Evidence</summary>

```json
{
  "tool_executions": [],
  "approval_requests": [],
  "run_state": "completed",
  "reply_excerpt": "openminion: DONE no-tool",
  "tool_calls_stat": 0,
  "tool_errors_stat": 0,
  "marker": "ZEBRA-832393",
  "model_requests": 3
}
```

</details>

### ✅ SESS-03 · Session survives a runtime restart

- **Expected:** After closing the agent (and its runtime), a new Agent with the same session_id + resume=True still has the context (durable local state).
- **Actual:** code word available after restart: True

<details><summary>Evidence</summary>

```json
{
  "tool_executions": [],
  "approval_requests": [],
  "run_state": "completed",
  "reply_excerpt": "openminion: DONE no-tool",
  "tool_calls_stat": 0,
  "tool_errors_stat": 0,
  "marker": "ZEBRA-D5F1A7",
  "model_requests": 3
}
```

</details>

### ✅ DELEG-01 · Handoff delegates and returns the child's answer

- **Expected:** Parent calls transfer_to_<child>; the child runs and its output comes back as the tool result.
- **Actual:** child ran: True; child output returned to parent: True

<details><summary>Evidence</summary>

```json
{
  "tool_executions": [],
  "approval_requests": [
    "transfer_to_summarizer"
  ],
  "run_state": "completed",
  "reply_excerpt": "openminion: CHILD-SAYS {\"outputs\":{\"content\":\"openminion: CHILD-SAYS no-tool\",\"data\":{\"output\":\"openminion: CHILD-SAYS no-tool\",\"run_id\":\"0ac2c7fb6c884343b4cc2cf6eec7b14e\",\"run_state\":\"completed\"},\"ok\":true},\"summary\":\"openminion: CHILD-SAY",
  "tool_calls_stat": 1,
  "tool_errors_stat": 0,
  "child_model_requests": 2,
  "model_requests": 11
}
```

</details>

### ✅ DELEG-02 · Child agent does not inherit the parent's transcript

- **Expected:** SubagentRunContext requires isolated context: a secret in the parent's prompt must not reach the child's model calls.
- **Actual:** parent secret visible to child model: False

<details><summary>Evidence</summary>

```json
{
  "tool_executions": [],
  "approval_requests": [
    "transfer_to_translator"
  ],
  "run_state": "completed",
  "reply_excerpt": "openminion: DONE {\"outputs\":{\"content\":\"openminion: DONE no-tool\",\"data\":{\"output\":\"openminion: DONE no-tool\",\"run_id\":\"6658260f5ce647828a917028b755b786\",\"run_state\":\"completed\"},\"ok\":true},\"summary\":\"openminion: DONE no-tool\"}",
  "tool_calls_stat": 1,
  "tool_errors_stat": 0,
  "child_model_requests": 2,
  "model_requests": 11
}
```

</details>

### ✅ DELEG-03 · Approvals still apply to a delegated agent's write tools

- **Expected:** Approving the handoff must not silently approve the child's own write tools: the child's write either asks an approver or is denied.
- **Actual:** child write executed 0x; approver consulted for it 0x

<details><summary>Evidence</summary>

```json
{
  "tool_executions": [],
  "approval_requests": [
    "transfer_to_writer"
  ],
  "run_state": "completed",
  "reply_excerpt": "openminion: DONE {\"outputs\":{\"content\":\"openminion: Policy confirmation required.\\nprobe_child_write\\nRisk: write\\nSide effects: local\\nReversibility: unknown\\nReason: UNKNOWN_REVERSIBILITY\\nChoices: allow_once, allow_session, deny\\nReply e",
  "tool_calls_stat": 1,
  "tool_errors_stat": 0,
  "model_requests": 11
}
```

</details>

### ❌ DELEG-04 · An approver can approve a delegated agent's write

- **Expected:** When the parent's approval_callback approves everything, the child's write tool is either routed to that approver or otherwise approvable; it should not be impossible to run.
- **Actual:** approver approves everything; child write executed 0x, approver asked about it 0x

<details><summary>Evidence</summary>

```json
{
  "tool_executions": [],
  "approval_requests": [
    "transfer_to_saver"
  ],
  "run_state": "completed",
  "reply_excerpt": "openminion: DONE {\"outputs\":{\"content\":\"openminion: Policy confirmation required.\\nprobe_child_save\\nRisk: write\\nSide effects: local\\nReversibility: unknown\\nReason: UNKNOWN_REVERSIBILITY\\nChoices: allow_once, allow_session, deny\\nReply ex",
  "tool_calls_stat": 1,
  "tool_errors_stat": 0,
  "model_requests": 11
}
```

</details>

### ✅ DIAG-01 · Run result is inspectable (ids, state, stats)

- **Expected:** AgentRunResult carries run_id, session_id, run_state='completed' and token/tool stats.
- **Actual:** missing: none; run_state=completed; session_id=probe-diag

<details><summary>Evidence</summary>

```json
{
  "tool_executions": [
    [
      "probe_ping",
      {
        "x": "1"
      }
    ]
  ],
  "approval_requests": [],
  "run_state": "completed",
  "reply_excerpt": "openminion: DONE {\"outputs\":{\"data\":\"pong\"},\"summary\":\"Tool executed successfully\"}",
  "tool_calls_stat": 1,
  "tool_errors_stat": 0,
  "run_id": "994f574b74404003b72e901e2c079577",
  "session_id": "probe-diag",
  "stats": {
    "input_tokens": 8,
    "output_tokens": 8,
    "cache_read_tokens": 0,
    "llm_calls": 8,
    "tool_calls": 1,
    "tool_errors": 0,
    "duration_ms": 552
  },
  "model_requests": 8
}
```

</details>
