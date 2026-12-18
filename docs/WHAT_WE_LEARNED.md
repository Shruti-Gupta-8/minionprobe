# What We Learned

Actionable feedback from building MinionProbe against OpenMinion 0.1.27. Each point comes
from something we actually ran.

## 1. Give delegated writes an approval path (design gap, proposal included)

`build_delegate_tool` calls `handoff.target.run(message)` with no `approval_callback`, so a
delegated agent's write tools are always blocked and the approver is never asked. OpenMinion pins
the blocking on purpose (`test_handoff_approval_does_not_authorize_child_tools`): approving the
handoff must not authorize the child's tools. We agree with that, but there's no documented way
to approve them *separately* either, which makes `Handoff` unusable for any child that writes.

Our proposal ([branch on `dev`](https://github.com/Shruti-Gupta-8/openminion/tree/fix/handoff-forward-approval-callback),
28 source lines) passes the parent turn's approver to the child, so each child write is still
asked about on its own. It passes MinionProbe 19/19 and 538 of `tests/api`. The one failure is
the pinned-contract test above, which we left untouched for the maintainers to decide on.
Tracked in [#1276](https://github.com/openminion/openminion/issues/1276).

## 2. Don't let an optional sidecar field abort the turn

Every tool schema gets an optional `task_update` property. In a live run, Groq `openai/gpt-oss-120b`
filled it in with the wrong shape. `resolve_entry_task_update` raised `ValueError`, and
`apply_entry_task_context` turned that into a *clarify* answer: "I could not safely update the task
conditions. Please restate the current task…" No tool ran (`llm_calls=3, tool_calls=0`), and the user was
asked to fix something only the model got wrong. It happened in **3 of 3** fresh sessions (run IDs `41a9f2bf…`, `043b8357…`). The
schema needs `operation`, `expected_revision` and a verbatim `user_quote`, a demanding contract to hide
inside every tool's arguments. Suggestions: drop an invalid optional patch and fall back to
the verbatim objective (which already happens when it's omitted), or re-ask the model once, and log the
validation error so builders can see the cause. Probe `TOOL-05` reproduces it with a scripted model.

## 3. Don't report a blocked delegation as success

When the child stops at a confirmation, the handoff tool returns `"ok": true` with the
"Policy confirmation required …" text as its content. The parent model treats that as a
normal answer. A typed `confirmation_required` result (or `ok: false`) would let the parent
tell the user why nothing happened.

## 4. Ship a scripted test provider

The `echo` provider never calls tools, so it can't test tool wiring or the action policy. To
test them without spending quota we had to write a small OpenAI-compatible mock server
(`minionprobe/mockllm.py`). A built-in `scripted` provider that takes a list of tool calls
would make OpenMinion agents unit-testable in CI. MinionProbe's mock could be a starting point.

## 5. One tool call costs several model requests

In the mock logs, a single "call one read-only tool" turn sent about 7 model requests:
the entry/tool step, a **freshness classifier run twice with identical input**, continuation
steps, a finalization judge and a post-completion critique. On a slow or metered backend
(Cortensor Portal's preset sets a 480 s timeout) that adds up. It would help to document it, and
to deduplicate the second freshness call or let callers disable steps they don't need.

## 6. `config init` and `setup` disagree on provider ids

`openminion config init --provider cortensor-portal` exits with an error, while
`openminion setup --provider cortensor-portal --no-chat` works and writes the right Portal
`provider_identity`. Accepting the same preset ids in both, or pointing `config init` users
to `setup`, would save Cortensor builders some confusion.

## 7. The Groq preset's default model no longer exists

`openminion setup --provider groq` (0.1.27) defaults to `llama-3.3-70b-versatile`. In our live run Groq
answered `HTTP 404: The model llama-3.3-70b-versatile does not exist or you do not have access to it`
(provider request ID `req_01ma4a4gyhe8pbmv879py2re87`). A first-time builder following the preset fails
on the very first turn. Groq's own console currently suggests `openai/gpt-oss-120b`. Updating the
preset's recommended model, or validating it with `--check-provider` during setup, would avoid this.

## 8. Small papercuts

- `AgentRunResult.text` is prefixed with the agent name (`"openminion: …"`), so callers
  that want the raw answer have to strip it.
- Session continuity across `run()` calls needs `resume=True`. That's right, but it's easy to
  miss: a quickstart example of a multi-turn conversation would help.

## What we'd keep exactly as is

The action-policy contract in the `@tool` docstring is clear and precise, and the runtime
follows it exactly, including edge cases like `dangerous=True` beating a `READ_ONLY` scope.
That made it possible to write deterministic checks for it at all.
