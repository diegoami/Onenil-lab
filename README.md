# One-Nil Lab

Build a fair, beatable manager for a live web demo. Measure its decisions before trusting it with a career.

[Plan and release checks](PLAN.md) · [Tracking issue](https://github.com/diegoami/Onenil-lab/issues/1) · [Goal2 planning prompt](GOAL2-PROMPT.md)

**Planning only.** Next session starts with [issue #2](https://github.com/diegoami/Onenil-lab/issues/2). Phase A establishes the engine controls and baselines. Phase B delivers the web opponent. Phase C covers full careers.

| Phase | Issue | Depends on |
| --- | --- | --- |
| A | [#2 Trace demo ownership and prove one live decision changes play](https://github.com/diegoami/Onenil-lab/issues/2) | Start here |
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

> Work in diegoami/Onenil-lab. Read PLAN.md and issue #1, then execute only issue #2. Verify the current demo host and prove an intervention changes live play. Publish reproducible evidence, document any upstream dependency and update the issue. Do not start a new career or tune tactics yet.
