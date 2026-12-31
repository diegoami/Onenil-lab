# Live web halftime intervention

The localhost Blackburn–PSG exhibition applies one legal scripted substitution on a retained Rust match. In Chromium, the substitution updated the effective XI and reduced the allowance while halftime was still paused. The first resumed frame rendered the incoming player in the same scene. [Lab issue #2](https://github.com/diegoami/Onenil-lab/issues/2) · [Upstream issue #628](https://github.com/diegoami/onenil/issues/628)

| Observation | Hold | Scripted substitution |
| --- | --- | --- |
| Reached halftime | 1–1 at minute 46 | Same 1,765 frames and 221 step responses through halftime |
| Effective XI while paused | I Pearce (`2582`) | T Gale (`2592`) replaces Pearce at engine boundary `0AB9:7E4F` |
| Substitutions left | 7 | 6 |
| First resumed frame | Frame 1,766, scene 2 shows Pearce | Frame 1,766, scene 2 shows Gale |
| Official result | Blackburn 1–4 PSG | Blackburn 1–2 PSG |

Both matches reached native return `0AB9:EBE2`. Wrong-side and repeated stale submissions returned HTTP 409 and left the host state unchanged. The engine regression asserts that the change occurred with the same clock and tick number and before the second-half driver ran. The browser check compares reached frame and event responses and uses the visible controls for both decisions. The two scores record outcomes from this one fixture. [Browser test](check_live_browser.py) · [Browser receipt](live-web-receipt.json)

## Route, ownership and limits

`http://127.0.0.1:8041/` is the route when launched with `tools/play_live_watched.py`. The Python localhost host owns one shared exhibition and its managed Blackburn side. Rust prepares the first half, stops at the interval, applies the original bench transaction on the same image, and computes the remainder only after Continue. The browser renders reached projections and the effective XI. The earlier complete-match preview remains available through `tools/play_watched.py` and the quick viewer is on port 8040. This test establishes an interactive interval in one local fixture. No hosted route, multi-user sessions, broader tactics, other fixtures or expanded substitution support were verified. The exhibition ends at the match result and has no club week. [Earlier preview comparison](README.md) · [Desktop comparison](DESKTOP.md)

The fixture reads pinned published fresh preparation, period support, interval support and factual club and player names. It uses no private saves or original assets. The host reports the original friendly rule profile and refuses to launch under `ONENIL_EXPANDED_SUBSTITUTIONS=1`. Expanded is the default for normal desktop launches since upstream PR #630. The combined revision passed the season CI job and native desktop worker check, and reproduced the same Chromium match evidence. Inspection during headless verification showed that the T678 allowance cases return early without the original game files. Their green test status does not establish expanded-rule execution. [Substitution rule audit](DESKTOP.md#substitution-profiles) · [Desktop default change](https://github.com/diegoami/onenil/pull/630) · [T678 fixture prerequisite](https://github.com/diegoami/onenil/blob/6a58d86cebb377b33b3fc228a49788772b8aec19/season/tests/support/t678.rs#L208-L220)

## Reproduction

Use Linux with a compatible Chromium executable, Python 3.12 or newer and Rust. Run the commands from `Onenil-lab` alongside a separate `onenil` checkout at `c65c0d184ca5655d20c7515def725a54e4b930a3`. The check starts and stops its own loopback server and compares both branches with the real release extension. [Upstream implementation](https://github.com/diegoami/onenil/pull/631)

```sh
lab="$PWD"
onenil="$(realpath ../onenil)"
cd "$onenil"
git checkout --detach c65c0d184ca5655d20c7515def725a54e4b930a3
python3 -m venv .cache/venv
. .cache/venv/bin/activate
python -m pip install maturin==1.16.0 playwright==1.62.0
maturin develop --manifest-path engine/Cargo.toml --features python --release --locked
python tools/test_live_watched.py
cargo test --manifest-path engine/Cargo.toml --release --locked --test interval_replacement
python "$lab/evidence/issue-2/check_live_browser.py" "$onenil" --chromium /usr/bin/chromium > live-web.json
```

For a manual run, launch `python tools/play_live_watched.py`, open `/` at the default localhost port and select **Kick off**. At the interval choose a decision and inspect the applied lineup and allowance, then select **Continue second half**. For #3, use the pending revision, assigned club, effective XI, allowed actions and explicit acknowledgement at this boundary. Extend the policy-facing contract separately from the browser labels and fixture-specific identifiers.
