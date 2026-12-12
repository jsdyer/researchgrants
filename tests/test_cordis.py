import unittest
from scripts import cordis_api as api


class TestExport(unittest.TestCase):
    def test_only_compare_matching_completed_export(self):
        entry = dict(query=api.QUERY, numberOfRecords='25', destinationFileUri='unused')
        body = dict(status=True, payload=dict(result=[entry]))
        self.assertEqual(api.verify(body,25), 'match')
        self.assertEqual(api.verify(body,22), 'different')
        entry['query'] = 'other'
        self.assertEqual(api.verify(body,25), 'unavailable')
        entry.update(query=api.QUERY, destinationFileUri=None)
        self.assertEqual(api.verify(body,25), 'unavailable')
        body['status'] = False
        with self.assertRaises(ValueError):
            api.verify(body,25)

    def test_canada_programmes(self):
        import json
        data = json.loads(api.DATA.read_text())
        self.assertEqual(len(data['projects']), data['canada'])
        self.assertEqual(len({p[0] for p in data['projects']}), data['canada'])
        self.assertTrue(all(any(data['organizations'][i][4]=='CA' for i,role in p[7]) for p in data['projects']))
        self.assertTrue({'FP7','HORIZON','H2020'} <= {p[9] for p in data['projects']})
        self.assertTrue(all(len(org)==5 for org in data['organizations']))

class TestBulk(unittest.TestCase):
    def test_official_release(self):
        import json
        from scripts import cordis
        data = json.loads((cordis.DIRECTORY / 'projects.json').read_text())
        stamp = json.loads((cordis.DIRECTORY / 'edition.json').read_text())
        self.assertEqual(stamp['edition'], data['edition'])
        self.assertEqual(len({p[0] for p in data['projects']}), stamp['projects'])
        self.assertTrue(all(p[7][0][1] == 0 and p[6] >= 0 for p in data['projects']))
        participating = sum(any('CA' in data['organizations'][i][4].split(';') for i, role in p[7])
                            for p in data['projects'])
        self.assertEqual(participating, stamp['canada'])
        self.assertGreater(participating, 400)

    def test_currency_and_guard(self):
        from scripts import cordis
        import tempfile
        from pathlib import Path
        self.assertEqual(cordis.cents('1321,93'), 132193)
        with self.assertRaises(ValueError):
            cordis.cents('0,031')
        with tempfile.TemporaryDirectory() as temp, self.assertRaises(ValueError):
            cordis.save(dict(edition='2025-06-01', projects=[]), Path(temp))
