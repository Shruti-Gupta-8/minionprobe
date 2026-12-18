# Live triage run: Gemini `gemini-3.1-flash-lite-preview`

Recorded 2026-12-18 on macOS, Python 3.12, OpenMinion **0.1.27** (published package).

```text
$ minionprobe run --mode live --provider gemini --model gemini-3.1-flash-lite-preview --only PERM-01 --timeout 300
MinionProbe · OpenMinion 0.1.27 · mode=live provider=gemini
         PASS  PERM-01   Read-only tool runs without an approval prompt
1 passed, 0 failed, 0 errored, 0 inconclusive

$ minionprobe triage --provider gemini --model gemini-3.1-flash-lite-preview \
    --report examples/sample-report/report.json --timeout 600
MinionProbe triage agent · OpenMinion 0.1.27 · mode=live provider=gemini
Reading examples/sample-report/report.json

  ⚠ Approval needed: save_issue_draft → Evidence for #719, #870: Malformed task_update aborts valid tool call
    Approve? [y/N] y

  ⚠ Approval needed: save_issue_draft → Evidence for #774, #776: Handoff lacks approval_callback support preventing delegated writes
    Approve? [y/N] y

openminion: I have completed the triage of the MinionProbe report. Out of the 22 probes run, 2 failed.
Both failures were confirmed as known issues already tracked in the repository, and I have saved
evidence drafts to attach to those issues.
  [TOOL-05] Malformed `task_update` aborts tool calls (already tracked: #719, #870)
  [DELEG-04] `Handoff` lacks `approval_callback` support (already tracked: #774, #776)
The remaining 19 probes passed successfully, and one probe was inconclusive.

run_id=b683ecb47668463cbb0fd0361e1dfdc4 · llm_calls=10 · tool_calls=6
relay: removed 1 optional task_update field(s) from model replies (openminion#719 workaround)
Saved 2 issue draft(s) to probe-results/triage/
```

What this shows:

- A real model drove an OpenMinion `Agent` through read-only tools (no prompt) and an approval-gated
  write tool (a prompt before every save).
- The agent recognised both failures as already tracked upstream and drafted evidence, not new issues.
- The model sent one malformed optional `task_update` during the run. The relay dropped it
  (openminion#719 fallback), and the turn completed.

## Choosing a model (what we hit on free tiers)

| Provider / model | Result |
|---|---|
| Gemini `gemini-3.1-flash-lite-preview` | ✅ ~1 s per request; full triage completed |
| Gemini `gemini-3.6-flash` (OpenMinion's preset default) | ~36 s for a one-word reply; a full OpenMinion turn hit the 300 s timeout |
| Gemini `gemini-2.5-flash`, `gemini-2.5-flash-lite` | HTTP 404 "no longer available to new users" |
| Groq `openai/gpt-oss-120b` / `gpt-oss-20b` (free tier) | tokens-per-minute limit; earlier runs also hit #719 and #1021 |
| Groq `llama-3.3-70b-versatile` (OpenMinion's preset default) | HTTP 404 (#1019) |
