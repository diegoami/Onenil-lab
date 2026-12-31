"""Opt-in local evaluator for the retained One-Nil match."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import statistics
import json
from pathlib import Path
import subprocess
import sys

from headless.run import (HOLD, canonical, checkpoint, digest, event_log, file_digest,
                          observations, position_players, require)

SCHEMA = 'onenil-lab/debug-manifest/1'
RECEIPT = 'onenil-lab/debug-receipt/1'
FIXTURES = {
    'blackburn-psg': ('fresh', 'friendly', (130, 17)),
    'blackburn-psg-edited': ('edited', 'friendly', (130, 17)),
    'newcastle-blackburn': ('league', 'competitive', (122, 130)),
}
PHASE = 'half-time'
SETUP = 'setup'


def validate(manifest):
    require(set(manifest) == {'schema', 'engine', 'cases'} and manifest['schema'] == SCHEMA,
            'Invalid debug manifest')
    engine = manifest['engine']
    require(isinstance(engine, str) and len(engine) == 40 and all(c in '0123456789abcdef' for c in engine),
            'Debug manifest requires a full engine commit')
    require(isinstance(manifest['cases'], list) and manifest['cases'], 'Expected one or more debug cases')
    ids = set()
    for case in manifest['cases']:
        require({'id', 'fixture', 'rules', 'controllers', 'requests'} <= case.keys()
                and case.keys() <= {'id', 'fixture', 'rules', 'controllers', 'requests', 'pair', 'expect',
                                    'setup', 'start_seed', 'fixed', 'keeper_injury', 'live_keeper_injury', 'notices'},
                'Invalid debug case fields')
        identifier = case['id']
        require(isinstance(identifier, str) and identifier and identifier not in ids, 'Case IDs must be unique')
        ids.add(identifier)
        require(case['fixture'] in FIXTURES and case['rules'] in {'original', 'expanded'}, 'Unsupported fixture or rules')
        _, _, clubs = FIXTURES[case['fixture']]
        require(set(case['controllers']) == set(map(str, clubs))
                and all(v in {'native', 'script'} for v in case['controllers'].values()),
                'Assign a native or script controller for both fixture clubs')
        require(all(isinstance(case.get(key, []), list) for key in ('setup', 'requests', 'fixed', 'notices')),
                'Expected lists of setup, interval, fixed and notice requests')
        if 'pair' in case:
            pair = case['pair']
            require(isinstance(pair, dict) and {'club', 'arm'} <= pair.keys()
                    and pair.keys() <= {'club', 'arm', 'stop'}
                    and pair['club'] in clubs and pair['arm'] in {'hold', 'personnel', 'tactic', 'combined'}
                    and pair.get('stop', PHASE) in {PHASE, 'notice'}, 'Invalid paired arm')

        if 'start_seed' in case:
            require(type(case['start_seed']) is int and 0 <= case['start_seed'] <= 65535,
                    'Expected a 16-bit synthetic starting seed')
        for fixed in case.get('fixed', []):
            require(set(fixed) == {'id', 'club', 'window', 'stops', 'action'}
                    and isinstance(fixed['id'], str) and fixed['id']
                    and case['controllers'].get(str(fixed['club'])) == 'script'
                    and fixed['window'] == ['setup', 'native-return']
                    and fixed['stops'] == [SETUP, PHASE]
                    and fixed['action'].get('type') in {'team-instruction', 'player-instruction', 'marking'},
                    'Fixed settings require a scripted club, a match window and both supported stops')


        if 'keeper_injury' in case:
            injury = case['keeper_injury']
            require(isinstance(injury, dict) and set(injury) == {'club', 'player'}
                    and case['fixture'] == 'blackburn-psg'
                    and type(injury['club']) is int and injury['club'] in clubs
                    and type(injury['player']) is int and 1 <= injury['player'] <= 3920,
                    'Keeper injury requires a bundled Blackburn–PSG club and starting identity')
        if 'live_keeper_injury' in case:
            live = case['live_keeper_injury']
            require(isinstance(live, dict) and set(live) == {'club', 'player', 'tick', 'decision'}
                    and 'keeper_injury' not in case and case['fixture'] == 'blackburn-psg'
                    and case['controllers'].get(str(live['club'])) == 'script'
                    and type(live['player']) is int and 1 <= live['player'] <= 3920
                    and type(live['tick']) is int and 1 <= live['tick'] <= 10000
                    and live['decision'] in ('accepted', 'rejected', 'required'),
                    'A live keeper scenario needs a scripted club, native tick, player and expected decision')
        for notice in case.get('notices', []):
            require(set(notice) == {'club', 'tick', 'outgoing', 'incoming'}
                    and all(type(value) is int for value in notice.values())
                    and case['controllers'].get(str(notice['club'])) == 'script'
                    and 1 <= notice['tick'] <= 10000
                    and all(1 <= notice[k] <= 3920 for k in ('outgoing', 'incoming')),
                    'A notice request requires a scripted club, a native tick and two player IDs')

    return manifest


def load(upstream, revision, fixture):
    def git(*args):
        return subprocess.check_output(['git', *args], cwd=upstream, text=True).strip()

    require(Path(git('rev-parse', '--show-toplevel')) == upstream, 'Pass the root of the engine checkout')
    require(git('rev-parse', 'HEAD') == revision, 'Engine checkout does not match the manifest pin')
    require(not git('status', '--porcelain', '--untracked-files=normal'), 'Engine checkout has local edits')
    sys.path.insert(0, str(upstream / 'tools'))
    try:
        from onenil_engine import NativeDebugWatchedSession, NativePreparedWatchedSession, onenil_engine
        from play_live_watched import fixture_input, pinned_input
        from play_watched import project_frames
    finally:
        sys.path.pop(0)
    route, _, clubs = FIXTURES[fixture]
    paths = [f'engine/tests/fixtures/{route}_preparation/admission.json',
             f'engine/tests/fixtures/{route}_watched/incoming.json']
    if route == 'fresh':
        paths.append('engine/tests/fixtures/halftime_replacement/incoming.json')
        source = fixture_input()
    else:
        prep, support = (json.loads((upstream / p).read_bytes()) for p in paths)
        source = {'preparation': prep['input'], 'support': support['support'], 'no_pending_key': True}
    metadata = pinned_input('desktop/faithful/assets/campaign-match-names.json',
                           'a9100aabe62c67162a717864392fd8a7c30dd40b4032d5c2665a1253bd6f1d6c')
    players = source['preparation']['setup']['legacy']['players']
    club_by_player = {row['id']: row['p8'][0] for row in players}
    # The native IDs are authoritative. Some league players lack display names
    # in the small exhibition name bundle used by the shared projection.
    for player in club_by_player:
        if player:
            metadata['players'].setdefault(str(player), f'#{player}')

    provenance = {
        'checkout': revision, 'tree': git('rev-parse', 'HEAD^{tree}'),
        'extension_sha256': file_digest(onenil_engine.__file__), 'fixture_sha256': digest(source),
        'source_files': {p: file_digest(upstream / p) for p in paths},
        'runner_sha256': {name: file_digest(Path(__file__).with_name(name))
                          for name in ('run.py', 'debug.py')},
    }
    return (NativeDebugWatchedSession, getattr(NativePreparedWatchedSession, route),
            canonical(source).decode(), metadata, clubs, club_by_player, project_frames, provenance)


class Decision:
    def __init__(self, session, case, teams, phase=PHASE):
        self.session = session
        self.case = case
        self.teams = teams
        self.phase = phase
        self.clubs = [team['club'] for team in teams]
        self.revisions = dict.fromkeys(self.clubs, 0)
        self.closed = set()
        self.seen = set()

    def identifier(self, club):
        return f'{self.case["id"]}/{self.phase}/{club}'

    def submit(self, request):
        def reject(reason):
            return {'request': request, 'status': 'rejected', 'reason': reason}

        if not isinstance(request, dict) or set(request) != {'id', 'decision', 'phase', 'revision', 'club', 'action'}:
            return reject('malformed-request')
        action_id, club, action = (request[key] for key in ('id', 'club', 'action'))
        if not isinstance(action_id, str) or not action_id or type(club) is not int:
            return reject('malformed-request')
        if request['phase'] != self.phase:
            return reject('wrong-phase')
        if self.case['controllers'].get(str(club)) != 'script':
            return reject('side-unavailable')
        if request['decision'] != self.identifier(club):
            return reject('wrong-decision')
        if action_id in self.seen:
            return reject('duplicate-action')
        if type(request['revision']) is not int or request['revision'] != self.revisions[club] or club in self.closed:
            return reject('stale-revision')
        if action == HOLD:
            self.closed.add(club)
            applied = HOLD
        elif isinstance(action, dict):
            try:
                applied = self.apply(club, action)
            except ValueError as error:
                return reject(str(error))
            if applied is None:
                return reject('action-unavailable')
            if 'teams' in applied:
                self.teams = applied['teams']
        else:
            return reject('action-unavailable')
        self.seen.add(action_id)
        self.revisions[club] += 1
        return {'request': request, 'status': 'accepted', 'applied': applied,
                'revision': self.revisions[club]}

    def apply(self, club, action):
        kind = action.get('type')
        if ((kind, self.phase) in {('substitute', PHASE), ('starter', SETUP), ('reserve', SETUP)} and
                set(action) == {'type', 'outgoing', 'incoming'} and
                all(type(action[k]) is int and 1 <= action[k] <= 3920
                    for k in ('outgoing', 'incoming'))):
            method_name = {'substitute': 'exchange', 'starter': 'select_starter', 'reserve': 'select_reserve'}[kind]
            method = getattr(self.session, method_name, None)
            if method is not None:
                return json.loads(method(club, action['outgoing'], action['incoming']))
        if (kind == 'role' and self.phase == SETUP and set(action) == {'type', 'player', 'role'}
                and type(action['role']) is int and 1 <= action['role'] <= 13
                and type(action['player']) is int and 1 <= action['player'] <= 3920
                and hasattr(self.session, 'set_starting_role')):
            return json.loads(self.session.set_starting_role(club, action['player'], action['role']))
        if (kind == 'marking' and set(action) == {'type', 'player', 'target'}
                and type(action['player']) is int and 1 <= action['player'] <= 3920
                and (action['target'] is None or type(action['target']) is int and 0 <= action['target'] <= 3920)
                and hasattr(self.session, 'set_marking')):
            return json.loads(self.session.set_marking(club, action['player'], action['target']))
        if (kind == 'team-instruction' and
                set(action) == {'type', 'item', 'enabled'} and
                type(action['item']) is int and 1 <= action['item'] <= 8 and
                type(action['enabled']) is bool):
            return json.loads(self.session.set_team_instruction(club, action['item'], action['enabled']))
        if (kind == 'player-instruction' and
                set(action) == {'type', 'item', 'value', 'player'} and
                type(action['item']) is int and 1 <= action['item'] <= 4 and
                type(action['player']) is int and 1 <= action['player'] <= 3920 and
                (action['value'] is None or type(action['value']) is bool)):
            return json.loads(self.session.set_player_instruction(
                club, action['player'], action['item'], action['value']))
        return None



def submit_fixed(decision, entries, ledger):
    for entry in entries:
        club = entry['club']
        request = {'id': f'fixed/{entry["id"]}/{decision.phase}', 'decision': decision.identifier(club),
                   'phase': decision.phase, 'revision': decision.revisions[club], 'club': club,
                   'action': entry['action']}
        ledger.append(decision.submit(request))


def run_case(engine, case, ledger):
    native, stock, fixture, names, clubs, club_by_player, project_frames, _ = engine
    session = native.open(fixture, case['fixture'], case['rules'])
    for field, capability in (('start_seed', 'set_start_seed'), ('keeper_injury', 'set_unfit_starting_keeper'),
                              ('notices', 'queue_notice_exchange'), ('live_keeper_injury', 'queue_keeper_injury')):
        require(field not in case or hasattr(session, capability),
                f'Pinned engine does not expose {field}')
    if 'start_seed' in case:
        session.set_start_seed(case['start_seed'])
    injury = case.get('keeper_injury')
    synthetic = json.loads(session.set_unfit_starting_keeper(**injury)) if injury else None
    live = case.get('live_keeper_injury')
    if live:
        session.queue_keeper_injury(live['club'], live['tick'], live['player'])
    for notice in case.get('notices', []):
        session.queue_notice_exchange(**notice)
    before_setup = json.loads(session.kickoff())
    setup = Decision(session, case, before_setup['teams'], SETUP)
    setup_ledger = []
    for request in case.get('setup', []):
        setup_ledger.append(setup.submit(request))
    submit_fixed(setup, case.get('fixed', []), setup_ledger)
    kickoff = json.loads(session.kickoff())
    pause = json.loads(session.pause_at_interval())
    history = pause['history']
    decisions = Decision(session, case, pause['teams'])
    require(set(decisions.clubs) == set(clubs), 'Fixture side identities differ at the native stop')
    for request in case['requests']:
        ledger.append(decisions.submit(request))
    submit_fixed(decisions, case.get('fixed', []), ledger)
    defaults = [{'decision': decisions.identifier(club), 'club': club,
                 'controller': case['controllers'][str(club)], 'action': HOLD}
                for club in decisions.clubs if club not in decisions.closed]
    packet = json.loads(session.finish())
    fault = packet.get('error')
    forced = verify_forced_keeper(live, packet) if live else None
    if live and live['decision'] != 'accepted':
        return {'id': case['id'], 'status': 'complete', 'fixture': case['fixture'],
                'rules': {'profile': case['rules']}, 'controllers': case['controllers'], 'pair': None,
                'prefix_sha256': digest(history), 'scenario': forced, 'native_stop': fault['message']}
    require(fault is None, f'Native continuation failed: {fault and fault["message"]}')
    native_result = packet['ok']
    require(native_result['return'] == '0AB9:EBE2', 'Expected the native outer return')
    for field in ('ticks', 'tick_live_goals', 'draws', 'caller_clocks', 'events', 'setup_events'):
        prefix = history[field]
        require(native_result[field][:len(prefix)] == prefix, f'Native continuation changed reached {field}')
    timeline = project_frames(native_result, kickoff['state'], names, clubs, club_by_player)
    frames = timeline['frames']
    boundary = len(history['ticks'])
    require(0 < boundary < len(frames), 'No first resumed frame')
    halftime = checkpoint(frames[boundary - 1]['view'], boundary)
    resumed = checkpoint(frames[boundary]['view'], boundary + 1)
    expected = position_players(halftime)
    for entry in ledger:
        if entry['status'] == 'accepted' and 'scene' in entry['applied']:
            edit = entry['applied']
            expected[edit['scene']] = edit['incoming']
    require(position_players(resumed) == expected, 'First resumed frame differs from the effective interval XI')
    events = event_log(timeline)
    require(any(e['kind'] == PHASE for e in events) and any(e['kind'] == 'full-time' for e in events),
            'Missing native interval or full-time event')
    parity = None
    if ('start_seed' not in case and not injury and not live and not case.get('notices') and case['rules'] == 'original'
            and all(item.get('applied', HOLD) == HOLD for item in setup_ledger + ledger)):
        parity = json.loads(stock(fixture).finish())['ok'] == native_result
        require(parity, 'Stock and debug hold traces differ')
    info = observations(events)
    info['shot_commentary_events'] = {str(c): sum(e['club'] == c and e['kind'] == 'shot' for e in events)
                                      for c in clubs}
    stats = packet.get('statistics')
    if stats is not None:
        info['official_attempts'] = {str(row['club']): row['attempts'] for row in stats}
        info['official_on_target_attempts'] = {str(row['club']): row['on_target'] for row in stats}
    info['instructions'] = 'Native player instruction bytes at setup, live reads, interval and native return'
    readbacks = packet.get('readbacks')
    scenario = forced or (keeper_scenario(injury, kickoff, readbacks) if injury else
                          verify_scenario(case.get('expect'), frames, events, kickoff, clubs, readbacks))
    notices = notice_history(packet.get('notice_actions'), native_result)
    lifetime = tactical_lifetime(setup_ledger, ledger, pause, packet)

    draws = native_result['draws'][len(history['draws']):]
    # Group by sequential draw index so deterministic replay stays compact and
    # stateful comparisons can identify the first divergent draw range.
    draw_blocks = [{'first': i + 1, 'count': len(draws[i:i + 128]), 'sha256': digest(draws[i:i + 128])}
                   for i in range(0, len(draws), 128)]

    receipt = {
        'id': case['id'], 'status': 'complete', 'fixture': case['fixture'],
        'rules': {'profile': case['rules'], 'match_type': FIXTURES[case['fixture']][1]},
        'controllers': case['controllers'], 'pair': case.get('pair'),
        'club_order': list(clubs), 'native_return': native_result['return'],
        'kickoff': checkpoint(timeline['initial'], 0),
        'setup': {'before': before_setup['teams'], 'effective': kickoff['teams'], 'decisions': setup_ledger},
        'readbacks': packet.get('readbacks'), 'final_teams': packet.get('final_teams'),
        'prompts': packet.get('prompts'), 'tactical_lifetime': lifetime,
        'fixed_coverage': [{'id': f['id'], 'eligible_stops': f['stops'],
                            'uncovered': ['between setup and interval', 'between interval and native return']}
                           for f in case.get('fixed', [])],
        'halftime': halftime, 'first_resumed': resumed,
        'full_time': checkpoint(frames[-1]['view'], len(frames)),
        'interval': {'boundary': history['boundary'], 'before': pause['teams'], 'effective': decisions.teams,
                     'decisions': ledger, 'defaults': defaults},
        'prefix_sha256': digest(history), 'native_trace_sha256': digest(native_result),
        'preparation_seed': history['draws'][0]['seed_before'],
        'kickoff_seed': kickoff['state']['seed'], 'stock_parity': parity,
        'observations': info, 'events': events, 'scenario': scenario,
        'post_interval_draw_blocks': draw_blocks,
    }
    if notices is not None:
        receipt.update(notice_actions=notices, unreached_notices=packet['unreached_notices'])
    if synthetic is not None:
        receipt['synthetic_input'] = synthetic
    return receipt



def verify_forced_keeper(live, packet):
    injected = {key: live[key] for key in ('club', 'player', 'tick')}
    require(packet.get('synthetic_keeper_injury') == injected, 'Native keeper injection was not reached')
    notice = next((entry for entry in packet['notice_actions']
                   if entry['observed']['tick'] == live['tick'] and entry['observed']['club'] == live['club']), None)
    require(notice and notice['observed']['forced']
            and notice['decision']['status'] == live['decision'], 'Unexpected mandatory keeper decision')

    def team(teams):
        return next(t for t in teams if t['club'] == live['club'])

    observed = notice['observed']
    before = team(observed['teams'])
    outgoing = next(p for p in before['xi'] if p['live_player'] == live['player'])
    require(outgoing['selection']['role'] == 0 and not outgoing['selection']['eligible'],
            'Mandatory offer requires an unavailable live keeper')
    if live['decision'] != 'accepted':
        require(packet.get('error') and packet['stopped_teams'] == observed['teams']
                and packet['stopped_draws'] == observed['draws'],
                'Required stop changed the lineup, allowance or random position')
    else:
        applied = notice['decision']['effective']
        after = team(applied['teams'])
        final = team(packet['final_teams'])
        incoming = next(p for p in after['xi'] if p['live_player'] == applied['incoming'])
        require(incoming['selection']['role'] == 0 and incoming['selection']['eligible']
                and after['remaining'] == before['remaining'] - int(not before['keeper_bonus'])
                and not after['keeper_bonus']
                and all(p['live_player'] != live['player'] for p in final['xi']),
                'Keeper cover, charged allowance or no-reentry check failed')
    return {'kind': 'synthetic-live-keeper-injury', 'input': injected, 'notice': notice}


def keeper_scenario(injury, kickoff, readbacks):
    def team(teams):
        return next(t for t in teams if t['club'] == injury['club'])

    before = team(kickoff['teams'])
    unavailable = next(p for p in before['bench'] if p['id'] == injury['player'])
    cover = before['xi'][0]
    resumed = team(readbacks[0]['teams'])['xi'][0]
    require(not unavailable['eligible'] and unavailable['fitness'] == 0
            and cover['live_player'] == resumed['live_player'] != injury['player']
            and resumed['selection']['role'] == 0 and resumed['selection']['eligible'],
            'The synthetic keeper injury did not reach kickoff with legal cover')
    return {'kind': 'synthetic-keeper-injury', 'unavailable': unavailable, 'cover': resumed}


def notice_history(notices, trace):
    if notices is None:
        return None
    for notice in notices:
        observed = notice['observed']
        tick = observed['tick']
        before = {'ticks': trace['ticks'][:tick - 1], 'draws': trace['draws'][:observed['draws']],
                  'events': (trace['setup_events'] + trace['events'])[:observed['events']]}
        notice['reached_sha256'] = digest(before)
        if notice['decision']['status'] == 'accepted':
            applied = notice['decision']['effective']
            scene = applied['scene']
            readback = trace['ticks'][tick - 1]['after']['scenes'][scene - 1]['word14']
            require(readback == applied['incoming'], 'First frame after the notice differs from the accepted exchange')
            notice['first_resumed'] = {'frame': tick, 'scene': scene, 'player': readback}
    return notices


def verify_scenario(expect, frames, events, kickoff, clubs, readbacks):
    if expect is None:
        return None
    kind = expect['kind']
    if kind == 'selected-reserve' and readbacks:
        observed = []
        for label, teams in (('kickoff', kickoff['teams']), ('first-live', readbacks[0]['teams'])):
            side = next(t for t in teams if t['club'] == expect['club'])
            reserve = next((p for p in side['bench'] if p['id'] == expect['player'] and p['eligible']), None)
            if reserve is None:
                break
            observed.append({'phase': label, 'player': reserve, 'remaining': side['remaining']})
        if len(observed) == 2:
            return {'kind': kind, 'observed': observed}
    if kind == 'late-lead':
        side = clubs.index(expect['club'])
        for index, frame in enumerate(frames, 1):
            view = frame['view']
            if view['clock'] >= expect['minute'] and view['score'][side] > view['score'][1 - side]:
                return {'kind': kind, 'observed': checkpoint(view, index)}
    elif kind in {'keeper-injury', 'injury', 'dismissal'}:
        keepers = {p['live_player'] for t in kickoff['teams'] for p in t['xi'] if p['selection']['role'] == 0}
        for event in events:
            if kind in {'injury', 'dismissal'} and event['kind'] == kind:
                return scenario_event(kind, event, readbacks)
            if kind == 'keeper-injury' and event['kind'] == 'injury' and event['player'] in keepers:
                return scenario_event(kind, event, readbacks)
    return {'kind': kind, 'unreached': True}


def scenario_event(kind, event, readbacks):
    after = next((read for read in readbacks or [] if read['tick'] >= event['tick']), None)
    return {'kind': kind, 'observed': event, 'team_readback': after}


def tactical_lifetime(setup, interval, pause, packet):
    readbacks = packet.get('readbacks') or []
    early = [read for read in readbacks if read['tick'] <= len(pause['history']['ticks'])]
    resumed = [read for read in readbacks if read['tick'] > len(pause['history']['ticks'])]
    lifetime = []
    for phase, entries in ((SETUP, setup), (PHASE, interval)):
        for entry in entries:
            request = entry['request']
            if entry['status'] != 'accepted' or request['action']['type'] not in {
                'team-instruction', 'player-instruction', 'role', 'marking'
            }:
                continue
            action = request['action']
            applied = entry['applied']
            bit = 1 << (action.get('item', 1) - 1)
            mask = bit if action['type'] == 'team-instruction' else bit | (bit << 4)
            expected = (applied['effective'] if action['type'] in {'role', 'marking'}
                        else applied['effective'] & mask)
            timeline = []
            if phase == SETUP:
                timeline += [(f'frame-{r["tick"]}', r['teams']) for r in early]
                timeline.append((PHASE, pause['teams']))
            timeline += [(f'frame-{r["tick"]}', r['teams']) for r in resumed]
            timeline.append(('native-return', packet.get('final_teams')))
            effective = []
            for label, teams in timeline:
                if teams is None:
                    continue
                team = next(t for t in teams if t['club'] == request['club'])
                if action['type'] == 'team-instruction':
                    current = team['team_instructions'] & mask
                elif action['type'] in {'role', 'marking'}:
                    player = next((p for p in team['xi'] if p['live_player'] == action['player']), None)
                    if player is None:
                        current = None
                    elif action['type'] == 'role':
                        current = player['selection']['role']
                    else:
                        current = player['marking_target']
                else:
                    lineup = [p['selection'] for p in team['xi']] + team['bench']
                    player = next((p for p in lineup if p['id'] == action['player']), None)
                    current = player['instructions'] & mask if player is not None else None
                effective.append({'readback': label, 'value': current, 'matches': current == expected})
            lifetime.append({'request': request['id'], 'phase': phase, 'expected': expected,
                             'readbacks': effective})
    return lifetime


def execute_case(case, upstream, revision):
    ledger = []
    try:
        engine = load(upstream, revision, case['fixture'])
    except (ValueError, KeyError, ImportError, OSError, subprocess.CalledProcessError) as error:
        return {'receipt': {'id': case['id'], 'status': 'failed', 'error': str(error), 'decisions': ledger}}
    try:
        receipt = run_case(engine, case, ledger)
        require(all(file_digest(upstream / path) == sha
                    for path, sha in engine[-1]['source_files'].items()), 'Source fixture changed during the run')
    except (ValueError, KeyError) as error:
        receipt = {'id': case['id'], 'status': 'failed', 'error': str(error), 'decisions': ledger}
    return {'receipt': receipt, 'provenance': engine[-1]}


def run_manifest(manifest, upstream, timeout=180, jobs=1):
    def worker(case):
        args = [sys.executable, '-m', 'headless.debug', str(upstream), manifest['engine']]
        try:
            result = subprocess.run(args, input=canonical(case), capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return {'receipt': {'id': case['id'], 'status': 'timeout'}}
        if result.returncode:
            return {'receipt': {'id': case['id'], 'status': 'worker-lost',
                                'exit_code': result.returncode,
                                'error': result.stderr.decode(errors='replace').strip().splitlines()[-1:]}}
        return json.loads(result.stdout)

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        results = list(pool.map(worker, manifest['cases']))
    cases = [result['receipt'] for result in results]
    provenance = {case['fixture']: result['provenance'] for case, result in zip(manifest['cases'], results)
                  if 'provenance' in result}
    return {'schema': RECEIPT, 'mode': 'local-debug', 'manifest': manifest,
            'provenance': provenance, 'execution': {'timeout': timeout},
            'cases': cases, 'outcome_sha256': digest(cases), 'comparison': compare(cases)}


def compare(cases):
    groups = {}
    deltas = []
    statuses = Counter(case['status'] for case in cases)
    refusals = sum(item['status'] == 'rejected' for case in cases
                   for item in (case.get('setup', {}).get('decisions', [])
                                + case.get('interval', {}).get('decisions', case.get('decisions', []))))
    for case in cases:
        if case['status'] == 'complete' and case['pair']:
            pair = case['pair']
            groups.setdefault((case['fixture'], case['rules']['profile'], pair['club']), {})[pair['arm']] = case
    for (fixture, profile, club), arms in groups.items():
        if 'hold' not in arms:
            continue
        hold = arms['hold']
        for arm, treatment in arms.items():
            if arm == 'hold':
                continue
            require(hold['prefix_sha256'] == treatment['prefix_sha256'], f'Mismatched prefix in {fixture}/{club}')
            require(hold['controllers'] == treatment['controllers'], f'Mismatched assignments in {fixture}/{club}')
            if treatment['pair'].get('stop') == 'notice':
                held_notice = hold['notice_actions'][0]
                edited_notice = treatment['notice_actions'][0]
                require(held_notice['observed'] == edited_notice['observed']
                        and held_notice['reached_sha256'] == edited_notice['reached_sha256']
                        and held_notice['decision']['status'] == 'hold'
                        and edited_notice['decision']['status'] == 'accepted',
                        f'Mismatched native notice or unconfirmed exchange in {fixture}/{club}')

            side = hold['club_order'].index(club)
            differentials = [r['full_time']['score'][side] - r['full_time']['score'][1 - side]
                             for r in (hold, treatment)]
            left, right = (r['post_interval_draw_blocks'] for r in (hold, treatment))
            first = next((a['first'] for a, b in zip(left, right) if a != b), None)
            if first is None and len(left) != len(right):
                first = (left if len(left) > len(right) else right)[min(len(left), len(right))]['first']
            deltas.append({'fixture': fixture, 'profile': profile, 'club': club, 'arm': arm,
                           'hold': hold['id'], 'treatment': treatment['id'],
                           'goal_difference_delta': differentials[1] - differentials[0],
                           'first_differing_post_interval_draw_block': first})
    forced = {}
    for case in cases:
        scenario = case.get('scenario') or {}
        if scenario.get('kind') == 'synthetic-live-keeper-injury':
            key = (case['rules']['profile'], digest(scenario['input']))
            observation = (case['prefix_sha256'], scenario['notice']['observed'])
            require(key not in forced or forced[key] == observation, 'Forced-keeper arms reached different stops')
            forced[key] = observation
    independent = {}
    for pair in deltas:
        independent.setdefault(pair['arm'], {}).setdefault(pair['fixture'], []).append(pair['goal_difference_delta'])
    uncertainty = {}
    for arm, fixtures in independent.items():
        averages = [statistics.mean(d) for d in fixtures.values()]
        uncertainty[arm] = {'fixture_starts': len(averages), 'mean': statistics.mean(averages),
                            'range_of_start_means': [min(averages), max(averages)],
                            'standard_error': (statistics.stdev(averages) / len(averages) ** 0.5
                                               if len(averages) > 1 else None)}
    return {'statuses': dict(statuses), 'refused_requests': refusals, 'pairs': deltas,
            'uncertainty': uncertainty}


if __name__ == '__main__':
    packet = execute_case(json.load(sys.stdin), Path(sys.argv[1]), sys.argv[2])
    sys.stdout.buffer.write(canonical(packet))
