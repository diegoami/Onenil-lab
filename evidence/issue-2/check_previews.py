#!/usr/bin/env python3
"""Capture a hold and rejected change at halftime on each unmodified preview."""

import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import subprocess
import sys

from playwright.sync_api import expect, sync_playwright


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def check_preview(root, browser, name):
    watched = name == "watched"
    script = "play_watched.py" if watched else "play_match.py"
    with subprocess.Popen(
        [sys.executable, "-u", str(root / "tools" / script), "--port", "0"],
        stdout=subprocess.PIPE,
        text=True,
    ) as host:
        try:
            announcement = host.stdout.readline().strip()
            assert "http://127.0.0.1:" in announcement, announcement
            url = announcement.split()[-1]
            page = browser.new_page()
            try:
                return run_pair(page, url, watched)
            finally:
                page.close()
        finally:
            host.terminate()


def run_pair(page, url, watched):
    headers = {"X-Onenil-Action": "1"}
    primary = page.locator("#primary")
    lineup = page.locator("#lineup")
    speed = "8" if watched else "30"

    def post(action, **kwargs):
        return page.request.post(f"{url}/api/{action}", headers=headers, **kwargs)

    def state():
        response = page.request.get(f"{url}/api/state")
        assert response.ok
        return response.json()

    def roster(value):
        field = "players" if watched else "formation"
        return sorted((p["scene"], p["player"], p["club"]) for p in value["view"][field])

    def pitch():
        return sorted(map(int, page.locator("#players [data-player]").evaluate_all(
            "nodes => nodes.map(n => n.dataset.player)"
        )))

    def assert_pitch(value):
        assert pitch() == sorted(player for _, player, _ in roster(value))

    def run():
        expect(primary).to_have_text("Kick off", timeout=120_000)
        ready = state()
        assert ready["choices"] == {"lineup": "reference", "seed": "64"}
        assert ready["steps"] == 0
        assert_pitch(ready)
        page.select_option("#speed", speed)
        prefix = []

        def observe(response):
            if response.url == f"{url}/api/step":
                assert response.ok
                prefix.append(digest(response.json()))

        page.on("response", observe)
        try:
            with page.expect_response(f"{url}/api/start") as start:
                primary.click()
            assert start.value.ok
            expect(page.locator("#phase")).to_have_text("Half-time", timeout=45_000)
        finally:
            page.remove_listener("response", observe)
        halftime = state()
        assert halftime["phase"] == "half-time"
        assert_pitch(halftime)
        expect(lineup).to_be_disabled()
        assert not page.get_by_role("button", name="Substitute", exact=True).count()
        return ready, start.value.json(), halftime, prefix

    def continue_match():
        # Slow the browser's pacing timer for the next-frame readback. The app
        # still sends its own requests and renders the real host responses.
        page.locator("#speed").evaluate("select => select.add(new Option('Capture', '2500'))")
        page.select_option("#speed", "2500")
        with page.expect_response(f"{url}/api/continue") as continued:
            with page.expect_response(f"{url}/api/step") as stepped:
                primary.click()
        assert continued.value.ok and stepped.value.ok
        now, next_frame = continued.value.json(), stepped.value.json()
        assert now["phase"] == next_frame["phase"] == "second-half"
        assert now["steps"] < next_frame["steps"]
        page.wait_for_function("step => state.steps === step && !busy", arg=next_frame["steps"])
        expect(page.locator("#phase")).to_contain_text("Second half")
        assert_pitch(next_frame)
        assert state() == next_frame
        page.select_option("#speed", speed)
        page.locator('#speed option[value="2500"]').evaluate("option => option.remove()")
        expect(page.locator("#phase")).to_have_text("Full-time", timeout=45_000)
        end = state()
        assert_pitch(end)
        return now, next_frame, end

    page.goto(f"{url}/")
    ready, started, halftime, prefix = run()
    continued, next_frame, finished = continue_match()
    with page.expect_response(f"{url}/api/restart") as restarted:
        page.locator("#restart").click()
    assert restarted.value.ok
    other_ready, other_started, other_halftime, other_prefix = run()
    assert (ready, started, halftime, prefix) == (other_ready, other_started, other_halftime, other_prefix)

    # The current API has no substitution request. Also test its existing XI
    # configuration route at the same boundary. Both must leave state intact.
    attempted_change = {"outgoing": 2590, "incoming": 2593}
    replacement = post("substitute", data=attempted_change)
    assert replacement.status == 400
    configure = post("configure", data={"lineup": "reserve", "seed": "64"})
    assert configure.status == 409
    assert state() == halftime
    assert_pitch(halftime)
    assert continue_match() == (continued, next_frame, finished)
    return {
        "route": "/",
        "choices": ready["choices"],
        "browser_side_order": [page.locator("#home").inner_text(), page.locator("#away").inner_text()],
        "ready_steps": ready["steps"],
        "ready_total_precomputed_frames": ready.get("total"),
        "ready_sha256": digest(ready),
        "identical_pre_action_step_responses": len(prefix),
        "pre_action_history_sha256": digest(prefix),
        "halftime": {
            "steps": halftime["steps"],
            "clock": halftime["view"]["clock"],
            "score": halftime["view"]["score" if watched else "score_side"],
            "roster_scene_player_club": roster(halftime),
            "sha256_in_both_runs_and_after_rejections": digest(halftime),
        },
        "requests": [
            {"route": "/api/substitute", "body": attempted_change,
             "status": replacement.status, "response": replacement.json()},
            {"route": "/api/configure", "body": {"lineup": "reserve", "seed": "64"},
             "status": configure.status, "response": configure.json()},
        ],
        "continue": {"phase": continued["phase"], "steps": continued["steps"]},
        "next_frame": {"steps": next_frame["steps"], "sha256_in_both_runs": digest(next_frame),
                       "roster_scene_player_club": roster(next_frame)},
        "full_time": {"steps": finished["steps"], "sha256_in_both_runs": digest(finished),
                      "score": finished["view"]["score" if watched else "score_side"]},
        "browser_pitch_matches_server_at_ready_halftime_after_rejection_next_frame_and_full_time": True,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream", type=Path)
    parser.add_argument("--chromium", default="/usr/bin/chromium")
    args = parser.parse_args()
    root = args.upstream.resolve()
    from onenil_engine import onenil_engine as extension

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.chromium)
        try:
            receipt = {
                "upstream": subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"], text=True).strip(),
                "engine_binary_sha256": hashlib.sha256(Path(extension.__file__).read_bytes()).hexdigest(),
                "python": sys.version.split()[0],
                "playwright": importlib.metadata.version("playwright"),
                "chromium": browser.version,
                "previews": {name: check_preview(root, browser, name) for name in ("watched", "quick")},
            }
        finally:
            browser.close()
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
