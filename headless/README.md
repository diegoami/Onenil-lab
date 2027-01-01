# Headless One-Nil matches

The runner calls `NativePreparedWatchedSession` directly. Each manifest case starts a fresh Rust match, reaches the owned halftime stop, logs each scripted request and resumes the same match through its official return. It uses the engine checkout’s pinned fixture loader and match projection as library functions. It starts no HTTP host, browser, window or club week. [Smoke manifest](smoke.json) · [Verified receipt](../evidence/issue-4/smoke-receipt.json)

## Run and replay

Use Python 3.12 or newer and Rust. Start from the lab checkout and use a disposable upstream checkout at `6a58d86cebb377b33b3fc228a49788772b8aec19`. The evidence was generated from its merge parent `c65c0d184ca5655d20c7515def725a54e4b930a3`, which has the identical Git tree. The runner checks the source tree and records the loaded extension digest. Build the extension in the environment you use for the run.

```sh
lab="$PWD"
run_dir="$(mktemp -d "$(dirname "$lab")/onenil-headless.XXXXXX")"
git clone https://github.com/diegoami/onenil.git "$run_dir/onenil"
onenil="$run_dir/onenil"
git -C "$onenil" checkout --detach 6a58d86cebb377b33b3fc228a49788772b8aec19
python3 -m venv "$run_dir/venv"
. "$run_dir/venv/bin/activate"
python -m pip install maturin==1.16.0
(cd "$onenil" && maturin develop --manifest-path engine/Cargo.toml --features python --release --locked)

python -m unittest discover -s tests -v
python headless/run.py run headless/smoke.json --upstream "$onenil" > "$run_dir/smoke.json"
python headless/run.py replay "$run_dir/smoke.json" --upstream "$onenil" > "$run_dir/replay.json"
```

The manifest specifies the engine revision, fixture, rules and ordered cases. Edit a copy of the manifest to change requests or add independent cases. Each request targets a club at the scheduled `half-time` stop with revision `0`. One accepted action consumes that decision. If the script leaves it open, the runner holds and records the default. Malformed, wrong-phase, stale, unavailable and duplicate actions stay in the receipt. Replay checks each case’s event log, decisions, effective state, checkpoints and trace digests. A failed match remains in the output and makes the batch exit unsuccessfully.

For an independent check, run the native desktop worker in its pipe mode. The campaign tool creates a disposable file from the project’s bundled fixture. It does not initialize a career or use a personal save.

```sh
cargo build --manifest-path "$onenil/desktop/faithful/Cargo.toml" --release --locked --bin onenil-desktop
cargo run --manifest-path "$onenil/campaign/Cargo.toml" --release --locked -- new "$run_dir/desktop-fixture.json"
python headless/check_smoke.py "$run_dir/smoke.json" "$run_dir/replay.json" \
  --upstream "$onenil" \
  --desktop-worker "$onenil/desktop/faithful/target/release/onenil-desktop" \
  --desktop-fixture "$run_dir/desktop-fixture.json" > "$run_dir/smoke-receipt.json"
```

## Verified baseline

All four cases replayed exactly. The smoke check also compares explicit hold with an uninterrupted native match and compares the two scripted branches with independently launched desktop workers. The desktop parity check compares clock, score, and the 22 pitch identities at kickoff, halftime, first resume and full time.

| Observation | Hold | Exchange |
| --- | --- | --- |
| Kickoff and halftime | Same kickoff, seed 59 and 1,765 reached frames | Same halftime score of 1–1 and the same native prefix digest |
| Effective halftime lineup | Pearce (`2582`), seven substitutions left | Gale (`2592`), six substitutions left |
| First resumed frame | Frame 1,766, Pearce in scene 2 | Frame 1,766, Gale in scene 2 |
| Official result | Blackburn 1–4 PSG at native return `0AB9:EBE2` | Blackburn 1–2 PSG at the same native return |

A case that submits a wrong-side action, wrong phase, stale revision, unavailable exchange, valid exchange and duplicate ends with the exact same native trace as the clean exchange. The score difference is an observation from one controlled fixture. [Smoke receipt](../evidence/issue-4/smoke-receipt.json)

## Coverage and upstream work

