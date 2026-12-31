#!/usr/bin/env python3
"""Run and replay scripted One-Nil matches with the retained Rust session."""

import argparse
from collections import Counter
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import subprocess
import sys


ENGINE_REVISION = '6a58d86cebb377b33b3fc228a49788772b8aec19'
ENGINE_TREE = '1d9d1670254045ffb85a4c87aa59b1efc6b9b2df'
FIXTURE = 'blackburn-psg'
RULES = {'profile': 'original', 'match_type': 'friendly'}
CLUBS = (130, 17)
SUBSTITUTE = {'type': 'substitute', 'outgoing': 2582, 'incoming': 2592}
HOLD = {'type': 'hold'}
MANIFEST_SCHEMA = 'onenil-lab/headless-manifest/1'
RECEIPT_SCHEMA = 'onenil-lab/headless-receipt/1'


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def file_digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    def object_fields(pairs):
        value = dict(pairs)
        require(len(value) == len(pairs), f'{path}: duplicate JSON field')
        return value

    def invalid_constant(keyword):
        raise ValueError(f'{path}: invalid JSON constant {keyword}')

    return json.loads(path.read_bytes(), object_pairs_hook=object_fields, parse_constant=invalid_constant)


def validate_manifest(manifest):
    require(isinstance(manifest, dict) and set(manifest) == {'schema', 'engine', 'fixture', 'rules', 'cases'},
            'Expected schema, engine, fixture, rules and cases')
    require(manifest['schema'] == MANIFEST_SCHEMA, 'Unsupported manifest schema')
    require(manifest['engine'] == ENGINE_REVISION, 'Unsupported engine revision for this runner')
    require(manifest['fixture'] == FIXTURE, 'Unsupported fixture')
    require(manifest['rules'] == RULES, 'This fixture supports original friendly rules only')
    cases = manifest['cases']
    require(isinstance(cases, list) and cases, 'Expected one or more match cases')
    seen = set()
    for case in cases:
        require(isinstance(case, dict) and set(case) == {'id', 'requests'}, 'Expected case id and requests')
        identifier = case['id']
        require(isinstance(identifier, str) and identifier.strip() and identifier not in seen,
                'Case ids must be nonempty and unique')
        seen.add(identifier)
        require(isinstance(case['requests'], list), f'{identifier}: expected a list of requests')
    return manifest


def open_engine(upstream):
    def git(*args):
        return subprocess.check_output(['git', *args], cwd=upstream, text=True).strip()

    require(Path(git('rev-parse', '--show-toplevel')) == upstream, 'Pass the root of the upstream checkout')
    require(git('rev-parse', 'HEAD^{tree}') == ENGINE_TREE, 'Upstream source tree does not match the engine pin')
    require(not git('status', '--porcelain', '--untracked-files=normal'), 'Upstream checkout has local edits')
    sys.path.insert(0, str(upstream / 'tools'))
    try:
        from onenil_engine import NativePreparedWatchedSession, onenil_engine
        from play_live_watched import fixture_input, pinned_input
        from play_watched import project_frames
    finally:
        sys.path.pop(0)

    fixture = fixture_input()
    names = pinned_input('desktop/faithful/assets/campaign-match-names.json',
                         'a9100aabe62c67162a717864392fd8a7c30dd40b4032d5c2665a1253bd6f1d6c')
    players = fixture['preparation']['setup']['legacy']['players']
    clubs_by_player = {row['id']: row['p8'][0] for row in players}
    provenance = {
        'checkout': git('rev-parse', 'HEAD'), 'tree': ENGINE_TREE,
        'extension_sha256': file_digest(onenil_engine.__file__),
        'fixture_sha256': digest(fixture), 'runner_sha256': file_digest(__file__),
    }
    fixture_json = canonical(fixture).decode()
    return NativePreparedWatchedSession, fixture_json, names, clubs_by_player, project_frames, provenance


def checkpoint(view, frame):
    return {'frame': frame, 'minute': view['clock'], 'score': view['score'],
            'pitch': [[p['scene'], p['club'], p['player']] for p in view['players']]}


def position_players(state):
    return {scene: player for scene, _, player in state['pitch']}


def event_log(timeline):
    fields = ('tick', 'minute', 'club', 'code', 'kind', 'player', 'secondary')
    reached = timeline['setup_events'] + [event for frame in timeline['frames'] for event in frame['events']]
    return [{field: event[field] for field in fields} for event in reached]


def observations(events):
    def counts(kind):
        clubs = Counter(event['club'] for event in events if event['kind'] == kind)
        return {str(club): clubs[club] for club in CLUBS}

    return {
        'shot_commentary_events': counts('shot'),
        'official_attempts': None,
        'official_on_target_attempts': None,
        'booking_events': [event for event in events if event['kind'] in {'booking', 'dismissal'}],
        'substitution_events': [event for event in events if event['kind'] == 'substitution'],
        'instructions': 'Native bytes only for the two managed bench-screen players at halftime',
    }


