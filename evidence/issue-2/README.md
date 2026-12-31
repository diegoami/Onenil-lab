# Issue #2 · Live match intervention

This report records the baseline before the live web exhibition was added. A paired test applied one legal halftime substitution in the production season engine. The local watched and quick-result previews rejected the attempted change at halftime. Both replayed or computed the same next browser frame as their hold runs. The later browser proof and reproduction use the new localhost route. [Live web evidence](LIVE-WEB.md) · [Lab issue #2](https://github.com/diegoami/Onenil-lab/issues/2) · [Upstream issue #628](https://github.com/diegoami/onenil/issues/628)

## Routes and ownership

Engine, Python HTTP hosts and browser JavaScript all came from `diegoami/onenil` main at `b2248f0eeb8a559253f9e5faee110a68f1384c89`. The repository documents localhost previews. Its GitHub metadata showed no homepage or Pages site, and the deployments API returned an empty list. A production URL, hosting project and deployed revision remain unconfirmed. The tested route in each host is `/`. Neither preview includes a club week or an official career result. [Upstream revision](https://github.com/diegoami/onenil/commit/b2248f0eeb8a559253f9e5faee110a68f1384c89) · [Upstream launch instructions](https://github.com/diegoami/onenil/blob/b2248f0eeb8a559253f9e5faee110a68f1384c89/README.md#development-history)

| Path | Session and frame ownership | Human controls |
| --- | --- | --- |
| Watched at `http://127.0.0.1:8041/` | One Python `Match` per process. Preparation constructs a Rust `NativePreparedWatchedSession`, calls `finish()` through the native full-match return and projects the ticks into cached frames. Browser steps consume up to eight existing frames and stop at the recorded whistle. Halftime Continue changes the playback phase before requests for the remaining frames. | Two starting XIs and two seed choices. Prepare, kick off, pace, pause/resume, continue at halftime and restart. The browser has spectator controls. |
| Quick result at `http://127.0.0.1:8040/` | One Python `Match` per process retains one Rust `NativeExhibitionSession`. Prepare/restart sets up the XI and seed. Each browser step invokes Rust `step()` and projects `view_state()` with formation, player IDs, goals and engine AI exchanges. Halftime Continue invokes `continue_without_changes()`. | Same setup choices and playback controls. The browser has no role, instruction or substitution editor. |
| Live season in the desktop app | A Rust week worker owns a `season::Machine`. `advance_with_substitution_rules` drives the week and sends match, team-screen and result data to the desktop feed. The feed answers key requests while the engine is waiting. The season halftime routine applies team edits and resumes the same state, then records the result in the club calendar. | The desktop app can use watched or short-match play, a live bench and the club-week flow. The `ONENIL_EXPANDED_SUBSTITUTIONS=1` option is passed here. The previews expose no corresponding rules choice or rules readback. |

Both Python servers bind to loopback, serve one shared match across tabs and have no browser-side team assignment. The watched JavaScript maps Kick off and Continue to `/api/start` and `/api/continue`, and sends `/api/step` while running. The response supplies player identities rendered on the pitch. The watched label “Live” indicates the viewer is advancing. Native calculation of all frames, including native decisions, already happened during preparation. The quick preview shows the distinct case where an engine advances live, but the host offers only hold at the halftime boundary. [Watched host](https://github.com/diegoami/onenil/blob/b2248f0eeb8a559253f9e5faee110a68f1384c89/tools/play_watched.py#L75-L94) · [Watched browser](https://github.com/diegoami/onenil/blob/b2248f0eeb8a559253f9e5faee110a68f1384c89/web/watched/app.js#L91-L124) · [Quick host](https://github.com/diegoami/onenil/blob/b2248f0eeb8a559253f9e5faee110a68f1384c89/tools/play_match.py#L78-L133) · [Desktop week worker](https://github.com/diegoami/onenil/blob/b2248f0eeb8a559253f9e5faee110a68f1384c89/desktop/faithful/src/week.rs#L329-L422) · [Season halftime](https://github.com/diegoami/onenil/blob/b2248f0eeb8a559253f9e5faee110a68f1384c89/season/src/week/fulltime.rs#L43-L102)

## Paired observations

**Browser.** Use the reference XI and seed `64` in each preview. Run the match with Continue at halftime, then restart and repeat from the same start. The check compares all first-half step responses, the full halftime response, the first step after Continue and full time. At halftime of the second run it sends a proposed player swap (`2590` out, `2593` in) to `/api/substitute` with the preview's action header. That route returns HTTP 400 `unsupported request`. Applying the reserve XI at `/api/configure` returns HTTP 409 `restart before changing the lineup or seed`. This probes the missing interface. The browser cannot provide the legal-action set for the proposed swap.

| Preview | Frames ready before kickoff | Identical first-half HTTP step responses | Halftime step | First step after Continue | Full time in browser order |
| --- | ---: | ---: | ---: | ---: | --- |
| Watched | 4,199 | 255 | 2,033 | 2,041 | Blackburn 2–1 Sheffield Wed |
| Quick result | No frame cache | 46 | 46 | 47 | Sheffield Wed 1–3 Blackburn |

The rejected requests left the halftime state intact. The UI pitch IDs matched the host at the decision and the first rendered frame after Continue. Within each pair, the first second-half response and the full-time response matched. [Browser receipt](browser-receipt.json) · [Browser check](check_previews.py)

**Season engine.** One synthetic competitive fixture with Watch match off, original substitution rules and starting seed `120` (`4 + 58 × 2`). The test clones the input and starts the same match twice using production `shown::play`. Both branches open the actual halftime team screen. The hold branch leaves it without an exchange. The change branch gives one scripted exchange for club `130`, starter `501` for eligible reserve `511`. The control and intervention branches had identical complete data-segment and saved-world digests before the screen. The readback at team-screen return showed `511` in the active scene list, `501` moved to the bench and marked off, the outfield allowance dropping from two to one, and an unchanged opposing XI. The clock still showed 45 minutes remaining. Both branches reached 0–0 at full time. The incoming player's fitness fell from 100 to 90 after playing the second half, while the same player stayed at 100 on the hold bench. This test exercises the season's short-match control path with a script standing in for the bot. Browser integration and a watched-season substitution run are pending. [Season receipt](season-receipt.json) · [Synthetic fixture and test](season_halftime.rs)

## Reproduce from a fresh clone

Run from the root of `Onenil-lab` with Rust, Python 3.12 or newer, Chromium and `jq` installed. The browser receipt records the extension binary digest and browser versions. The season probe ran with `rustc 1.101.0`. The commands below use a disposable upstream checkout for the temporary integration test.

```sh
lab_root="$PWD"
onenil_root="$lab_root/../onenil-issue2"
git clone https://github.com/diegoami/onenil.git "$onenil_root"
git -C "$onenil_root" checkout --detach b2248f0eeb8a559253f9e5faee110a68f1384c89
cd "$onenil_root"
python3 -m venv .cache/venv
. .cache/venv/bin/activate
python -m pip install maturin==1.16.0 playwright==1.62.0
maturin develop --manifest-path engine/Cargo.toml --features python --release --locked
python "$lab_root/evidence/issue-2/check_previews.py" "$onenil_root" --chromium /usr/bin/chromium > browser.json
cp "$lab_root/evidence/issue-2/season_halftime.rs" season/tests/lab_issue2_halftime.rs
cargo test --locked --release --manifest-path season/Cargo.toml --test lab_issue2_halftime -- --nocapture > season.log
jq -R 'fromjson?' season.log > season.json
```

The browser script starts and stops both unmodified servers on temporary loopback ports. To inspect manually, run `python tools/play_watched.py` or `python tools/play_match.py` and open the matching default route above. The watched fixture is the upstream `engine/tests/fixtures/prepared_match/admission.json` (`842f1453cae4ba9ab626d7e57316494cfe7e70f64ea80e746c3834de0e12989f`). The quick fixture is upstream `demo/exhibition.json` (`4f81a6759ab816754c71787c38ddbe258ea9d55cc4bb9a6e185c02eb09a7af07`). Both use the upstream project’s published factual inputs and its own presentation. The lab references those files without copying them. The season test generates its own clubs, players, world and table values in memory. All runs used zero original assets or private saves. [Upstream artifact policy](https://github.com/diegoami/onenil/blob/b2248f0eeb8a559253f9e5faee110a68f1384c89/docs/artifacts.md)

## Boundary proposed in the baseline

The baseline proposed an engine-owned, side-scoped decision point with the web host owning the session and projecting applied state. The initial slice needs to pause at halftime, validate a hold or substitution against the current revision and rules, return the effective XI before resume, then emit the first continuing frame. The upstream implementation uses the watched engine’s retained match and original interval transaction. The lab policy should consume the decision state and applied readback without depending on UI selectors, input keys or prepared frame caches. [Upstream implementation](https://github.com/diegoami/onenil/pull/631) · [Browser proof](LIVE-WEB.md)
