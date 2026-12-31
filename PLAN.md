# A fair opponent for the One-Nil web demo

[Tracking issue](https://github.com/diegoami/Onenil-lab/issues/1) · [Start with the live decision test](https://github.com/diegoami/Onenil-lab/issues/2) · [Backlog](README.md)

A visitor should be able to choose a side, set up a team, play a complete match against the bot and reach the official result. The opponent should be competent enough to punish an exposed flank and fallible enough to be outplayed. Start with one **Normal** difficulty. A replay, a desktop-only controller or a strong batch score cannot satisfy this goal.

Phase A starts with the intervention proof in #2. Keep the existing careers intact. No new arena run is scheduled.

## What we know

The planning reference is [onenil b2248f0](https://github.com/diegoami/onenil/tree/b2248f0eeb8a559253f9e5faee110a68f1384c89). Recheck the live head before implementation.

* The [watched web preview](https://github.com/diegoami/onenil/blob/b2248f0eeb8a559253f9e5faee110a68f1384c89/tools/play_watched.py#L192-L240) prepares match frames in advance. It exposes two lineup choices and two seed choices. These make useful smoke cases. They cannot establish general playing strength. Inspect the [other preview](https://github.com/diegoami/onenil/blob/b2248f0eeb8a559253f9e5faee110a68f1384c89/tools/play_match.py) too. The intended deployed host is still to be confirmed. The [local live exhibition](evidence/issue-2/LIVE-WEB.md) now supports a verified halftime choice in one bundled fixture.
* [Expanded substitutions](https://github.com/diegoami/onenil/pull/627) already merged upstream. The [launch instructions](https://github.com/diegoami/onenil/blob/b2248f0eeb8a559253f9e5faee110a68f1384c89/README.md#L44-L48) describe an opt-in desktop rule. Web support is unverified.
* The [Palace](https://github.com/diegoami/onenil-arena/tree/main/crystal-palace/season7) and [Juventus](https://github.com/diegoami/onenil-arena/tree/main/juventus/season1) reports are failure cases. There is no compulsory formation, sweeper or marking scheme. No shape has been shown superior by controlled tests.

## Order of work

1. **Phase A, prove the controls.** #2 identifies the real demo and shows one applied intervention. Establish the native headless baseline in #4 and the either-side capability in #17 before resuming browser work. #3 defines the policy-facing state and action contract for #4 and #5. #6 establishes trustworthy comparisons. Stop policy tuning if commands fail to reach the engine.
2. **Phase B, deliver a playable opponent.** #7 puts a scripted opponent in the browser as soon as the runner and rules work. #8 studies a small number of tactical questions after #6. #9 turns defensible findings into decisions. #10 evaluates the same policy in batch and browser. #11 publishes a playable build and its evidence. Do not wait for large tactical sweeps before testing the browser.
3. **Phase C, extend to club management.** #12 studies week-to-week decisions and #13 benchmarks seasons. If the confirmed demo requires a club week, bring the necessary part of #12 into Phase B and test the complete web loop before release. Otherwise keep career work off the demo’s critical path.

## First implementation session

Take #2 only. Record the current engine, browser and host revisions, launch instructions, fixture rights and the confirmed demo route. Start one reproducible match. At a legal decision point, compare holding with changing one player or instruction. Verify that history before the action is identical, the engine acknowledges the change and the next browser state reflects it. The score need not differ. If the viewer can only move through precomputed frames, identify the minimal live hook and its owner. Record the failing case and link the upstream dependency. Never emulate success with a changed label. End with a short decision on which boundary #3 should use.

## Responsibilities and evidence

The upstream engine owns football rules, legal moves, timing and outcomes. The web host owns sessions, human controls, display and recovery. The lab owns adapters, experiments, benchmark fixtures, bot decisions and evidence. Keep policy independent of browser selectors. Prefer one shared engine boundary, with a web adapter and a headless adapter. Put host or engine changes in their owning project and link the work. Keep walkthroughs in onenil-arena.

At each decision, provide a side-specific view with a revision and legal actions. The bot returns an action or hold with a reason. The host validates ownership and revision, applies it once and returns the effective state. A pending request is not a completed change. Compare the intended action with actual personnel, roles, marking and instructions. On stale state, refresh. On timeout, safely hold or use the engine’s legal mandatory response. Never block the human or control the other side.

The policy can see only information available to a human in the same mode. No future frames, internal RNG, hidden ratings, opponent plans, save editing or retries for a better result. Keep full telemetry in the evaluator only. Record failures and timeouts in the denominator. Pin engine, host, adapter, rules, fixture, seed, policy and configuration. Store commands and readbacks, raw outcomes and reproduction steps. Use redistributable or synthetic fixtures in public tests. Keep original game files and private saves out of git.

## Substitutions are a capability of the match

| Mode | Expected behaviour | Required boundary tests |
| --- | --- | --- |
| Original 96 | Derive the original allowance, eligible slots and timing from the engine’s tests. | Select the original profile explicitly in desktop comparisons. Never assume a fixed bench in the bot. |
| Expanded competitive | Five per side across the entire match, including extra time. Only the first six reserves are candidates, subject to eligibility. | Accept the fifth, reject the sixth, and carry the used count into extra time. Test each side independently. |
| Expanded friendly | No numerical cap. All nine bench positions are available subject to eligibility. | Allow a legal sixth and all remaining eligible reserves. A substituted player cannot return. |

The upstream desktop launch now defaults to expanded substitutions. Set `ONENIL_EXPANDED_SUBSTITUTIONS=0` when launching or resuming an original-rules desktop comparison. The localhost web fixture explicitly uses original friendly rules. The web adapter must obtain the actual rule profile from the engine, validate it on reconnect and display it. Track eligible identities, pending and completed changes and remaining opportunities. Do not invent extra stoppage limits. Test a reduced bench, injury, red card, cancellation, duplicate acknowledgement and exhausted options. Confirm parity between watched and batch paths. Weigh fatigue, tactical benefit, injury risk and the cost of spending cover. Do not use every substitution by default. [Desktop default change](https://github.com/diegoami/onenil/pull/630) · [Local web fixture](evidence/issue-2/LIVE-WEB.md)

## How to measure Normal difficulty

These are **proposed initial thresholds**, not observed results or permanent product requirements. Agree and freeze them before the first held-out run.

* Compare against a default unchanged XI, a simple role-fit manager and native AI. Verify the AI uses comparable rules and simulation. If it does not, publish that limitation and nominate a comparable reference before testing. Beating the native AI at any cost is not the goal.
* Separate development and evaluation by fixtures and seeds. For each supported release profile, use at least 200 independent paired starts against the primary reference, with at least ten balanced matchups. Swap home and away, counterbalance squad ownership and share initial randomness within a pair where supported. Report diverging random draws after decisions. Do not treat repeats of the same prepared match as independent samples.
* On similar squads, target **45–55% match score** against the reference, counting a win as 1, a draw as 0.5 and a loss as 0. Also require the 95% paired interval to lie within 40–60%. Bootstrap whole pairs, account for repeated fixtures, and show results by venue, matchup and rules. If uncertainty is too wide, gather more independent evidence. A failed build returns to development and gets fresh holdouts.
* Show goal and shot differences, blank matches, three-goal defeats, substitutions, avoidable errors and latency. Test underdog and favourite fixtures separately. Stronger squads should generally do better. Investigate extreme splits even when the average passes.
* Recruit at least six casual and six experienced testers for two matches each, alternating sides and hiding the policy identity. Ask separately about fairness, challenge and obvious blunders. Aim for at least 75% in each group rating play fair and at least two thirds in each rating challenge 2–4 on a five-point scale from trivial to overwhelming. Record human wins, draws and losses, comments and uncertainty. Small panels are a usability check. Missing human evidence leaves calibration open.
* Adjust decision frequency, information processing, tactical variety and choice among similarly good options. Never manipulate scores, secretly weaken the winning side or deliberately sabotage obvious decisions.

## Demo release checklist

- [ ] A real browser game reaches the official result with the candidate bot. The visitor controls only their team. Demonstrate both side assignments where supported.
- [ ] A tactical change and a substitution are visible, confirmed by the engine and retained after reconnect. Pause, half-time, extra time when applicable, restart and a second independent session work.
- [ ] Test original and expanded profiles, both competitive and friendly. If a mode is unavailable through the host, document it and resolve the scope before claiming coverage.
- [ ] No illegal applied actions, duplicate exchanges, stuck games or hidden state access. Proposed budget on a documented reference machine is p95 below 250 ms for bot decisions, with a safe response within one second. Measure end-to-end delay separately.
- [ ] Publish the browser test, exact commands, policy version, timing and difficulty report, screenshots, known limitations and rollback instructions. Record a release, hold or insufficient-evidence decision.

A later arena career requires a separate decision after #13. Compare whole seasons across multiple budgets, board expectations and squad strengths. Report survival, finances, actual youth minutes and results relative to the opposition.