@dataclass
class Interval:
    session: object
    snapshot: dict
    applied: dict | None = None

    def submit(self, request):
        reject = self.rejection(request)
        if reject is not None:
            return {'request': request, 'status': 'rejected', 'reason': reject}
        action = request['action']
        if action == HOLD:
            self.applied = HOLD
        else:
            result = json.loads(self.session.apply_interval_replacement())
            executed = result['executed']
            before, after = self.snapshot, result['snapshot']
            expected = before['roster'].copy()
            expected[1], expected[11] = expected[11], expected[1]
            require(executed == {'out_id': 2582, 'in_id': 2592, 'out_slot': 1, 'in_slot': 11} and
                    result['site'] == '0AB9:7E4F' and after['club'] == before['club'] and
                    after['roster'] == expected and after['remaining_subs'] == before['remaining_subs'] - 1,
                    'Native substitution readback differs from the accepted exchange')
            self.snapshot = after
            self.applied = {**action, 'boundary': result['site']}
        return {'request': request, 'status': 'accepted', 'applied': self.applied}

    def rejection(self, request):
        if not isinstance(request, dict) or set(request) != {'phase', 'revision', 'club', 'action'}:
            return 'malformed-request'
        if request['phase'] != 'half-time':
            return 'wrong-phase'
        if type(request['revision']) is not int or request['revision'] != 0:
            return 'stale-revision'
        if self.applied is not None:
            return 'decision-already-applied'
        if type(request['club']) is not int or request['club'] != self.snapshot['club']:
            return 'side-unavailable'
        action = request['action']
        if action == HOLD:
            return None
        if (action == SUBSTITUTE and type(action['outgoing']) is int and type(action['incoming']) is int and
                self.snapshot['remaining_subs'] > 0 and
                self.snapshot['roster'][1] == SUBSTITUTE['outgoing'] and
                self.snapshot['roster'][11] == SUBSTITUTE['incoming']):
            return None
        return 'action-unavailable'


def run_match(engine, case, decisions):
    session_class, fixture_json, names, club_by_player, project_frames, _ = engine
    session = session_class.fresh(fixture_json)
    initial = json.loads(session.snapshot())
    paused = json.loads(session.pause_at_interval())
    history, snapshot = paused['history'], paused['snapshot']
    prefix_frames = len(history['ticks'])
    require(history['boundary'] == '0AB9:7E4A' and history['control'] == 1 and prefix_frames > 0 and
            snapshot['club'] == CLUBS[0], 'Engine did not reach the expected managed interval')
    interval = Interval(session, snapshot)
    for request in case['requests']:
        decisions.append(interval.submit(request))
    packet = json.loads(session.finish())
    require(set(packet) == {'ok'}, f'Native match did not finish: {packet.get("error")}')
    result = packet['ok']
    require(result['return'] == '0AB9:EBE2', 'Match did not reach the official native return')
    for field in ('ticks', 'tick_live_goals', 'draws', 'caller_clocks', 'events', 'setup_events'):
        prefix = history[field]
        require(result[field][:len(prefix)] == prefix, f'Native continuation changed reached {field}')
    timeline = project_frames(result, initial, names, CLUBS, club_by_player)
    frames = timeline['frames']
    require(len(frames) > prefix_frames, 'Native continuation returned no second-half frame')
    kickoff = checkpoint(timeline['initial'], 0)
    halftime = checkpoint(frames[prefix_frames - 1]['view'], prefix_frames)
    resumed = checkpoint(frames[prefix_frames]['view'], prefix_frames + 1)
    fulltime = checkpoint(frames[-1]['view'], len(frames))
    events = event_log(timeline)
    require(any(event['kind'] == 'half-time' for event in events if event['tick'] <= prefix_frames) and
            any(event['kind'] == 'full-time' for event in events if event['tick'] > prefix_frames),
            'Reached native history lacks interval or result commentary')
    pitch_before = position_players(halftime)
    pitch_expected = pitch_before.copy()
    if interval.applied is not None and interval.applied['type'] == 'substitute':
        pitch_expected[2] = interval.applied['incoming']
    require(position_players(resumed) == pitch_expected, 'First resumed frame differs from the applied XI')
    return {
        'id': case['id'], 'status': 'complete', 'start_seed': history['draws'][0]['seed_before'],
        'club_order': list(CLUBS), 'native_return': result['return'],
        'kickoff': kickoff, 'halftime': halftime, 'first_resumed': resumed, 'full_time': fulltime,
        'prefix_sha256': digest(history), 'native_trace_sha256': digest(result),
        'interval': {'boundary': history['boundary'], 'before': snapshot, 'effective': interval.snapshot,
                     'decisions': decisions, 'applied': interval.applied or HOLD,
                     'default_hold': interval.applied is None},
        'observations': observations(events), 'events': events,
    }


