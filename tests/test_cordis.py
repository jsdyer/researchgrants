import unittest
from unittest.mock import patch

from scripts import cordis_api as api


class TestExport(unittest.TestCase):
    def setUp(self):
        quiet = patch("builtins.print")
        quiet.start()
        self.addCleanup(quiet.stop)

    def test_one_task_only(self):
        calls = []
        def fake(name, **params):
            calls.append(name)
            return {'result': [], 'taskID': 2, 'query': api.QUERY, 'numberOfRecords': '8',
                    'numberOfProcessedRecords': '8', 'destinationFileUri': 'ignored'}
        self.assertEqual(api.capture(fake, lambda _: None), 8)
        self.assertEqual(calls, ['listExtractions', 'getExtraction', 'getExtractionStatus'])

    def test_idle_required(self):
        def busy(name):
            return {'result': [{'query': 'unrelated'}]}
        with self.assertRaises(api.Unavailable):
            api.capture(busy)

    def test_no_partial_results_or_duplicate(self):
        def waiting(name, **params):
            self.assertNotEqual(name, 'getExtraction')
            return {'result': [{'query': api.QUERY, 'taskID': 2}], 'taskID': 2,
                    'query': api.QUERY, 'numberOfRecords': '10', 'numberOfProcessedRecords': '1'}
        with self.assertRaises(api.Unavailable):
            api.capture(waiting, lambda _: None)
