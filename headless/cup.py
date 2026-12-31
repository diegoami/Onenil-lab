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
        require(isinstance(case, dict) and set(case) == {'id', 'rules', 'order'},
                'Invalid cup case fields')
        identifier = case['id']
        require(isinstance(identifier, str) and identifier and identifier not in ids,
                'Cup case IDs must be unique')
        ids.add(identifier)
        require(case['rules'] in ('original', 'expanded'), 'Unsupported cup rules')
        order = case['order']
        require(isinstance(order, list) and len(order) <= 32 and all(key in KEYS for key in order),
                'Invalid cup penalty-order keys')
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
        try:
            result = subprocess.run([binary, '--debug', originals, case['rules'], order],
                                    capture_output=True, timeout=timeout)
            if result.returncode:
                return {**receipt, 'status': 'failed', 'exit_code': result.returncode,
                        'error': result.stderr.decode(errors='replace').strip()}
            data = json.loads(result.stdout)
            parts = data['parts']
            extra = parts.index('ExtraFirst')
            require(parts[extra:extra + 3] == ['ExtraFirst', 'ExtraSecond', 'ShootOut']
                    and data['pre_shootout_sha256'] and data['publication']['reloaded'],
                    'Missing native extra time, shootout, or season reload')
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
    for treatment in cases:
        if treatment['status'] != 'complete' or not any(item['answer'] for item in treatment['order']):
            continue
        holds = [case for case in cases if case['status'] == 'complete' and case['rules'] == treatment['rules']
                 and not any(item['answer'] for item in case['order'])]
        for hold in holds:
            for field in ('start_sha256', 'pre_shootout_sha256'):
                require(hold[field] == treatment[field], f'Cup cases differ in {field}')
            comparison.append({'profile': hold['rules'], 'hold': hold['id'], 'script': treatment['id'],
                               'prefix_sha256': hold['pre_shootout_sha256'],
                               'shootouts': [case['result']['shootout'] for case in (hold, treatment)],
                               'published_winners': [case['publication']['winner'] for case in (hold, treatment)]})
    return {'schema': RECEIPT, 'mode': 'local-debug', 'manifest': manifest,
            'provenance': {'worker_sha256': worker_digest, 'sources_unchanged': True},
            'execution': {'timeout': timeout}, 'outcome_sha256': digest(cases),
            'cases': cases, 'comparison': comparison}
