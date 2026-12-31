#!/usr/bin/env python3
"""Verify native replay, rejected actions, and desktop worker parity without a window."""

import argparse
import json
from pathlib import Path
import runpy
import sys

import run


LAB = Path(__file__).resolve().parents[1]


def verify_cases(receipt):
    hold, exchange, rejected, default = receipt['cases']
    run.require(receipt['outcome_sha256'] == run.digest(receipt['cases']), 'Invalid smoke outcome digest')
    run.require([case['id'] for case in receipt['cases']] ==
                ['hold', 'exchange', 'exchange-with-rejected-requests', 'default-hold'] and
                all(case['status'] == 'complete' for case in receipt['cases']), 'Incomplete smoke cases')
    for key in ('kickoff', 'halftime', 'prefix_sha256'):
        run.require(len({run.digest(case[key]) for case in receipt['cases']}) == 1,
                    f'Smoke branches differ before the decision: {key}')
    for expected, checked in ((hold, default), (exchange, rejected)):
        for key in ('first_resumed', 'full_time', 'events', 'native_trace_sha256'):
            run.require(expected[key] == checked[key], f'Rejected or no-op actions altered {key}')
        run.require(expected['interval']['effective'] == checked['interval']['effective'],
                    'Rejected or no-op actions changed the effective bench state')
    reasons = [entry['reason'] for entry in rejected['interval']['decisions'] if entry['status'] == 'rejected']
    run.require(reasons == ['side-unavailable', 'wrong-phase', 'stale-revision', 'action-unavailable',
                            'decision-already-applied'], 'Smoke rejection reasons differ')
    for case, player, left in ((hold, 2582, 7), (exchange, 2592, 6)):
        run.require(run.position_players(case['first_resumed'])[2] == player and
                    case['interval']['effective']['remaining_subs'] == left and
                    case['native_return'] == '0AB9:EBE2', 'Unexpected bench, resume or result state')
    return hold, exchange, reasons


def desktop_check(binary, campaign, hold, exchange):
    play = runpy.run_path(str(LAB / 'evidence/issue-2/check_desktop_worker.py'))['play']
    fixture = json.loads(campaign.read_bytes())
    checkpoints = {}
    for action, case in (('continue', hold), ('replace_verified', exchange)):
        _, interval, end = play(binary.resolve(), fixture, action, False, 120)
        timeline = end['timeline']
        frames = timeline['frames']
        reached = len(interval['frames'])
        compared = {
            'kickoff': run.checkpoint(interval['initial'], 0),
            'halftime': run.checkpoint(interval['frames'][-1]['view'], reached),
            'first_resumed': run.checkpoint(frames[reached]['view'], reached + 1),
            'full_time': run.checkpoint(frames[-1]['view'], len(frames)),
        }
        for phase, observed in compared.items():
            run.require(case[phase] == observed, f'Desktop parity differs for {case["id"]} {phase}')
        run.require(interval['snapshot'] == case['interval']['before'] and
                    timeline['native_return'] == case['native_return'], 'Desktop native readback differs')
        checkpoints[case['id']] = {phase: run.digest(observed) for phase, observed in compared.items()}
    return {'binary_sha256': run.file_digest(binary), 'fixture_sha256': run.file_digest(campaign),
            'checkpoint_sha256': checkpoints}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('receipt', type=Path)
    parser.add_argument('replay', type=Path)
    parser.add_argument('--upstream', type=Path, required=True)
    parser.add_argument('--desktop-worker', type=Path, required=True)
    parser.add_argument('--desktop-fixture', type=Path, required=True)
    args = parser.parse_args()
    recorded = run.read_json(args.receipt)
    replay = run.read_json(args.replay)
    run.verify_replay(recorded, replay)
    hold, exchange, reasons = verify_cases(recorded)
    session_class, fixture, _, _, _, provenance = run.open_engine(args.upstream.resolve())
    stock = json.loads(session_class.fresh(fixture).finish())
    run.require(set(stock) == {'ok'} and run.digest(stock['ok']) == hold['native_trace_sha256'],
                'Explicit hold differs from an uninterrupted native match')
    desktop = desktop_check(args.desktop_worker, args.desktop_fixture, hold, exchange)
    run.require(provenance['fixture_sha256'] == recorded['provenance']['fixture_sha256'], 'Fixture changed')
    summary = {
        'schema': 'onenil-lab/headless-smoke/1', 'provenance': recorded['provenance'],
        'outcome_sha256': recorded['outcome_sha256'], 'prefix_sha256': hold['prefix_sha256'],
        'replay_cases': len(replay['cases']), 'stock_hold_trace_sha256': hold['native_trace_sha256'],
        'rejected_requests': reasons, 'desktop_worker': desktop,
        'pair': [{
            'id': case['id'], 'rules': recorded['manifest']['rules'], 'seed': case['start_seed'],
            'halftime_frames': case['halftime']['frame'], 'halftime_score': case['halftime']['score'],
            'first_resumed_frame': case['first_resumed']['frame'],
            'resumed_scene_2': run.position_players(case['first_resumed'])[2],
            'remaining_substitutions': case['interval']['effective']['remaining_subs'],
            'final_score': case['full_time']['score'], 'final_minute': case['full_time']['minute'],
            'final_frame': case['full_time']['frame'], 'native_return': case['native_return'],
            'events': len(case['events']), 'observations': case['observations'],
        } for case in (hold, exchange)],
    }
    json.dump(summary, sys.stdout, indent=2)
    print()


if __name__ == '__main__':
    main()
