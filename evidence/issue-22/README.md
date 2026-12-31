# Paired debug pilot

The engine revision was `08c9de98fa836da3b679b56cdb852b14d303f2a5`.
Two fixture starts and reversed club assignments produced 16 completed
arms. Each assignment included hold, personnel, individual passing
instruction, and both edits. All treatment prefixes matched their hold.
No request was refused and no worker timed out in the pilot.

| Arm | Mean paired change in goal difference | Standard error across fixture means |
| --- | ---: | ---: |
| Personnel | 0.00 | 0.50 |
| Individual instruction | −0.75 | 0.75 |
| Combined | 0.00 | 0.50 |

The calculations average the reversed assignments within each start. The
sample covers two preparations and demonstrates reproducible intervention.
The receipt includes every arm's effective state, the official result and
the first post-interval draw block that differs from hold.

The scenario commands reproduce a PSG lead at minute 75, a Blackburn
outfield injury with an optional notice at minute 81, and a Blackburn
dismissal at minute 65. The Newcastle–Blackburn competitive recipe separately
checks original goalkeeper cover and the expanded fifth and refused sixth
substitution. The live manifest includes an already-injured starting keeper
and verifies the fit replacement on the first frame. A natural in-play keeper
injury remains unverified.

```sh
python headless/run.py batch headless/debug-pilot.json --upstream "$onenil" --debug > pilot.json
python headless/run.py replay pilot.json --upstream "$onenil" --debug > replay.json
python headless/run.py batch headless/debug-scenarios.json --upstream "$onenil" --debug > scenarios.json
python headless/run.py batch headless/debug-live.json --upstream "$onenil" --debug > live.json
```

[Paired results](pilot.json) · [Scenario evidence](../issue-21/scenarios.json) · [Capability matrix](../../headless/CAPABILITIES.md)
