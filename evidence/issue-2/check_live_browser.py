#!/usr/bin/env python3
"""Run the same native web exhibition twice and compare the halftime decisions."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

from playwright.sync_api import expect, sync_playwright


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def check_pair(page, url):
    state_url = f'{url}/api/state'
    step_url = f'{url}/api/step'
    decision_url = f'{url}/api/decision'
    primary = page.locator('#primary')
    phase = page.locator('#phase')

    def state():
        response = page.request.get(state_url)
        assert response.ok
        return response.json()

    def at_scene(scene):
        return page.locator(f'#players [data-scene="{scene}"]')

    def first_half():
        expect(primary).to_have_text('Kick off', timeout=120_000)
        page.select_option('#speed', '8')
        history = []

        def observe(response):
            if response.url == step_url:
                value = response.json()
                history.append(digest({key: value[key] for key in ('steps', 'phase', 'view', 'events')}))

        page.on('response', observe)
        try:
            primary.click()
            expect(phase).to_have_text('Half-time', timeout=60_000)
        finally:
            page.remove_listener('response', observe)
        at_break = state()
        assert at_break['steps'] == 1765 and at_break['view']['score'] == [1, 1]
        assert at_break['rules'] == {'profile': 'original', 'match_type': 'friendly'}
        assert at_break['decision']['club'] == 130 and at_break['decision']['remaining_subs'] == 7
        assert at_break['decision']['xi'][1] == 2582
        expect(at_scene(2)).to_have_attribute('data-player', '2582')
        expect(primary).to_be_disabled()
        return at_break, history

    def branch(before, change):
        request = before['decision']
        if change:
            role = next(a for a in request['legal_actions'] if a['type'] == 'substitute')
            rejected = page.request.post(decision_url, headers={'X-Onenil-Action': '1'},
                                         data={'club': 17, 'revision': request['revision'], 'action': role})
            assert rejected.status == 409 and state() == before
            button, incoming, left = '#substitute', 2592, 6
        else:
            button, incoming, left = '#hold', 2582, 7
        with page.expect_response(decision_url) as pending:
            page.locator(button).click()
        assert pending.value.ok
        applied = pending.value.json()
        confirmed = applied['decision']
        assert applied['phase'] == 'half-time' and applied['steps'] == before['steps']
        assert applied['view'] == before['view'] and applied['events'] == before['events']
        assert confirmed['remaining_subs'] == left and confirmed['xi'][1] == incoming
        assert confirmed['revision'] != request['revision'] and not confirmed['legal_actions']
        if change:
            assert confirmed['applied']['boundary'] == '0AB9:7E4F'
            retry = page.request.post(decision_url, headers={'X-Onenil-Action': '1'},
                                      data={'club': 130, 'revision': request['revision'], 'action': role})
            assert retry.status == 409 and state() == applied
        expect(page.locator(f'#interval-xi [data-player="{incoming}"]')).to_be_visible()
        expect(page.locator('#rules')).to_contain_text(f'{left} subs left')
        expect(primary).to_be_enabled()

        # Stretch the browser timer between ticks to inspect the exact DOM frame.
        page.locator('#speed').evaluate("select => select.add(new Option('Capture', '2500'))")
        page.select_option('#speed', '2500')
        with page.expect_response(step_url, timeout=90_000) as stepped:
            primary.click()
        assert stepped.value.ok
        next_frame = stepped.value.json()
        assert next_frame['steps'] == before['steps'] + 1 and next_frame['phase'] == 'second-half'
        assert next_frame['view']['players'][1]['player'] == incoming
        expect(at_scene(2)).to_have_attribute('data-player', str(incoming))
        assert state() == next_frame
        page.select_option('#speed', '8')
        page.locator('#speed option[value="2500"]').evaluate('option => option.remove()')
        expect(phase).to_have_text('Full-time', timeout=60_000)
        final = state()
        assert final['native_return'] == '0AB9:EBE2'
        assert final['view']['score'] == ([1, 2] if change else [1, 4])
        return {'applied': confirmed['applied'], 'xi': confirmed['xi'], 'substitutions_left': left,
                'first_resumed': {'steps': next_frame['steps'], 'view': next_frame['view'],
                                  'scene_2_rendered_player': incoming},
                'full_time': {'steps': final['steps'], 'score': final['view']['score'],
                              'native_return': final['native_return']}}

    response = page.goto(url)
    assert response.ok
    held_at, held_history = first_half()
    held = branch(held_at, False)
    page.locator('#restart').click()
    changed_at, changed_history = first_half()
    assert held_history == changed_history
    assert held_at['view'] == changed_at['view'] and held_at['events'] == changed_at['events']
    assert held_at['decision']['revision'] != changed_at['decision']['revision']
    changed = branch(changed_at, True)
    return {'route': '/', 'fixture': held_at['fixture'], 'rules': held_at['rules'],
            'club_order': [held_at['meta']['clubs'][str(club)] for club in held_at['clubs']],
            'halftime': {'steps': held_at['steps'], 'score': held_at['view']['score'],
                         'step_responses': len(held_history), 'history_sha256': digest(held_history)},
            'hold': held, 'substitution': changed,
            'wrong_side_and_stale_submission_status': 409}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('upstream', type=Path)
    parser.add_argument('--python', default=sys.executable)
    parser.add_argument('--chromium', default='/usr/bin/chromium')
    args = parser.parse_args()
    upstream = args.upstream.resolve()
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=upstream, text=True).strip()
    modified = subprocess.check_output(['git', 'status', '--porcelain', '--', 'engine', 'tools', 'web'],
                                       cwd=upstream, text=True)
    if modified:
        parser.error('Build the release extension from a clean upstream revision before recording evidence')
    extension_sha256 = subprocess.check_output([
        args.python, '-c', 'import hashlib; from pathlib import Path; '
        'from onenil_engine import onenil_engine; '
        'print(hashlib.sha256(Path(onenil_engine.__file__).read_bytes()).hexdigest())',
    ], text=True).strip()
    env = os.environ.copy()
    env.pop('ONENIL_EXPANDED_SUBSTITUTIONS', None)
    command = [args.python, str(upstream / 'tools/play_live_watched.py'), '--port', '0']
    with subprocess.Popen(command, cwd=upstream, stdout=subprocess.PIPE, text=True, env=env) as host:
        try:
            announcement = host.stdout.readline().strip()
            assert 'http://127.0.0.1:' in announcement, announcement
            url = announcement.split()[-1]
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(executable_path=args.chromium)
                try:
                    result = check_pair(browser.new_page(), url)
                    print(json.dumps({'upstream': commit, 'engine_binary_sha256': extension_sha256,
                                      'chromium': browser.version, **result}, indent=2))
                finally:
                    browser.close()
        finally:
            host.terminate()
            try:
                host.wait(timeout=5)
            except subprocess.TimeoutExpired:
                host.kill()


if __name__ == '__main__':
    main()
