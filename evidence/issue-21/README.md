# Live management verification

The match-grade debug evidence covers original and expanded profiles, both
clubs at halftime, native outfield injury and dismissal, a matched
substitution-notice treatment, and a synthetic starting keeper injury.
The match result is the Rust caller's native return. The defensive cases
also cover stale, duplicate, unavailable and wrong-side requests, plus no
re-entry.

The Newcastle competitive fixture admitted five expanded changes on the
chosen side and refused the sixth. An original-profile Newcastle keeper
exchange spent the separate keeper allowance. At Blackburn's injury notice
at frame 3532, the treatment admitted 2596 for 2591 in scene 11. Both runs
reached the same notice prefix and ended 2–1. Blackburn's allowance dropped
from seven to six. PSG's allowance remained five.

The production season checks below were also run locally against authorized
runtime inputs. The four T678 tests passed, including the 33 original
allowance cases, five expanded competitive changes including the keeper,
the nine-reserve friendly case and the watched computer benchmarks.
The extra-time kickoff, kick-order screen and shootout engine tests passed.
Those protocol tests exercise the production functions separately from
the debug manifest routes. The input files stayed byte-identical.

```sh
cargo test --manifest-path season/Cargo.toml --release --locked --test t678_allowance -- --nocapture
cargo test --manifest-path season/Cargo.toml --release --locked \
  --test t174_extratime --test t204_order_screen --test t210_shootout
```

[Live notice and keeper evidence](live.json) · [Other scenarios](scenarios.json) · [Capability matrix](../../headless/CAPABILITIES.md)

## Mandatory keeper and cup follow-up

The required keeper cases pin engine `88e0d397`. All three reached
Blackburn’s mandatory notice at tick 3532 with 151009 draws. The unanswered
and invalid cover actions left the snapshot intact. Keeper 2598 took scene
1 on the resumed frame, charged the allowance from seven to six, and
Blackburn–PSG finished 3–1 through the native return.
[Forced keeper receipt](forced-keeper.json)

The cup cases pin `0049df97`. Each hold/script pair shared the trace through
extra time. The original hold matched the T210 stock oracle with 250273
draws and save digest prefix `be9cc134`. Original rules produced 2–4 and 7–8
on penalties, both advancing club 112. Expanded rules produced 3–2 and
2–4, advancing clubs 130 and 112 respectively. All four calendar entries
agreed with the native result after reload.
[Watched cup receipt](watch-cup.json)

The [runner commands](../../headless/README.md) regenerate the full
receipts and compare their replays byte-for-byte.

## Extra-time exchanges

The extra-time batch compares original and expanded hold to an outfield
exchange before the first extra-time half. Original Blackburn replaced
2582 with 2585, used its last outfield change and advanced 3–2 on penalties
after a 1–1 draw. Expanded Blackburn replaced 2582 with 2595, went from
five remaining changes to four and lost 0–1 in extra time. Both pairs
matched from kickoff through regulation and at entry to the native team
screen. The incoming player appeared in the first resumed tick and the
outgoing player stayed off through extra time. The native cup advancement
rule selected the same winner after reloading each of the four season
images. [Extra-time evidence](watch-cup-extra.json)

## Natural keeper dismissal

The T252 new-game fixture reaches week 12 from clocks `(12, 3)` and
`(10, 3)` with club 4 managed. At minute 67, native event `0x33` sends
keeper 61 off. The ten-second required offer appears on tick 1062.
The native team screen moves fit player 62 from position 1 to keeper
when the script enters Space, Home, R, Escape, and Return. Player
62 occupies the keeper's scene in the first resumed tick. Player 61
stays off and the watched match completes week 12.

```sh
ONENIL_ORIGINALS="$ORIGINALS_PARENT" cargo test --manifest-path season/Cargo.toml --release --locked \
  --test t252_new_game_watched the_managed_side_can_finish_after_its_keeper_is_sent_off
```

`ORIGINALS_PARENT` contains the authorized `One-Nil96` directory. This is
a dismissal witness. The distinct natural keeper injury is still open.

[Engine test and fixture revision](https://github.com/diegoami/onenil/blob/3dc743a660478271961aadc141e9f5aafd269f08/season/tests/t252_new_game_watched.rs)

## Second extra-time exchanges and quota refusal

With one outfield change saved, Blackburn replaced 2590 with 2591 at
the second screen and advanced 8–7 on penalties. In both of the spent
arms, Blackburn used its last outfield change at the first screen.
When the script tried an outfield pick at the second screen, the native
quota message appeared and the XI and both allowances stayed intact.
The pair produced the same full match trace, draw trace and published
season image. Each pair matched through the first half of extra time.
[Second-screen evidence](watch-cup-second-extra.json)