def run_batch(manifest, upstream):
    engine = open_engine(upstream)
    cases = []
    for case in manifest['cases']:
        decisions = []
        try:
            cases.append(run_match(engine, case, decisions))
        except (ValueError, KeyError) as error:
            cases.append({'id': case['id'], 'status': 'failed', 'error': str(error), 'decisions': decisions})
    return {'schema': RECEIPT_SCHEMA, 'manifest': manifest, 'provenance': engine[-1],
            'cases': cases, 'outcome_sha256': digest(cases)}


def verify_replay(recorded, actual):
    require(recorded['schema'] == RECEIPT_SCHEMA, 'Unsupported receipt schema')
    require(recorded['outcome_sha256'] == digest(recorded['cases']), 'Recorded outcome digest is invalid')
    require(recorded['provenance']['fixture_sha256'] == actual['provenance']['fixture_sha256'],
            'Replay fixture digest differs')
    require(len(recorded['cases']) == len(actual['cases']), 'Replay case count differs')
    for expected, observed in zip(recorded['cases'], actual['cases']):
        require(expected == observed, f'Replay differs in case {observed["id"]}')


def main(argv=None):
    if __package__ in (None, ''):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from headless import cup, debug

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('run', 'replay', 'scenario', 'batch'))
    parser.add_argument('input', type=Path, help='manifest for run, receipt for replay')
    parser.add_argument('--upstream', type=Path, required=True, help='pinned One-Nil checkout')
    parser.add_argument('--debug', action='store_true', help='enable local two-club evaluator authority')
    parser.add_argument('--case', help='case ID for a single scenario')
    parser.add_argument('--timeout', type=float, help='debug worker deadline in seconds')
    parser.add_argument('--jobs', type=int, default=1, help='concurrent debug workers')
    parser.add_argument('--originals', type=Path, help='local original inputs for the T210 cup fixture')
    parser.add_argument('--season-worker', type=Path, help='debug_cup example built from the pinned engine')
    args = parser.parse_args(argv)
    try:
        source = read_json(args.input)
        require(isinstance(source, dict), 'Expected a manifest or receipt object')
        recorded = source if args.command == 'replay' else None
        manifest = source if recorded is None else recorded['manifest']
        require(isinstance(manifest, dict), 'Expected a manifest object')
        cup_mode = manifest.get('schema') == cup.SCHEMA
        require(cup_mode or not (args.originals or args.season_worker),
                'Originals and season worker options require a cup manifest')
        if args.debug:
            mode = cup if cup_mode else debug
            manifest = mode.validate(manifest)
            if args.command == 'scenario':
                selected = [case for case in manifest['cases'] if case['id'] == args.case]
                require(len(selected) == 1, 'Select one scenario using --case')
                manifest = {**manifest, 'cases': selected}
            elif args.case is not None:
                raise ValueError('--case requires the scenario command')
            timeout = args.timeout if args.timeout is not None else (recorded or {}).get('execution', {}).get('timeout', 180)
            require(0 < timeout <= 3600 and 1 <= args.jobs <= 16, 'Invalid debug timeout or worker count')
            if cup_mode:
                require(args.originals and args.season_worker, 'Cup debug requires --originals and --season-worker')
                result = cup.run_manifest(manifest, args.upstream.resolve(), args.originals.resolve(),
                                          args.season_worker.resolve(), timeout, args.jobs)
            else:
                result = debug.run_manifest(manifest, args.upstream.resolve(), timeout, args.jobs)
            if recorded is not None:
                require(recorded['schema'] == mode.RECEIPT, 'Unsupported debug receipt')
                require(recorded['outcome_sha256'] == digest(recorded['cases']), 'Invalid debug outcome digest')
                require(recorded['cases'] == result['cases'], 'Debug replay differs')
                require(recorded['comparison'] == result['comparison'], 'Debug comparison differs')
                if not cup_mode:
                    fixtures = lambda receipt: {key: value['fixture_sha256']
                                                for key, value in receipt['provenance'].items()}
                    require(fixtures(recorded) == fixtures(result), 'Debug fixture digests differ')

        else:
            require(args.command in ('run', 'replay') and args.case is None,
                    'Scenario and batch commands require --debug')
            result = run_batch(validate_manifest(manifest), args.upstream.resolve())
            if recorded is not None:
                verify_replay(recorded, result)
        json.dump(result, sys.stdout, indent=2, allow_nan=False)
        print()
        return int(any(case['status'] != 'complete' or case.get('unreached_notices')
                       or (case.get('scenario') or {}).get('unreached') for case in result['cases']))
    except (ImportError, OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
        print(f'headless: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
