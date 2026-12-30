# Starting a development session

Use Windows 11, PowerShell, VS Code and the active Python 3.11.9 virtual
environment. Keep code and permanent documentation in English.

## Establish the actual working state

```powershell
Set-Location -LiteralPath 'C:\Users\anast\scanner-project'
git branch --show-current
git log -3 --oneline
git --no-optional-locks status --short -- docs
```

Read [session state](SESSION_STATE.md), [handoff](CHAT_HANDOFF.md),
[status](PROJECT_STATUS.md) and [roadmap](ROADMAP.md). A later documentation
commit can follow the accepted Q1 code. Resolve unexpected changes before editing.
Use the actual branch and Git history for revision identity.

## Continue the open task

Follow the handoff for the next offline review. Preserve Q2 and Q3 gates. Use the
[Q1 timing policy](Q1_OPERATIONAL_TIMING_POLICY_V1.md) for limits.
Record absent proof explicitly. Keep fixture results separate from operational
evidence. Reuse the existing verifiers and preserve rejected archives.

## Development controls

- Follow [DEVELOPMENT_RULES.md](DEVELOPMENT_RULES.md) and the
  [segmented plan](SEGMENTED_DEVELOPMENT_PLAN.md). State the objective,
  affected paths, authorization and acceptance evidence.
- Keep both ML paths separate. Preserve the champion, registry, holdouts,
  datasets, accepted assertions, contracts and the configuration freeze.
- Do not rerun accepted suites without a relevant change or defect.
- Use targeted diffs and explicit paths. Preserve unrelated edits and staged
  files. No blanket staging, destructive reset, clean, backup mirror or purge.
- Review the exact diff before committing. Verify local and remote commits
  and both backup copies independently. Keep evidence storage separate.
- At handoff, replace stale session instructions and append only genuinely
  new results to the appropriate historical record. Record outstanding gaps.

Use `git show b13b863:docs/NEXT_CHAT_START_GUIDE.md` for the legacy snapshot.
It contains mixed encoding. Read its original bytes before decoding excerpts.
