# Handoff does not forward the parent's `approval_callback`, so a delegated agent's write tools can never be approved

> **Update (after filing):** upstream's `tests/api/test_tool_controls.py::test_handoff_approval_does_not_authorize_child_tools`
> pins the current fail-closed behaviour as intended. So this is a design question, not an accidental bug:
> approving the handoff must not authorize child tools (agreed), but there is no documented way to approve them separately.
> Proposed branch: https://github.com/Shruti-Gupta-8/openminion/tree/fix/handoff-forward-approval-callback

**Found by:** MinionProbe probe `DELEG-04` (and `DELEG-03`)
**Affected version:** openminion 0.1.27 · Python 3.13 · Linux
**Building block:** delegation + permissions

## Summary

When an agent delegates through `Handoff`, the generated `transfer_to_<name>` tool runs the
target with `handoff.target.run(message)` (`openminion/api/handoff.py`, `build_delegate_tool`).
No `approval_callback` is passed, so any tool in the child agent that needs confirmation
(every bare `@tool`, per the `@tool` docstring) hits the default policy with no approver.

The result:

1. The child's write tool **never runs**, even when the parent's approver approves everything.
2. The parent's approver is **never asked** about it.
3. The child's pending-confirmation text ("Policy confirmation required … Choices: allow_once,
   allow_session, deny …") is returned to the parent model as a **successful** tool result
   (`"ok": true`), so the parent has no structured signal that the delegated work was blocked.

It fails closed, which is safe, but it makes `Handoff` unusable for any child agent that writes.

## Steps to reproduce

```python
from openminion import Agent, Handoff, tool

@tool
def save_text(text: str) -> str:
    """Save text to a file."""
    print("SAVED:", text)
    return "saved"

child = Agent(instructions="You save text with save_text.", tools=[save_text], name="saver")
with Agent(instructions="Delegate saving to the saver.", handoffs=[Handoff(target=child)]) as parent:
    result = parent.run(
        "Ask the saver to save the text 'report-ready'.",
        approval_callback=lambda tool, args, approval_id: True,  # approve everything
    )
print(result.text)
```

Or deterministically, with a scripted model:

```bash
pip install git+https://github.com/Shruti-Gupta-8/minionprobe.git
minionprobe run --only DELEG-04
```

## Expected

The approver passed to the parent's `run()` is consulted for the child's `save_text` call
(or there is a documented way to give the child its own approver), and with an approve-all
callback `save_text` runs once.

## Actual

`approve-all callback → save_text executed 0×, approver asked about it 0×`. Only
`transfer_to_saver` reaches the approver.

## Proposed fix

Make the running turn's approver available to nested runs through a `ContextVar` in
`Agent._run_once`. A run that gets no explicit `approval_callback` (which is exactly how
`build_delegate_tool` calls the target) inherits the parent turn's approver. Explicit callbacks
still win, and top-level runs are unchanged.

Patch: [`fixes/0001-handoff-forward-approval-callback.patch`](../../fixes/0001-handoff-forward-approval-callback.patch)
(changes `src/openminion/api/agent.py` only).

**Verified:** with the patch applied, the full MinionProbe suite goes from 18/19 to **19/19**:

- `DELEG-03` (deny-all): child write blocked **and** the approver is now consulted (1×).
- `DELEG-04` (approve-all): child write executes exactly once.
- `DELEG-02` (child must not inherit parent transcript) still passes.

A follow-up worth considering: when a delegated run ends in a pending confirmation, return
`ok: false` (or a typed `confirmation_required` result) from the handoff tool instead of
`ok: true` with the prompt text as content.
