import unittest
from unittest.mock import Mock

from headless.debug import Decision, PHASE, SETUP


class DebugDecisionTests(unittest.TestCase):
    def setUp(self):
        self.engine = Mock()
        self.case = {'id': 'case', 'controllers': {'130': 'native', '17': 'script'}}
        self.teams = [{'club': 130}, {'club': 17}]
        self.action = {'type': 'substitute', 'outgoing': 323, 'incoming': 335}
        self.request = {'id': 'first', 'club': 17, 'decision': 'case/half-time/17',
                        'phase': PHASE, 'revision': 0, 'action': self.action}
        self.decision = Decision(self.engine, self.case, self.teams)

    def test_engine_refusal_keeps_revision_and_duplicate_cannot_apply(self):
        self.engine.exchange.side_effect = [ValueError('unavailable'), '{"scene":14}']
        self.assertEqual(self.decision.submit(self.request)['reason'], 'unavailable')
        self.assertEqual(self.decision.revisions[17], 0)
        self.assertEqual(self.decision.submit(self.request)['revision'], 1)
        self.assertEqual(self.decision.submit(self.request)['reason'], 'duplicate-action')
        self.assertEqual(self.engine.exchange.call_count, 2)

    def test_authority_is_bound_to_club_phase_and_decision(self):
        for changed, expected in [({'club': 130}, 'side-unavailable'),
                                  ({'phase': SETUP}, 'wrong-phase'),
                                  ({'decision': 'another/half-time/17'}, 'wrong-decision'),
                                  ({'revision': False}, 'stale-revision')]:
            self.assertEqual(self.decision.submit({**self.request, **changed})['reason'], expected)
        self.engine.exchange.assert_not_called()

    def test_setup_starter_uses_the_setup_operation(self):
        decision = Decision(self.engine, self.case, self.teams, SETUP)
        self.engine.select_starter.return_value = '{"scene":14}'
        request = {**self.request, 'phase': SETUP, 'decision': 'case/setup/17',
                   'action': {**self.action, 'type': 'starter'}}
        self.assertEqual(decision.submit(request)['status'], 'accepted')
        self.engine.select_starter.assert_called_once_with(17, 323, 335)
        self.engine.exchange.assert_not_called()


class WorkerFailureTests(unittest.TestCase):
    def test_timeout_and_worker_loss_are_retained_as_case_results(self):
        import subprocess
        from pathlib import Path
        from unittest.mock import patch

        from headless.debug import run_manifest

        manifest = {'engine': 'fixture-revision', 'cases': [{'id': 'timeout'}, {'id': 'worker-lost'}]}
        with patch('headless.debug.subprocess.run', side_effect=[
            subprocess.TimeoutExpired('worker', 1),
            subprocess.CompletedProcess('worker', -9, stdout=b'', stderr=b''),
        ]):
            result = run_manifest(manifest, Path('/fixture'), timeout=1)
        self.assertEqual([case['status'] for case in result['cases']], ['timeout', 'worker-lost'])
        self.assertEqual(result['cases'][1]['exit_code'], -9)


class CupManifestTests(unittest.TestCase):
    def test_native_hold_and_order_keys_are_explicit(self):
        from headless import cup

        hold = {'id': 'hold', 'rules': 'original', 'order': []}
        trial = {'id': 'script', 'rules': 'original', 'order': ['down', 'return']}
        manifest = {'schema': cup.SCHEMA, 'engine': 'a' * 40, 'fixture': 't210-week-41',
                    'cases': [hold, trial]}
        self.assertEqual(cup.validate(manifest), manifest)
        for edit in ({'id': 'hold'}, {'order': ['invalid']}, {'rules': 'unknown'}):
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                cup.validate({**manifest, 'cases': [hold, {**trial, **edit}]})

    def test_extra_time_exchange_has_slot_bounds_and_its_own_arm(self):
        from headless import cup

        case = {'id': 'trial', 'rules': 'expanded', 'order': [], 'extra_exchange': [2, 15]}
        manifest = {'schema': cup.SCHEMA, 'engine': 'a' * 40, 'fixture': 't210-week-41', 'cases': [case]}
        self.assertEqual(cup.validate(manifest), manifest)
        for edit in ({'extra_exchange': [1, 15]}, {'extra_exchange': [2, 11]}, {'order': ['return']}):
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                cup.validate({**manifest, 'cases': [{**case, **edit}]})

    def test_second_extra_time_can_pair_a_refusal_with_a_first_half_exchange(self):
        from headless import cup

        case = {'id': 'exhausted', 'rules': 'original', 'order': [], 'extra_exchange': [2, 13],
                'second_extra_exchange': [9, 14], 'expect_exhausted': True}
        manifest = {'schema': cup.SCHEMA, 'engine': 'a' * 40, 'fixture': 't210-week-41', 'cases': [case]}
        self.assertEqual(cup.validate(manifest), manifest)
        with self.assertRaises(ValueError):
            cup.validate({**manifest, 'cases': [{k: v for k, v in case.items() if k != 'second_extra_exchange'}]})
