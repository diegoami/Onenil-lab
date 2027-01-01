"""Local watched cup-week runner over the original inputs used by T210."""

from concurrent.futures import ThreadPoolExecutor
import json
import subprocess

from headless.run import digest, file_digest, require

SCHEMA = 'onenil-lab/cup-debug-manifest/1'
RECEIPT = 'onenil-lab/cup-debug-receipt/1'
ORIGINALS = ('SAVE1.1-0', 'ENGL-95.DAT', '1-0.EXE')
KEYS = {'up': 'Up', 'down': 'Down', 'return': 'Return', 'escape': 'Esc'}


def validate(manifest):
    require(set(manifest) == {'schema', 'engine', 'fixture', 'cases'}
            and manifest['schema'] == SCHEMA and manifest['fixture'] == 't210-week-41',
            'Invalid cup debug manifest')
    revision = manifest['engine']
    require(isinstance(revision, str) and len(revision) == 40
            and all(c in '0123456789abcdef' for c in revision),
            'Cup manifest requires a full engine commit')
    cases = manifest['cases']
    require(isinstance(cases, list) and cases, 'Expected one or more cup cases')
    ids = set()
    for case in cases:
        require(isinstance(case, dict) and {'id', 'rules', 'order'} <= case.keys()
                and case.keys() <= {'id', 'rules', 'order', 'extra_exchange', 'second_extra_exchange', 'expect_exhausted'},
                'Invalid cup case fields')
        identifier = case['id']
        require(isinstance(identifier, str) and identifier and identifier not in ids,
                'Cup case IDs must be unique')
        ids.add(identifier)
        require(case['rules'] in ('original', 'expanded'), 'Unsupported cup rules')
        order = case['order']
        require(isinstance(order, list) and len(order) <= 32 and all(key in KEYS for key in order),
                'Invalid cup penalty-order keys')
        require('expect_exhausted' not in case or
                (case['expect_exhausted'] is True and 'second_extra_exchange' in case),
                'An exhausted attempt must specify the second extra-time exchange')
        for field in ('extra_exchange', 'second_extra_exchange'):
            if field not in case:
                continue
            slots = case[field]
            require(not order and isinstance(slots, list) and len(slots) == 2
                    and all(type(slot) is int for slot in slots)
                    and 2 <= slots[0] <= 11 and 12 <= slots[1] <= 17,
                    'Expected one outfield starter and reserve slot for the extra-time team screen')
    return manifest


def run_manifest(manifest, upstream, originals, binary, timeout, jobs):
    def git(*args):
        return subprocess.check_output(['git', *args], cwd=upstream, text=True).strip()

    require(git('rev-parse', '--show-toplevel') == str(upstream), 'Pass the root of the engine checkout')
    require(git('rev-parse', 'HEAD') == manifest['engine'], 'Engine checkout does not match the cup pin')
    require(not git('status', '--porcelain', '--untracked-files=normal'), 'Engine checkout has local edits')
    sources = [originals / name for name in ORIGINALS]
    original_digests = [file_digest(source) for source in sources]
    worker_digest = file_digest(binary)

    def worker(case):
        receipt = {'id': case['id'], 'rules': case['rules']}
        order = ','.join(case['order']) or 'native'
        exchange = case.get('extra_exchange')
        command = [binary, '--debug', originals, case['rules'], order]
        second = case.get('second_extra_exchange')
        if exchange:
            command.append(':'.join(map(str, exchange)))
        if second:
            phase = 'second-exhausted' if case.get('expect_exhausted') else 'second'
            command.append(':'.join([phase, *map(str, second)]))
        try:
            result = subprocess.run(command, capture_output=True, timeout=timeout)
            if result.returncode:
                return {**receipt, 'status': 'failed', 'exit_code': result.returncode,
                        'error': result.stderr.decode(errors='replace').strip()}
            data = json.loads(result.stdout)
            parts = data['parts']
            extra = parts.index('ExtraFirst')
            require(parts[extra:extra + 2] == ['ExtraFirst', 'ExtraSecond']
                    and data['publication']['reloaded'], 'Missing native extra time or season reload')
            if exchange:
                require(data['extra_players'] and data['extra_first_tick']
                        and data['pre_extra_sha256'], 'Missing confirmed extra-time exchange or restart')
            if second:
                require(data['second_extra_players'] and data['second_extra_first_tick']
                        and data['pre_second_extra_sha256']
                        and data['second_extra_quota_refused'] == case.get('expect_exhausted', False),
                        'Missing second extra-time exchange or native quota refusal')
            if not (exchange or second):
                require('ShootOut' in parts and data['pre_shootout_sha256'],
                        'Missing native shootout')
            order_reads = data['order']
            require([item['answer'] for item in order_reads if item['answer'] is not None]
                    == [KEYS[key] for key in case['order']] and all(item['screen_sha256'] for item in order_reads),
                    'Native penalty-order prompt readback differs from the script')
            return {**receipt, **data, 'status': 'complete'}
        except subprocess.TimeoutExpired:
            return {**receipt, 'status': 'timeout'}
        except (ValueError, KeyError) as error:
            return {**receipt, 'status': 'failed', 'error': str(error)}

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        cases = list(pool.map(worker, manifest['cases']))
    require([file_digest(source) for source in sources] == original_digests, 'Cup source files changed')
    require(file_digest(binary) == worker_digest, 'Cup worker changed')

    comparison = []
    holds = [(case, result) for case, result in zip(manifest['cases'], cases)
             if result['status'] == 'complete' and not (case.get('second_extra_exchange') or case['order'])]
    for case, treatment in zip(manifest['cases'], cases):
        second = case.get('second_extra_exchange')
        if treatment['status'] != 'complete' or not (second or case.get('extra_exchange') or case['order']):
            continue
        if second:
            prefix, phase = 'pre_second_extra_sha256', 'ExtraSecond'
        elif case.get('extra_exchange'):
            prefix, phase = 'pre_extra_sha256', 'ExtraFirst'
        else:
            prefix, phase = 'pre_shootout_sha256', None
        first = case.get('extra_exchange') if second else None
        for hold_case, hold in holds:
            if hold['rules'] != treatment['rules'] or hold_case.get('extra_exchange') != first:
                continue
            for field in ('start_sha256', prefix):
                require(hold[field] == treatment[field], f'Cup cases differ in {field}')
            paired = {'profile': hold['rules'], 'hold': hold['id'], 'script': treatment['id'],
                      'prefix_sha256': hold[prefix],
                      'shootouts': [case['result']['shootout'] for case in (hold, treatment)],
                      'published_winners': [case['publication']['winner'] for case in (hold, treatment)]}
            if phase:
                reached = lambda run: next(mark for mark in run['extra_boundaries']
                                          if mark['phase'] == phase and mark['edge'] == 'before')
                require(reached(hold) == reached(treatment), 'Cup cases reached different extra-time stops')
                paired['exchange'] = treatment['second_extra_players' if second else 'extra_players']
                if second:
                    paired['quota_refused'] = treatment['second_extra_quota_refused']
                    if paired['quota_refused']:
                        for field in ('trace_sha256', 'draws_sha256', 'publication'):
                            require(hold[field] == treatment[field], f'Refused exchange changed {field}')
            comparison.append(paired)
    return {'schema': RECEIPT, 'mode': 'local-debug', 'manifest': manifest,
            'provenance': {'worker_sha256': worker_digest, 'sources_unchanged': True},
            'execution': {'timeout': timeout}, 'outcome_sha256': digest(cases),
            'cases': cases, 'comparison': comparison}
