# One-Nil Lab

Build a fair, beatable manager for a live web demo. Measure its decisions before trusting it with a career.

[Plan and release checks](PLAN.md) · [Tracking issue](https://github.com/diegoami/Onenil-lab/issues/1) · [Goal2 planning prompt](GOAL2-PROMPT.md)

**Phase A.** The [headless runner](headless/README.md) runs and replays the native Blackburn–PSG fixture from a batch manifest. It verifies the headless path against the [desktop baseline](evidence/issue-2/DESKTOP.md). Current work is the [runner and replay checks](https://github.com/diegoami/Onenil-lab/issues/4) and [either-side engine control](https://github.com/diegoami/Onenil-lab/issues/17). The [visible state and legal action contract](https://github.com/diegoami/Onenil-lab/issues/3) remains a dependency for connecting policy code.

| Phase | Issue | Depends on |
| --- | --- | --- |
| A | [#2 Trace demo ownership and prove one live decision changes play](https://github.com/diegoami/Onenil-lab/issues/2) | [onenil #628](https://github.com/diegoami/onenil/issues/628) |
| A | [#3 Define the bot’s visible state and legal action contract](https://github.com/diegoami/Onenil-lab/issues/3) | [#2](https://github.com/diegoami/Onenil-lab/issues/2) |
| A | [#4 Build an engine-backed headless match runner and replay checks](https://github.com/diegoami/Onenil-lab/issues/4) | [#3](https://github.com/diegoami/Onenil-lab/issues/3), [#17](https://github.com/diegoami/Onenil-lab/issues/17) for either-side controls |
| A | [#17 Define headless debug control of either side](https://github.com/diegoami/Onenil-lab/issues/17) | [onenil #632](https://github.com/diegoami/onenil/issues/632) |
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

> Work on headless One-Nil. Read Onenil-lab issues #4 and #17, upstream onenil issue #632, and the headless smoke receipt. Expose one isolated native watched match with engine-owned rules and a verified halftime exchange for either side. Use disposable fixtures, verify original and expanded profiles, and reproduce the hold and change runs from identical starts. Publish evidence and update the tracking issues. Defer browser work, tactic tuning and careers.
