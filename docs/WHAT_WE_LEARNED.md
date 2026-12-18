# What We Learned

Actionable feedback from building MinionProbe against OpenMinion 0.1.27. Each point comes
from something we actually ran.

## 1. Forward approvals through `Handoff` (bug, patch included)

`build_delegate_tool` calls `handoff.target.run(message)` with no `approval_callback`, so a
delegated agent's write tools are always blocked and the approver is never asked. See
[`issues/handoff-approval-not-forwarded.md`](issues/handoff-approval-not-forwarded.md). The patch in
`fixes/` takes MinionProbe from 18/19 to 19/19.

## 2. Don't report a blocked delegation as success

When the child stops at a confirmation, the handoff tool returns `"ok": true` with the
"Policy confirmation required …" text as its content. The parent model treats that as a
normal answer. A typed `confirmation_required` result (or `ok: false`) would let the parent
tell the user why nothing happened.

## 3. Ship a scripted test provider

The `echo` provider never calls tools, so it can't test tool wiring or the action policy. To
test them without spending quota we had to write a small OpenAI-compatible mock server
(`minionprobe/mockllm.py`). A built-in `scripted` provider that takes a list of tool calls
would make OpenMinion agents unit-testable in CI. MinionProbe's mock could be a starting point.

## 4. One tool call costs several model requests

In the mock logs, a single "call one read-only tool" turn sent about 7 model requests:
the entry/tool step, a **freshness classifier run twice with identical input**, continuation
steps, a finalization judge and a post-completion critique. On a slow or metered backend
(Cortensor Portal's preset sets a 480 s timeout) that adds up. It would help to document it, and
to deduplicate the second freshness call or let callers disable steps they don't need.

## 5. `config init` and `setup` disagree on provider ids

`openminion config init --provider cortensor-portal` exits with an error, while
`openminion setup --provider cortensor-portal --no-chat` works and writes the right Portal
`provider_identity`. Accepting the same preset ids in both, or pointing `config init` users
to `setup`, would save Cortensor builders some confusion.

## 6. Small papercuts

- `AgentRunResult.text` is prefixed with the agent name (`"openminion: …"`), so callers
  that want the raw answer have to strip it.
- Session continuity across `run()` calls needs `resume=True`. That's right, but it's easy to
  miss: a quickstart example of a multi-turn conversation would help.

## What we'd keep exactly as is

The action-policy contract in the `@tool` docstring is clear and precise, and the runtime
follows it exactly, including edge cases like `dangerous=True` beating a `READ_ONLY` scope.
That made it possible to write deterministic checks for it at all.
