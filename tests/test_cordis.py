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


class TestMonthlyCanada(unittest.TestCase):
    def setUp(self):
        from scripts import cordis
        self.merge = cordis.merge_canadian
        self.today = '2027-01-05'
        self.sources = {code: dict(edition='2026-11-27', projects=[], organizations=[], canada=0)
                        for code in cordis.SOURCES}
        self.sources['HORIZON'].update(projects=[self.record('A'), self.record('B')],
                                        canada=2, organizations=[['id', 'Université', '', '', 'CA']])
        self.prior = dict(edition='2026-12-12', exported=4,
                          projects=[self.record('A', title='Newer'), self.record('C'),
                                    self.record('D', 'IC')], organizations=[['id2', 'Academy', '', '', 'CA']])

    @staticmethod
    def record(pid, code='HORIZON', title='Project'):
        return [pid, '', title, '', '', '', None, [[0, 0]], [], code]

    def test_join_and_roll_forward(self):
        first = self.merge(self.sources, self.prior, self.today)
        self.assertEqual(first['additional'], ['C','D'])
        self.assertEqual(first['canada'], 4)
        self.assertEqual(first['projects'][0][2], 'Newer')
        self.assertEqual(first['organizations'][first['projects'][1][7][0][0]][1], 'Université')
        self.assertEqual(first, self.merge(self.sources, first, self.today))
        horizon = self.sources['HORIZON']
        horizon['edition'] = '2027-01-02'
        second = self.merge(self.sources, first, self.today)
        self.assertEqual(second['additional'], ['C','D'])
        self.assertEqual(second['projects'][0][2], 'Project')
        horizon['projects'].extend([self.record('C',title='Updated'),self.record('E')])
        horizon['canada'] = 4
        third = self.merge(self.sources, second, self.today)
        self.assertEqual(third['projects'][2][2], 'Updated')
        self.assertEqual(third['additional'], ['D'])
        self.assertEqual(third['canada'], 5)

    def test_incomplete_and_stale_releases(self):
        prior = self.merge(self.sources, self.prior, self.today)
        with self.assertRaises(ValueError):
            self.merge({}, prior, self.today)
        self.sources['FP4']['edition'] = '2026-09-01'
        with self.assertRaises(ValueError):
            self.merge(self.sources, prior, self.today)
        self.sources['FP4']['edition'] = '2027-05-01'
        with self.assertRaises(ValueError):
            self.merge(self.sources, prior, self.today)

    def test_releases_and_public_status_agree(self):
        import json
        from scripts import cordis
        stamp = json.loads((cordis.DIRECTORY / 'canada-status.json').read_text())
        data = json.loads(api.DATA.read_text())
        self.assertEqual(stamp['checked'], data['checked'])
        self.assertEqual(stamp['projects'], data['canada'])
        self.assertEqual(stamp['releases'], data['releases'])
        self.assertEqual(set(stamp['releases']), cordis.SOURCES.keys())
        self.assertEqual(stamp['projects'], sum(v['canada'] for v in stamp['releases'].values())+
                         len(data['additional']))
        self.assertTrue(all(v['edition'] <= stamp['checked'] for v in stamp['releases'].values()))
        self.assertTrue(set(data['additional']) <= {p[0] for p in data['projects']})