- The bundled fixture runs the original friendly profile and admits one verified Blackburn substitution. The runner rejects an unsupported profile before kickoff and a PSG request at the decision boundary. The manifest is an experiment script. The policy-facing contract in #3 and authority for either side in #17 are open. [Lab #3](https://github.com/diegoami/Onenil-lab/issues/3) · [Lab #17](https://github.com/diegoami/Onenil-lab/issues/17)
- Both sides’ visible event logs are recorded. Shot commentary, bookings and dismissals are marked by native event type. The scripted exchange is recorded in the native interval acknowledgement even when the commentary does not announce it. Official attempts and on-target counts are `null`. The prepared API supplies instruction bytes only for the two managed bench-screen players at halftime.
- The upstream T678 season allowance tests returned early because no original files were present. Enabling Watch match in the existing synthetic short-match witness stopped in the native driver at `0AB9:7C3F` on a missing data byte before halftime. The upstream dependency tracks a self-contained watched-season fixture, either-side controls and an expanded-rules run. [Upstream #632](https://github.com/diegoami/onenil/issues/632)

## Local debug runs

Use the engine revision from the manifest you select. Build the Python
extension from that checkout with the same `maturin develop` command above.
The debug command checks the full commit and the checkout status and hashes
the fixture inputs and loaded extension. Each case opens a fresh Rust session
in a separate process.

```sh
python headless/run.py batch headless/debug-pilot.json --upstream "$onenil" --debug > pilot.json
python headless/run.py replay pilot.json --upstream "$onenil" --debug > replay.json
python headless/run.py batch headless/debug-setup.json --upstream "$onenil" --debug > setup.json
python headless/run.py batch headless/debug-live.json --upstream "$onenil" --debug > live.json
python headless/run.py batch headless/debug-roles.json --upstream "$onenil" --debug > roles.json
python headless/run.py scenario headless/debug-scenarios.json --case psg-late-lead \
  --upstream "$onenil" --debug > late-lead.json
python headless/run.py scenario headless/debug-scenarios.json --case blackburn-injury \
  --upstream "$onenil" --debug > injury.json
python headless/run.py scenario headless/debug-scenarios.json --case blackburn-dismissal \
  --upstream "$onenil" --debug > dismissal.json
python headless/run.py scenario headless/debug-live.json --case synthetic-keeper-injury \
  --upstream "$onenil" --debug > keeper-injury.json
```

The `debug-halftime.json` manifest retains the first bilateral exchange
checkpoint and its earlier engine pin. The setup, scenario and pilot manifests
use the later setup and telemetry adapter. The live manifest pins the
separate native-notice revision. The roles manifest pins the role, marking
and bench selection extension.

Each case declares the fixture, rules and controller for both club IDs.
A request supplies a unique action ID, club, phase, revision and a decision
ID in the form `case-id/phase/club-id`. Setup and halftime have independent
revisions starting at zero. Accepted actions advance only that club's
revision. A hold closes that club's decision. A scripted request targeting a
native-controlled club is refused. Requests at a stop are applied in manifest
order, and each eligible bench and allowance read takes the previous accepted
edit into account.

- `starter` selects the player for a starting slot from the eligible bench.
  The earlier setup manifest covers same-role choices. The roles revision also
  accepts an available outfield reserve into a different outfield role.
- `reserve` selects an eligible member of the club squad outside the current
  match bench for one of the allotted bench slots before kickoff. The profile
  determines the resulting allowance.
- `role` sets an available starting outfield player's current role before
  kickoff. The native engine rebuilds the shape.
- `marking` selects an eligible opposing outfield player at setup or halftime.
  A target of zero protects a zone and null follows the team. Team instruction
  row 8 selects zonal or man-to-man marking.
- `substitute` exchanges an occupied live slot with a legal reserve at halftime.
- `team-instruction` takes the native instruction row and an on or off value
  at setup or halftime.
- `player-instruction` takes a stable player ID, an instruction row and true,
  false or null. Null follows the team. The receipt samples the effective
  setting during play and records where the observed value differs.
- `fixed` applies a desired setting after explicit requests at each declared
  legal stop. The engine is free to change the value between those stops.
- `notices` binds a scripted club's exchange to an exact native substitution
  notice tick. The receipt contains a digest of the reached prefix, the
  effective state, the first resumed scene and any unreached requests.
- `keeper_injury` declares an already-injured starting keeper in the bundled
  Blackburn–PSG fixture. The case must select fit cover at setup.

The timeout defaults to 180 seconds per case. A timed-out process is killed
and the case remains in the output with status `timeout`. An abnormal exit
is reported as `worker-lost`. Replay verifies the semantic outcome and
comparison. To retry a failed case from its pinned start, use the same
scenario command and write the new receipt to a separate file.

The paired pilot compares the full result in club-relative score order,
verifies identical reached prefixes and reports the first divergent block of
128 post-interval draws. Uncertainty uses one mean per fixture start,
averaging the reversed assignments within that start. A two-start standard
error is descriptive evidence for the harness.

[Capability matrix](CAPABILITIES.md) · [Halftime evidence](../evidence/issue-17/README.md)

### Required live goalkeeper cover

`debug-forced-keeper.json` uses Blackburn–PSG seed 17. At the already
pending native injury stoppage on tick 3532, the fixture sets goalkeeper
2581's fitness to zero. The game raises a required substitution prompt.
The unanswered and wrong-role cases stop with the same XI, allowance, and
draw count. The accepted case reads keeper 2598 in the first resumed scene
and follows the match through the native result. The injury to the
goalkeeper is synthetic.

```sh
python headless/run.py batch headless/debug-forced-keeper.json --debug --upstream "$FORCED_CHECKOUT" > forced.json
python headless/run.py replay forced.json --debug --upstream "$FORCED_CHECKOUT" > forced-replay.json
cmp forced.json forced-replay.json
```

Build and install the pinned engine binding in the runner's environment as
for the other prepared debug manifests.

### Watched cup week

`debug-cup.json` pins the native T210 season route. It needs the
user's locally authorized `SAVE1.1-0`, `ENGL-95.DAT`, and `1-0.EXE` in
one directory. Use a clean checkout at the manifest revision to build the
worker. The receipt includes hashes and observed game data. The runner
checks that the originals stay byte-for-byte identical.

```sh
cargo build --manifest-path "$CUP_CHECKOUT/season/Cargo.toml" --release --locked --example debug_cup
python headless/run.py batch headless/debug-cup.json --debug --upstream "$CUP_CHECKOUT" \
  --originals "$ONENIL_ORIGINALS" --season-worker "$CUP_WORKER" --jobs 4 > cup.json
python headless/run.py replay cup.json --debug --upstream "$CUP_CHECKOUT" \
  --originals "$ONENIL_ORIGINALS" --season-worker "$CUP_WORKER" --jobs 4 > cup-replay.json
cmp cup.json cup-replay.json
```

Set `CUP_WORKER` to `release/examples/debug_cup` under the Cargo target
directory. `scenario --case expanded-swap-first-two` runs the scripted
expanded case by itself. Each paired batch compares the entire native
match prefix through both extra-time halves, then sends the kick-order
keys for the human club. The receipt checks the published score and
advancing club after the disposable season image is reloaded.

### Extra-time team screen

Use `debug-cup-extra.json` with the cup build and the local originals
described above. The manifest pairs native hold with a first-extra-time
exchange in each profile. Slots count from one in the native squad list.
The early original and expanded benches admit different reserve slots.

```sh
python headless/run.py batch headless/debug-cup-extra.json --debug --upstream "$CUP_CHECKOUT" \
  --originals "$ONENIL_ORIGINALS" --season-worker "$CUP_WORKER" --jobs 4 > cup-extra.json
python headless/run.py replay cup-extra.json --debug --upstream "$CUP_CHECKOUT" \
  --originals "$ONENIL_ORIGINALS" --season-worker "$CUP_WORKER" --jobs 4 > cup-extra-replay.json
cmp cup-extra.json cup-extra-replay.json
```

The pair matches through regulation and reaches the same first extra-time
team screen. The worker verifies allowance carryover, charges the change,
and reads the new XI in the first tick of extra time. It checks the
calendar winner after a reload whether the tie is settled in play or on
penalties.

### Second extra-time team screen

Use `debug-cup-second-extra.json` with the cup build and local originals.
The original-rules batch pairs a change saved for the second extra-time
screen with native hold. A second pair spends the last outfield change
at the first screen, then compares attempting an outfield pick at the
second screen with holding. Each pair matches through the first half of
extra time and reaches the same second-screen state.

```sh
python headless/run.py batch headless/debug-cup-second-extra.json --debug --upstream "$CUP_CHECKOUT" \
  --originals "$ONENIL_ORIGINALS" --season-worker "$CUP_WORKER" --jobs 4 > cup-second-extra.json
python headless/run.py replay cup-second-extra.json --debug --upstream "$CUP_CHECKOUT" \
  --originals "$ONENIL_ORIGINALS" --season-worker "$CUP_WORKER" --jobs 4 > cup-second-extra-replay.json
cmp cup-second-extra.json cup-second-extra-replay.json
```

The refused pick leaves the native XI and both allowances unchanged.
The runner also compares the full play trace, random draws, and published
result against the matching hold arm.
