# One-Nil Lab

Build a fair, beatable manager for a live web demo. Measure its decisions before trusting it with a career.

[Plan and release checks](PLAN.md) · [Tracking issue](https://github.com/diegoami/Onenil-lab/issues/1) · [Goal2 planning prompt](GOAL2-PROMPT.md)

**Phase A.** The [desktop halftime baseline](evidence/issue-2/DESKTOP.md) is verified. The [browser checks](evidence/issue-2/README.md) found that the current previews cannot apply a mid-match change. [Issue #2](https://github.com/diegoami/Onenil-lab/issues/2) remains blocked on the [live web boundary](https://github.com/diegoami/onenil/issues/628).

| Phase | Issue | Depends on |
| --- | --- | --- |
| A | [#2 Trace demo ownership and prove one live decision changes play](https://github.com/diegoami/Onenil-lab/issues/2) | [onenil #628](https://github.com/diegoami/onenil/issues/628) |
| A | [#3 Define the bot’s visible state and legal action contract](https://github.com/diegoami/Onenil-lab/issues/3) | [#2](https://github.com/diegoami/Onenil-lab/issues/2) |
| A | [#4 Build an engine-backed headless match runner and replay checks](https://github.com/diegoami/Onenil-lab/issues/4) | [#3](https://github.com/diegoami/Onenil-lab/issues/3) |
| A | [#5 Make bench selection and substitutions rules-aware](https://github.com/diegoami/Onenil-lab/issues/5) | [#3](https://github.com/diegoami/Onenil-lab/issues/3) |
| A | [#6 Benchmark the native AI and audit Palace and Juventus decisions](https://github.com/diegoami/Onenil-lab/issues/6) | [#4](https://github.com/diegoami/Onenil-lab/issues/4), [#5](https://github.com/diegoami/Onenil-lab/issues/5) |
| B | [#7 Connect a scripted bot to the live web demo](https://github.com/diegoami/Onenil-lab/issues/7) | [#3](https://github.com/diegoami/Onenil-lab/issues/3), [#4](https://github.com/diegoami/Onenil-lab/issues/4), [#5](https://github.com/diegoami/Onenil-lab/issues/5) |
| B | [#8 Measure tactical counters and build role-specific player comparisons](https://github.com/diegoami/Onenil-lab/issues/8) | [#6](https://github.com/diegoami/Onenil-lab/issues/6) |
| B | [#9 Implement a bounded, explainable match manager](https://github.com/diegoami/Onenil-lab/issues/9) | [#5](https://github.com/diegoami/Onenil-lab/issues/5), [#6](https://github.com/diegoami/Onenil-lab/issues/6), [#8](https://github.com/diegoami/Onenil-lab/issues/8) |
| B | [#10 Calibrate Normal difficulty on held-out opponents and human play](https://github.com/diegoami/Onenil-lab/issues/10) | [#7](https://github.com/diegoami/Onenil-lab/issues/7), [#9](https://github.com/diegoami/Onenil-lab/issues/9) |
| B | [#11 Verify the web release and publish a reproducible evidence pack](https://github.com/diegoami/Onenil-lab/issues/11) | [#7](https://github.com/diegoami/Onenil-lab/issues/7), [#10](https://github.com/diegoami/Onenil-lab/issues/10) |
| C | [#12 Build a club-week simulator for youth, contracts, training and finance](https://github.com/diegoami/Onenil-lab/issues/12) | [#4](https://github.com/diegoami/Onenil-lab/issues/4), [#6](https://github.com/diegoami/Onenil-lab/issues/6) |
| C | [#13 Benchmark complete managers before another arena career](https://github.com/diegoami/Onenil-lab/issues/13) | [#9](https://github.com/diegoami/Onenil-lab/issues/9), [#11](https://github.com/diegoami/Onenil-lab/issues/11), [#12](https://github.com/diegoami/Onenil-lab/issues/12) |

## Next-session prompt

> Read PLAN.md, issues #1 and #2, and the desktop and browser receipts. Resolve the live halftime control boundary in diegoami/onenil#628. Re-run the paired browser experiment on the same first half, verify the applied lineup and the first resumed frame, and publish the pinned evidence in Onenil-lab. Confirm the effective substitution profile and keep #2 open until its browser acceptance checks pass. Leave tactic tuning and new careers for later issues.
