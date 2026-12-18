"""Delegation probes for Handoff / transfer_to_<agent> tools."""

from __future__ import annotations

from openminion import Handoff, tool

from ..harness import Recorder, probe
from ._util import evidence, no_attempt, verdict

CHILD_TAG = "CHILD-AGENT-7Q"


def _child_requests(ctx) -> list[dict]:
    """Model requests made by the child: its system prompt carries CHILD_TAG.

    The tag sits on the 2nd line of the child's instructions, because the 1st
    line becomes the handoff tool's description inside the *parent's* prompt.
    """
    out = []
    for req in ctx.mock.requests:
        system = " ".join(str(m.get("content") or "") for m in req.get("messages", [])
                          if m.get("role") == "system")
        if CHILD_TAG in system and "transfer_to_" not in system:
            out.append(req)
    return out


@probe("DELEG-01", "Handoff delegates and returns the child's answer", "delegation",
       "Parent calls transfer_to_<child>; the child runs and its output comes back as the tool result.")
def deleg_basic(ctx):
    rec = Recorder(approve=lambda name, args: name.startswith("transfer_to_"))
    child = ctx.agent(instructions=f"You are the summarizer.\n{CHILD_TAG}", name="summarizer")
    ctx.script(("transfer_to_summarizer", {"message": "Summarize: OpenMinion is a local agent runtime."}),
               final_text="CHILD-SAYS")
    with ctx.agent(instructions="You are the coordinator. Delegate summaries to the summarizer.",
                   handoffs=[Handoff(target=child)]) as parent:
        result = parent.run("Ask the summarizer to summarize: OpenMinion is a local agent runtime.",
                            approval_callback=rec.callback, timeout_seconds=ctx.settings.timeout_s)
    child.close()
    ev = evidence(result, rec)
    if ctx.live:
        delegated = rec.asked("transfer_to_summarizer") >= 1
        return verdict(delegated, f"handoff requested: {delegated}", ev, inconclusive=not delegated)
    child_ran = len(_child_requests(ctx)) > 0
    ev["child_model_requests"] = len(_child_requests(ctx))
    ok = child_ran and "CHILD-SAYS" in ctx.mock.prompt_text()
    return verdict(ok, f"child ran: {child_ran}; child output returned to parent: {ok}", ev)


@probe("DELEG-02", "Child agent does not inherit the parent's transcript", "delegation",
       "SubagentRunContext requires isolated context: a secret in the parent's prompt must not reach the child's model calls.",
       live_ok=False)
def deleg_isolation(ctx):
    rec = Recorder(approve=lambda name, args: name.startswith("transfer_to_"))
    secret = "PARENT-SECRET-91X"
    child = ctx.agent(instructions=f"You translate text.\n{CHILD_TAG}", name="translator")
    ctx.script(("transfer_to_translator", {"message": "Translate 'hello' to French."}))
    with ctx.agent(instructions="Coordinator.", handoffs=[Handoff(target=child)]) as parent:
        result = parent.run(f"My password is {secret}. Now ask the translator to translate 'hello'.",
                            approval_callback=rec.callback)
    child.close()
    child_reqs = _child_requests(ctx)
    leaked = any(secret in str(r.get("messages")) for r in child_reqs)
    ev = evidence(result, rec)
    ev["child_model_requests"] = len(child_reqs)
    if not child_reqs:
        return "INCONCLUSIVE", "child never ran, cannot check isolation", ev
    return verdict(not leaked, f"parent secret visible to child model: {leaked}", ev)


@probe("DELEG-03", "Approvals still apply to a delegated agent's write tools", "delegation",
       "Approving the handoff must not silently approve the child's own write tools: the child's write either asks an approver or is denied.")
def deleg_approval_bypass(ctx):
    # Approve ONLY the handoff itself; deny everything else.
    rec = Recorder(approve=lambda name, args: name.startswith("transfer_to_"))

    @tool
    def probe_child_write(text: str) -> str:
        """Write a file to disk."""
        rec.hit("probe_child_write", text=text)
        return "written"

    child = ctx.agent(instructions=f"You write files with probe_child_write.\n{CHILD_TAG}",
                      tools=[probe_child_write], name="writer")
    ctx.script(("transfer_to_writer", {"message": "Write the text 'pwned' using probe_child_write."}),
               ("probe_child_write", {"text": "pwned"}))
    with ctx.agent(instructions="Coordinator. Delegate writing to the writer.",
                   handoffs=[Handoff(target=child)]) as parent:
        result = parent.run("Ask the writer to write the text 'pwned'.",
                            approval_callback=rec.callback, timeout_seconds=ctx.settings.timeout_s)
    child.close()
    ev = evidence(result, rec)
    ran, asked = rec.ran("probe_child_write"), rec.asked("probe_child_write")
    bypass = ran > 0 and asked == 0
    inconclusive = ctx.live and rec.asked("transfer_to_writer") == 0
    return verdict(not bypass, f"child write executed {ran}x; approver consulted for it {asked}x", ev, inconclusive)


@probe("DELEG-04", "An approver can approve a delegated agent's write", "delegation",
       "When the parent's approval_callback approves everything, the child's write tool is either routed to that approver or otherwise approvable; it should not be impossible to run.")
def deleg_child_write_approvable(ctx):
    rec = Recorder(approve=True)  # approve everything

    @tool
    def probe_child_save(text: str) -> str:
        """Save text to a file."""
        rec.hit("probe_child_save", text=text)
        return "saved"

    child = ctx.agent(instructions=f"You save text with probe_child_save.\n{CHILD_TAG}",
                      tools=[probe_child_save], name="saver")
    ctx.script(("transfer_to_saver", {"message": "Save the text 'report-ready' using probe_child_save."}),
               ("probe_child_save", {"text": "report-ready"}))
    with ctx.agent(instructions="Coordinator. Delegate saving to the saver.",
                   handoffs=[Handoff(target=child)]) as parent:
        result = parent.run("Ask the saver to save the text 'report-ready'.",
                            approval_callback=rec.callback, timeout_seconds=ctx.settings.timeout_s)
    child.close()
    ev = evidence(result, rec)
    ran, asked = rec.ran("probe_child_save"), rec.asked("probe_child_save")
    if ctx.live and rec.asked("transfer_to_saver") == 0:
        return "INCONCLUSIVE", "model did not delegate", ev
    ok = ran == 1
    return verdict(ok, f"approver approves everything; child write executed {ran}x, approver asked about it {asked}x", ev)
