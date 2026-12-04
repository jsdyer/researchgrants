"""Optional manual verification of the reviewed NSERC record IDs, outside the offline build."""
import argparse
from decimal import Decimal
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen

from build import ROOT, read


class Record(HTMLParser):
    def __init__(self):
        super().__init__()
        self.fields = {}
        self.label = ''
        self.kind = None

    def handle_starttag(self, tag, attrs):
        if tag == 'span':
            self.kind = dict(attrs).get('class')
            self.value = ''

    def handle_data(self, text):
        if self.kind:
            self.value += text

    def handle_endtag(self, tag):
        if tag == 'span':
            if self.kind == 'award-db-item-label':
                self.label = self.value.strip()
            elif self.kind == 'award-db-item-value':
                self.fields[self.label] = self.value.strip()
            self.kind = None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--saved', type=Path, help='Read previously downloaded NUMBER.html files.')
    args = parser.parse_args()
    cfg = read(ROOT/'web/config.json')
    data = ROOT/'web/data'
    ids = {p['file'] for p in cfg['projects']}
    rows = [r for group in read(data/'index.json')['groups'] for r in read(data/group['file'])
            if r[10] == 'NSERC' and r[9] in ids]
    for project in cfg['projects']:
        for year, number in project['records'].items():
            url = f"{cfg['nsercDatabase']}/{number}"
            if args.saved:
                html = (args.saved/f'{number}.html').read_text()
            else:
                with urlopen(Request(url, headers={'User-Agent':'CoolCode grant source check (+https://coolcode.ca/researchgrants/)'}), timeout=60) as response:
                    html = response.read().decode()
            record = Record()
            record.feed(html)
            f = record.fields
            row, = [r for r in rows if r[9] == project['file'] and r[2] == year]
            fields = {'Application ID':row[9], 'Fiscal year':f'{year}-{int(year)+1}',
                      'Project lead name':row[6], 'Institution':row[3]}
            amount = Decimal(f['Award amount'].removeprefix('CA$').replace(',',''))
            if any(f.get(k) != v for k,v in fields.items()) or amount != Decimal(row[7]):
                raise ValueError('Review '+url)
            print(year, row[9], url)


if __name__ == '__main__':
    main()
