import copy
from pathlib import Path
import unittest
from unittest.mock import Mock

from headless import run


SMOKE = Path(__file__).resolve().parents[1] / 'headless/smoke.json'
HOLD_REQUEST = {'phase': 'half-time', 'revision': 0, 'club': 130, 'action': run.HOLD}


class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.manifest = run.read_json(SMOKE)

    def test_smoke_manifest(self):
        self.assertEqual(len(run.validate_manifest(self.manifest)['cases']), 4)

    def test_expanded_cannot_silently_run_as_original(self):
        self.manifest['rules']['profile'] = 'expanded'
        with self.assertRaisesRegex(ValueError, 'original friendly'):
            run.validate_manifest(self.manifest)

    def test_duplicate_case_ids_are_rejected(self):
        self.manifest['cases'].append(self.manifest['cases'][0])
        with self.assertRaisesRegex(ValueError, 'unique'):
            run.validate_manifest(self.manifest)


class IntervalTests(unittest.TestCase):
    def setUp(self):
        self.native = Mock()
        self.initial = {'club': 130, 'roster': list(range(2581, 2601)), 'remaining_subs': 7}
        self.interval = run.Interval(self.native, self.initial)

    def test_rejections_do_not_consume_the_interval(self):
        requests = [
            (None, 'malformed-request'),
            ({**HOLD_REQUEST, 'phase': 'kickoff'}, 'wrong-phase'),
            ({**HOLD_REQUEST, 'revision': False}, 'stale-revision'),
            ({**HOLD_REQUEST, 'club': 17}, 'side-unavailable'),
            ({**HOLD_REQUEST, 'action': {**run.SUBSTITUTE, 'outgoing': 2582.0}}, 'action-unavailable'),
            ({**HOLD_REQUEST, 'action': {'type': 'formation'}}, 'action-unavailable'),
        ]
        expected = copy.deepcopy(self.initial)
        for request, reason in requests:
            with self.subTest(reason=reason):
                self.assertEqual(self.interval.submit(request)['reason'], reason)
                self.assertIsNone(self.interval.applied)
                self.assertEqual(self.interval.snapshot, expected)
        self.assertEqual(self.interval.submit(HOLD_REQUEST)['status'], 'accepted')
        self.assertEqual(self.interval.submit(HOLD_REQUEST)['reason'], 'decision-already-applied')
        self.native.apply_interval_replacement.assert_not_called()

    def test_exhausted_allowance_does_not_call_the_engine(self):
        self.initial['remaining_subs'] = 0
        request = {**HOLD_REQUEST, 'action': run.SUBSTITUTE}
        self.assertEqual(self.interval.submit(request)['reason'], 'action-unavailable')
        self.assertIsNone(self.interval.applied)
        self.native.apply_interval_replacement.assert_not_called()


class ReplayTests(unittest.TestCase):
    def test_events_are_compared_and_invalid_digest_is_rejected(self):
        cases = [{'id': 'case', 'events': [{'kind': 'goal'}]}]
        expected = {'schema': run.RECEIPT_SCHEMA, 'cases': cases, 'outcome_sha256': run.digest(cases),
                    'provenance': {'fixture_sha256': 'fixture'}}
        actual = copy.deepcopy(expected)
        run.verify_replay(expected, actual)
        actual['cases'][0]['events'][0]['kind'] = 'booking'
        with self.assertRaisesRegex(ValueError, 'Replay differs in case'):
            run.verify_replay(expected, actual)
        expected['outcome_sha256'] = 'invalid'
        with self.assertRaisesRegex(ValueError, 'Recorded outcome digest is invalid'):
            run.verify_replay(expected, actual)
