# Native desktop halftime intervention

**Verified on the bundled Blackburn–PSG fixture.** A scripted exchange through the native window put T Gale (`2592`) in I Pearce’s (`2582`) place. The desktop match worker showed Gale in scene 2 on the first frame after the decision. The window showed the same player in its first observed resumed view and saved him in first-team slot 2. This completes the desktop baseline. The browser intervention still depends on the live web boundary. [Desktop issue #15](https://github.com/diegoami/Onenil-lab/issues/15) · [Lab issue #2](https://github.com/diegoami/Onenil-lab/issues/2) · [Upstream web issue #628](https://github.com/diegoami/onenil/issues/628)

## What ran

Engine, worker and desktop window all came from `diegoami/onenil` commit `b2248f0eeb8a559253f9e5faee110a68f1384c89`. The native software window ran on Linux X11. The bundled fixture materializes a project-owned campaign projection with pinned factual inputs. Each window loaded a byte-identical copy of that snapshot. The match used the computed Blackburn–PSG path, a separate process that pauses on an owned engine image at `0AB9:7E4A` and waits for one validated command. The first half is computed before kickoff playback. The worker computes the continuation only after receiving hold or the witnessed replacement. The window attaches the confirmed continuation and saves the result and roster through the normal desktop flow. [Worker decision and continuation](https://github.com/diegoami/onenil/blob/b2248f0eeb8a559253f9e5faee110a68f1384c89/desktop/faithful/src/live_worker.rs#L113-L185) · [Completion handling](https://github.com/diegoami/onenil/blob/b2248f0eeb8a559253f9e5faee110a68f1384c89/desktop/faithful/src/controller.rs#L509-L575) · [Bundled fixture provenance](https://github.com/diegoami/onenil/blob/b2248f0eeb8a559253f9e5faee110a68f1384c89/campaign/fixtures/source.json)

| Observation | Hold | Scripted exchange |
| --- | --- | --- |
| Halftime, 46 minutes | 1–1, Pearce in the XI | Identical prefix of 1,765 frames, score, events and pitch markers |
| Engine acknowledgement | No replacement | Outgoing `2582`, incoming `2592`, first-team slot 2 and bench slot 12 |
| First resumed engine frame | Scene 2 has Pearce | Scene 2 has Gale. The other 21 player identities match hold. |
| Desktop pitch readback | Scene 2 has Pearce at observed frame 1,772 | Scene 2 has Gale at observed frame 1,769 |
| Completed and saved | Blackburn 1–4 PSG, Pearce remains a starter | Blackburn 1–2 PSG, Gale starts and Pearce occupies bench slot 12 |

The automated check compares every first-half frame and its commentary and pitch markers across the two branches. It verifies that the completion preserves that prefix and binds to the same worker request, reads the replacement acknowledgement, compares the first resumed on-pitch identities and asserts the native full-time return `0AB9:EBE2`. In the window, the same worker remained assigned between halftime and resume. The saved result carries the original snapshot digest in both branches. Both runs completed the bundled fixture’s result and club-week screens, then stopped at the menu. These two outcomes establish causality for the fixture. They carry no estimate of tactical benefit. [Worker tool](check_desktop_worker.py) · [Worker readback](desktop-worker-receipt.json) · [Window readback](desktop-window-receipt.json)

## Substitution profiles

The bundled desktop worker exposes one witnessed exchange through `ReplaceVerified` at its interval, with the original fixture showing seven substitutions remaining. Running both branches with `ONENIL_EXPANDED_SUBSTITUTIONS` unset and again with it set to `1` produced identical worker receipts. The worker request carries the campaign and match identity. The desktop reads the flag into `SubstitutionRules` for the **live season week** path and passes it through to `Machine::advance_with_substitution_rules`. [Desktop option](https://github.com/diegoami/onenil/blob/b2248f0eeb8a559253f9e5faee110a68f1384c89/desktop/faithful/src/application.rs#L89-L95) · [Season week handoff](https://github.com/diegoami/onenil/blob/b2248f0eeb8a559253f9e5faee110a68f1384c89/desktop/faithful/src/week.rs#L354-L379)

The original profile was the default at the revision used in this desktop receipt. The season implementation derives each side’s original count from the engine table, adjusts for unavailable players at kickoff and handles the original keeper allowance. Expanded competitive uses up to six reserve places, five changes per side across the match including extra time, and the same pool for goalkeeper changes. Expanded friendlies use up to nine bench places and permit every eligible reserve. The substitution path still excludes a player taken off. Upstream T292 supplies acceptance tests for the profiles, including pool exhaustion and friendly bench use. Those cases use the upstream original-backed test fixtures. The lab’s synthetic short-match witness exercises one original-profile swap. The window pair establishes the bundled fixture’s supported exchange and cannot establish the season’s expanded-profile browser parity. [T292 change](https://github.com/diegoami/onenil/pull/627) · [Season quota setup](https://github.com/diegoami/onenil/blob/b2248f0eeb8a559253f9e5faee110a68f1384c89/season/src/week/shown.rs#L193-L236) · [Upstream rule tests](https://github.com/diegoami/onenil/blob/b2248f0eeb8a559253f9e5faee110a68f1384c89/season/tests/t678_allowance.rs) · [Lab synthetic witness](season-receipt.json)

Upstream T293 changed normal desktop launches to expanded substitutions. Set `ONENIL_EXPANDED_SUBSTITUTIONS=0` for original-rules comparisons on the newer desktop. The lab’s live web exhibition identifies its rule profile independently. [T293 change](https://github.com/diegoami/onenil/pull/630) · [Web receipt](LIVE-WEB.md)

## Reproduction

Use Linux with X11 for the window and Python 3 for the worker check. From the lab checkout, set `upstream` to a separate checkout of the pinned `diegoami/onenil` commit. The `onenil-campaign new` command below only materializes its fixed `Campaign::initial()` fixture as JSON. It does not enter the desktop new-game flow. Neither the fixture copies nor the observed campaign state belong in Git.

```sh
lab="$PWD"
upstream="$(realpath ../onenil-issue2)"
run_dir="$(mktemp -d "$lab/../desktop-proof.XXXXXX")"
cd "$upstream"
git checkout --detach b2248f0eeb8a559253f9e5faee110a68f1384c89
export CARGO_TARGET_DIR="$run_dir/target"
python3 desktop/faithful/fetch_font.py
cargo build --release --locked --manifest-path desktop/faithful/Cargo.toml --features software
cp "$CARGO_TARGET_DIR/release/onenil-desktop" "$run_dir/onenil-desktop"
cargo run --release --locked --manifest-path campaign/Cargo.toml -- new "$run_dir/fixture.json"
python3 "$lab/evidence/issue-2/check_desktop_worker.py" \
  "$run_dir/onenil-desktop" "$run_dir/fixture.json" > "$run_dir/worker.json"
cargo test --locked --release --manifest-path desktop/faithful/Cargo.toml --test live_desktop
cp "$run_dir/fixture.json" "$run_dir/hold.json"
cp "$run_dir/fixture.json" "$run_dir/change.json"
env -u ONENIL_EXPANDED_SUBSTITUTIONS "$run_dir/onenil-desktop" --root "$upstream" \
  --load --save "$run_dir/hold.json" --observe "$run_dir/hold-observe.json"
```

In each window, press Enter to open match setup and Enter to start. At halftime, press Enter then Space to open the squad. For hold, press Escape then Enter to resume. For the exchange, press Enter on the preselected Pearce, Down ten times to Gale, then Enter to confirm and resume. At full time press Enter, Space through Cash Flow, Space through Transfer News, then F7 at the menu. Run the same command with `change.json` and `change-observe.json` to repeat the exchange branch. Read the observed `pitch_markers` and saved `played_fixture` and `club.first_team`. The window may render several frames between reads. The worker receipt checks the exact first resumed frame. The five existing `live_desktop` integration tests also passed. The older T78 standalone window driver assumes a previous startup and result screen flow. [Upstream checker follow-up](https://github.com/diegoami/onenil/issues/629)
