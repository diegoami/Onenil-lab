#!/usr/bin/env python3
"""Check the bundled Blackburn–PSG match through the native desktop worker."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import select
import struct
import subprocess
import time

VERSION = 1
WORKER_ID = 1
MAX_PACKET = 32 * 1024 * 1024
EXPECTED_EXCHANGE = {"out_slot": 1, "in_slot": 11, "out_id": 2582, "in_id": 2592}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def write_packet(stream, value):
    body = json.dumps(value, separators=(",", ":")).encode()
    stream.write(struct.pack("<I", len(body)) + body)
    stream.flush()


def read_exact(stream, size, deadline):
    data = bytearray()
    while len(data) < size:
        remaining = deadline - time.monotonic()
        if remaining <= 0 or not select.select([stream], [], [], remaining)[0]:
            raise TimeoutError("Desktop worker response timed out")
        chunk = os.read(stream.fileno(), min(size - len(data), 64 * 1024))
        if not chunk:
            raise EOFError("Desktop worker closed an incomplete response")
        data.extend(chunk)
    return data


def read_packet(stream, sequence, kind, timeout):
    deadline = time.monotonic() + timeout
    size = struct.unpack("<I", read_exact(stream, 4, deadline))[0]
    require(0 < size <= MAX_PACKET, "Desktop worker packet size is out of bounds")
    packet = json.loads(read_exact(stream, size, deadline))
    require(packet["version"] == VERSION and packet["id"] == WORKER_ID and
            packet["sequence"] == sequence, "Desktop worker response identity differs")
    body = packet["body"]
    if body["kind"] != kind:
        failure = body.get("data") if body["kind"] == "failed" else "unexpected packet"
        raise ValueError(f"Expected {kind}, got {body['kind']}: {failure}")
    return packet["identity"], body["data"]


def play(binary, campaign, decision, expanded, timeout):
    env = os.environ.copy()
    env.pop("ONENIL_EXPANDED_SUBSTITUTIONS", None)
    if expanded:
        env["ONENIL_EXPANDED_SUBSTITUTIONS"] = "1"
    with subprocess.Popen([binary, "--live-campaign-worker", str(WORKER_ID)],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=env) as worker:
        try:
            write_packet(worker.stdin, {"version": VERSION, "id": WORKER_ID, "campaign": campaign})
            identity, interval = read_packet(worker.stdout, 0, "interval", timeout)
            write_packet(worker.stdin, {"version": VERSION, "id": WORKER_ID, "identity": identity,
                                        "sequence": 1, "decision": decision})
            worker.stdin.close()
            resumed_identity, complete = read_packet(worker.stdout, 1, "complete", timeout)
            require(worker.wait(timeout=timeout) == 0, "Desktop worker exited unsuccessfully")
            require(not worker.stdout.read(1), "Unexpected extra desktop worker response")
        finally:
            if worker.poll() is None:
                worker.kill()
    require(identity == resumed_identity, "Desktop worker completed a different match")
    return identity, interval, complete


def event_kinds(frames):
    return {event["kind"] for frame in frames for event in frame["events"]}


def summarize_branch(interval, complete, expected_player):
    timeline = complete["timeline"]
    frames = timeline["frames"]
    prefix_frames = len(interval["frames"])
    require(frames[:prefix_frames] == interval["frames"], "Continuation changed reached frames")
    require(timeline["marker_rows"][:prefix_frames + 1] == interval["marker_rows"],
            "Continuation changed reached pitch markers")
    for key in ("initial", "setup_events", "seed", "clubs", "club_names"):
        require(timeline[key] == interval[key], f"Continuation changed pre-match field {key}")
    require(len(frames) > prefix_frames, "Worker returned no frames after the decision")
    require(timeline["native_return"] == "0AB9:EBE2" and
            "full-time" in event_kinds(frames[prefix_frames:]), "Worker did not reach native full time")
    first = frames[prefix_frames]["view"]
    scene = next(player for player in first["players"] if player["scene"] == 2)
    require(scene["player"] == expected_player and scene["club"] == interval["snapshot"]["club"],
            "First resumed engine frame does not contain the expected player")
    return {"replacement": complete["replacement"], "first_frame": first,
            "full_time": {"score": frames[-1]["view"]["score"], "frames": len(frames),
                          "native_sha256": complete["native_sha256"], "return": timeline["native_return"]}}


def check_pair(binary, campaign, expanded, timeout):
    hold_identity, hold_interval, hold = play(binary, campaign, "continue", expanded, timeout)
    change_identity, change_interval, change = play(binary, campaign, "replace_verified", expanded, timeout)
    require(hold_identity == change_identity and hold_interval == change_interval,
            "The two decisions started with different first halves")
    require(hold_interval["boundary"] == "0AB9:7E4A" and hold_interval["control"] == 1,
            "Worker did not stop at the live halftime decision")
    snapshot = hold_interval["snapshot"]
    require(snapshot["roster"][1] == 2582 and snapshot["roster"][11] == 2592 and
            snapshot["remaining_subs"] > 0, "The bundled halftime decision is unavailable")
    require("half-time" in event_kinds(hold_interval["frames"]) and
            "full-time" not in event_kinds(hold_interval["frames"]), "Invalid reached history")
    require(hold["replacement"] is None and change["replacement"] == EXPECTED_EXCHANGE,
            "Engine replacement acknowledgement differs from the requested exchange")
    held = summarize_branch(hold_interval, hold, 2582)
    changed = summarize_branch(change_interval, change, 2592)
    hold_ids = {row["scene"]: row["player"] for row in held["first_frame"]["players"]}
    change_ids = {row["scene"]: row["player"] for row in changed["first_frame"]["players"]}
    require(hold_ids.keys() == change_ids.keys() and
            [scene for scene in hold_ids if hold_ids[scene] != change_ids[scene]] == [2],
            "More than the requested player changed in the first resumed frame")
    return {"campaign_identity": hold_identity, "interval_sha256": digest(hold_interval),
            "interval": {"boundary": hold_interval["boundary"], "seed": hold_interval["seed"],
                         "clubs": hold_interval["club_names"], "frames": len(hold_interval["frames"]),
                         "clock": hold_interval["frames"][-1]["view"]["clock"],
                         "score": hold_interval["frames"][-1]["view"]["score"],
                         "remaining_subs": snapshot["remaining_subs"], "roster": snapshot["roster"],
                         "players": {key: snapshot["players"][key] for key in ("2582", "2592")}},
            "hold": held, "change": changed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("bundled_fixture", type=Path)
    parser.add_argument("--timeout", type=float, default=120, help="timeout in seconds per worker response")
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error("--timeout must be positive")
    fixture = args.bundled_fixture.read_bytes()
    binary = args.binary.resolve()
    binary_sha256 = hashlib.sha256(binary.read_bytes()).hexdigest()
    campaign = json.loads(fixture)
    original = check_pair(binary, campaign, False, args.timeout)
    expanded_flag = check_pair(binary, campaign, True, args.timeout)
    require(original == expanded_flag, "The worker now changes with the flag. Audit its rules before interpreting the result.")
    require(hashlib.sha256(binary.read_bytes()).hexdigest() == binary_sha256,
            "The desktop binary changed during the check")
    print(json.dumps({"binary_sha256": binary_sha256,
                      "fixture_sha256": hashlib.sha256(fixture).hexdigest(),
                      "parent_flag_comparison": "unset and 1 yielded identical worker receipts",
                      "original_fixture_pair": original}, indent=2))


if __name__ == "__main__":
    main()
