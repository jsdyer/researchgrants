"""Make a public, contact-free Horizon Europe index from one official CORDIS release."""
import argparse
import csv
from datetime import date, datetime, timezone
from decimal import Decimal
from io import BytesIO, TextIOWrapper
import re
import json
from pathlib import Path
import shutil
from tempfile import TemporaryFile
from urllib.request import urlopen
from zipfile import ZipFile

SOURCE = 'https://cordis.europa.eu/data/cordis-HORIZONprojects-csv.zip'
DIRECTORY = Path(__file__).resolve().parents[1] / 'web' / 'cordis'
ROLES = ('coordinator', 'participant', 'associatedPartner', 'thirdParty', 'partner', 'internationalPartner')


def records(archive, filename):
    if archive.getinfo(filename).file_size > 600_000_000:
        raise ValueError('Unexpectedly large CORDIS release')
    with TextIOWrapper(archive.open(filename), encoding='utf-8-sig', newline='') as source:
        yield from csv.DictReader(source, delimiter=';')


def cents(value):
    result = Decimal(value.replace(',', '.')) * 100
    if result < 0 or result != int(result):
        raise ValueError('Invalid maximum contribution')
    return int(result)


def extract(archive, historical=False):
    edition = date(*archive.getinfo('project.csv').date_time[:3]).isoformat()
    projects = {}
    for row in records(archive, 'project.csv'):
        pid = row['id']
        if not re.fullmatch(r'[a-zA-Z0-9*._-]+', pid) or pid in projects or not row['title']:
            raise ValueError('Invalid CORDIS project')
        start, end = (date.fromisoformat(row[key]).isoformat() if row[key] or not historical else ''
                      for key in ['startDate', 'endDate'])
        amount = cents(row['ecMaxContribution']) if row['ecMaxContribution'] or not historical else None
        projects[pid] = [pid, row['acronym'], row['title'], start, end, row['status'],
                         amount, [None], [], row['frameworkProgramme']]

    organizations, canadian = {}, set()
    for row in records(archive, 'organization.csv'):
        pid = row['projectID']
        members = projects[pid][7]
        if not row['name'] or (not historical and not row['organisationID']):
            raise ValueError('Missing CORDIS organization')
        item = tuple(row[k] for k in ('organisationID', 'name', 'shortName', 'city', 'country'))
        idx = organizations.setdefault(item, len(organizations))
        role = ROLES.index(row['role'])
        if role == 0:
            if members[0] is not None:
                raise ValueError('Multiple coordinators')
            members[0] = [idx, role]
        else:
            members.append([idx, role])
        if 'CA' in item[-1].split(';'):
            canadian.add(pid)
    for row in records(archive, 'euroSciVoc.csv'):
        terms = projects[row['projectID']][8]
        term = row['euroSciVocTitle']
        if term and term not in terms:
            terms.append(term)
    if any(project[7][0] is None for project in projects.values()):
        raise ValueError('Missing coordinator')
    total = len(projects)
    if historical:
        projects = {pid: project for pid, project in projects.items() if pid in canadian}
    return dict(edition=edition, canada=len(canadian), exported=total, organizations=list(organizations),
                projects=sorted(projects.values(), key=lambda p: p[0]))


def save(data, output=DIRECTORY):
    output.mkdir(exist_ok=True)
    meta = output / 'edition.json'
    previous = json.loads(meta.read_text()) if meta.exists() else {}
    today = datetime.now(timezone.utc).date().isoformat()
    if not previous.get('edition', '') <= data['edition'] <= today:
        raise ValueError('Stale or future CORDIS release')
    count = len(data['projects'])
    if (count < max(24000, previous.get('projects', 0)*0.98)
            or len(data['organizations']) < 35000 or data['canada'] < 400
            or sum(bool(p[8]) for p in data['projects']) < 19000):
        raise ValueError('Incomplete CORDIS release')
    body = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    (output / 'projects.json').write_text(body + '\n', encoding='utf-8')
    stamp = dict(checked=today, edition=data['edition'], projects=count, canada=data['canada'])
    meta.write_text(json.dumps(stamp) + '\n')
    print(stamp)


def save_historical(path, output=DIRECTORY):
    # The operator's export may wrap the CSV files inside a second ZIP.
    with ZipFile(path) as outer:
        if 'csv.zip' in outer.namelist():
            if outer.getinfo('csv.zip').file_size > 100_000_000:
                raise ValueError('Unexpected CORDIS export size')
            with ZipFile(BytesIO(outer.read('csv.zip'))) as archive:
                data = extract(archive, historical=True)
        else:
            data = extract(outer, historical=True)
    if data['canada'] < 1200 or not all(p[9] for p in data['projects']):
        raise ValueError('Incomplete CORDIS export')
    # Remove organizations which appeared only in records without a coded Canadian team.
    used = sorted({idx for p in data['projects'] for idx, role in p[7]})
    remap = {old: new for new, old in enumerate(used)}
    data['organizations'] = [data['organizations'][idx] for idx in used]
    for project in data['projects']:
        project[7] = [[remap[idx], role] for idx, role in project[7]]
    output.mkdir(exist_ok=True)
    body = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    (output/'canada.json').write_text(body + '\n', encoding='utf-8')
    print(data['edition'], data['exported'], data['canada'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--file', type=Path, help='Local copy of the official Horizon Europe CSV ZIP')
    parser.add_argument('--canada', type=Path, help='Existing CORDIS Canada export ZIP')
    args = parser.parse_args()
    if args.canada:
        save_historical(args.canada)
        raise SystemExit(0)
    with TemporaryFile() as stream:
        if not args.file:
            with urlopen(SOURCE, timeout=120) as source:
                shutil.copyfileobj(source, stream)
        with ZipFile(args.file or stream) as archive:
            save(extract(archive))
