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
