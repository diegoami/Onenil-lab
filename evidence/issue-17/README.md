# Either-side halftime exchanges

The pilot used the engine at `a523473d3babca2805b41029d2e3029a9b810551`, with the original Blackburn–PSG friendly and expanded Newcastle–Blackburn competitive preparations. It reached `0AB9:EBE2` in all 11 arms. Hold and treatment for each assignment had identical first-half native traces. The receipt includes both teams' paused and effective XIs and the first resumed scene reads.

| Fixture and club | Substitution | Scene | Ordinary allowance | Hold score | Treatment score |
| --- | --- | --- | --- | --- | --- |
| Blackburn–PSG / Blackburn 130 | 2582 → 2592 | 2 | 7 → 6 | 1–4 | 1–2 |
| Blackburn–PSG / PSG 17 | 323 → 335 | 14 | 7 → 6 | 1–4 | 2–2 |
| Newcastle–Blackburn / Newcastle 122 | 2435 → 2423 | 3 | 5 → 4 | 2–2 | 1–0 |
| Newcastle–Blackburn / Blackburn 130 | 2591 → 2596 | 22 | 2 → 1 | 2–2 | 1–1 |

Three original-rules hold arms agreed with the uninterrupted stock trace. The PSG rejection arm refused an action on a native-controlled club, an action at the wrong phase, a stale revision, a foreign player, a duplicate ID and re-entry. Its native trace matched the clean PSG exchange. The both-scripted case accepted an exchange for each club on the same retained friendly.

```sh
python headless/run.py batch headless/debug-halftime.json --debug --upstream "$onenil" > halftime.json
python headless/run.py replay halftime.json --debug --upstream "$onenil" > halftime-replay.json
```

[Checkpoints and input hashes](halftime.json) · [Engine #632](https://github.com/diegoami/onenil/issues/632)
