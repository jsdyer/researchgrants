import json
from pathlib import Path
import sys
import unittest
import xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from build import ROOT,build,match

class PublicationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):build()

    def test_real_examples_are_canonical_and_linked(self):
        cfg=json.loads((ROOT/'web/config.json').read_text())
        urls=[n.text for n in ET.parse(ROOT/'dist/sitemap.xml').findall('./{*}url/{*}loc')]
        base='https://coolcode.ca/'+cfg['id']+'/'
        for page in cfg['pages']:
            path='results/'+page['slug']+'/'
            self.assertIn(base+path,urls)
            html=(ROOT/'dist'/path/'index.html').read_text()
            self.assertIn('rel="canonical" href="'+base+path+'"',html)
            self.assertIn('<tbody><tr>',html)
            self.assertIn(base+path,(ROOT/'dist/index.html').read_text())
        self.assertFalse('{{' in (ROOT/'dist/index.html').read_text())

    def test_shards_cover_the_capture_and_are_nonempty(self):
        data=ROOT/'web/data'; index=json.loads((data/'index.json').read_text())
        self.assertEqual(index['count'],sum(g['count'] for g in index['groups']))
        for group in index['groups']:
            rows=json.loads((data/group['file']).read_text())
            self.assertTrue(rows)
            self.assertTrue(all(row[1]==group['label'] for row in rows))

    def test_dataset_provenance(self):
        from re import search
        page=(ROOT/'dist/index.html').read_text()
        data=json.loads(search(r'<script type="application/ld\+json">(.*?)</script>',page).group(1))
        ds=next(x for x in data['@graph'] if x['@type']=='Dataset')
        self.assertEqual(len(ds['creator']), 3)
        self.assertTrue(all(c['@type'] == 'Organization' for c in ds['creator']))
        self.assertTrue(ds['license'].startswith('https://') and ds['isBasedOn'])

    def test_engineering_guides(self):
        cfg=json.loads((ROOT/'web/config.json').read_text())
        comparison=(ROOT/'dist/results/dalhousie-engineering/index.html').read_text()
        sitemap=(ROOT/'dist/sitemap.xml').read_text()
        self.assertIn('$1,200,000.00',comparison)
        for project in cfg['projects']:
            route='results/'+project['slug']+'/'
            self.assertIn(route,sitemap)
            self.assertIn(route,comparison)
            page=(ROOT/'dist'/route/'index.html').read_text()
            self.assertIn('BreadcrumbList',page)
            for record in project['records'].values():
                self.assertIn(cfg['nsercDatabase']+'/'+str(record),page)
        gu=(ROOT/'dist/results/jason-gu-marine-engineering/index.html').read_text()
        self.assertIn('q=name%3AGu%2C+Jason#matches',gu)
        self.assertIn('q=name%3AGu%2C+Jason+JZ#matches',gu)
        transfers=json.loads((ROOT/'dist/data/shared-files.json').read_text())
        self.assertTrue(transfers)
        self.assertTrue(all(len({r[1] for r in rows})>1 for rows in transfers.values()))
