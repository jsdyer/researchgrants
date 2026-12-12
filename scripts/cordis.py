"""Build both CORDIS collections from official public archives without creating an extraction."""
import argparse
import csv
from datetime import date, datetime, timezone
from decimal import Decimal
from io import TextIOWrapper
import re
import json
from pathlib import Path
import shutil
from tempfile import TemporaryFile, TemporaryDirectory
from time import sleep
from urllib.error import URLError
from urllib.request import Request, urlopen
from zipfile import BadZipFile, ZipFile

# Filename stems and minimum full-project rows for each archive. Check these before filtering.
SOURCES = {
    'HORIZON': ('HORIZON', 24000),
    'H2020': ('h2020', 34000),
    'FP7': ('fp7', 25000),
    'FP6': ('fp6', 9900),
    'FP5': ('fp5', 17000),
    'FP4': ('fp4', 14000),
    'FP3': ('fp3', 5400),
    'FP2': ('fp2', 3800),
    'FP1': ('fp1', 3200),
}
DIRECTORY = Path(__file__).resolve().parents[1] / 'web' / 'cordis'
ROLES = ('coordinator', 'participant', 'associatedPartner', 'thirdParty', 'partner', 'internationalPartner')


def member(archive, filename):
    return filename if filename in archive.namelist() else 'csv/' + filename


def records(archive, filename):
    filename = member(archive, filename)
    if archive.getinfo(filename).file_size > 600_000_000:
        raise ValueError('Unexpectedly large CORDIS release')
    with TextIOWrapper(archive.open(filename), encoding='utf-8-sig', newline='') as source:
        yield from csv.DictReader(source, delimiter=';')


def cents(value):
    result = Decimal(value.replace(',', '.')) * 100
    if result < 0 or result != int(result):
        raise ValueError('Invalid maximum contribution')
    return int(result)


def extract(archive, programme):
    edition = date(*archive.getinfo(member(archive, 'project.csv')).date_time[:3]).isoformat()
    historical = programme != 'HORIZON'
    # Historical archives include incomplete records. Only parse the selected projects.
    selected = {row['projectID'] for row in records(archive, 'organization.csv')
                if 'CA' in row['country'].split(';')} if historical else None
    total = 0
    projects = {}
    for row in records(archive, 'project.csv'):
        total += 1
        pid = row['id']
        if historical and pid not in selected:
            continue
        if row['frameworkProgramme'] != programme:
            raise ValueError('Wrong CORDIS programme')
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
        if historical and pid not in selected:
            continue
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
        if historical and row['projectID'] not in selected:
            continue
        terms = projects[row['projectID']][8]
        term = row['euroSciVocTitle']
        if term and term not in terms:
            terms.append(term)
    if any(project[7][0] is None for project in projects.values()):
        raise ValueError('Missing coordinator')
    if total < SOURCES[programme][1] or (historical and canadian != selected):
        raise ValueError('Incomplete CORDIS programme')
    return dict(edition=edition, canada=len(canadian), exported=total, organizations=list(organizations),
                projects=sorted(projects.values(), key=lambda p: p[0]))


def save(data, output=DIRECTORY, previous=None):
    output.mkdir(exist_ok=True)
    meta = output / 'edition.json'
    if previous is None:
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


def source_url(programme):
    return f'https://cordis.europa.eu/data/cordis-{SOURCES[programme][0]}projects-csv.zip'


def fetch(programme, files=None):
    if files:
        with ZipFile(files / (SOURCES[programme][0] + '.zip')) as archive:
            return extract(archive, programme)
    req = Request(source_url(programme), headers={
        'User-Agent': 'CoolCode Research Grants (+https://coolcode.ca/researchgrants/)'})
    for attempt in range(3):
        try:
            with TemporaryFile() as stream:
                with urlopen(req, timeout=90) as source:
                    while chunk := source.read(1024*1024):
                        if stream.tell() + len(chunk) > 250_000_000:
                            raise ValueError('Unexpected CORDIS download size')
                        stream.write(chunk)
                with ZipFile(stream) as archive:
                    return extract(archive, programme)
        except (URLError, TimeoutError, ConnectionError, BadZipFile):
            if attempt == 2:
                raise
            sleep(4 * (attempt + 1))


def canadian(project, data):
    return any('CA' in data['organizations'][i][4].split(';') for i, _ in project[7])


def merge_canadian(releases, previous, today):
    """Use newer bulk records as they arrive, without losing newer or out-of-scope records."""
    if set(releases) != SOURCES.keys():
        raise ValueError('Incomplete set of CORDIS releases')
    current, sources = {}, {}
    for code, data in releases.items():
        before = previous.get('releases', {}).get(code, {})
        if not before.get('edition', '') <= data['edition'] <= today:
            raise ValueError('Stale or future CORDIS archive for '+code)
        rows = [p for p in data['projects'] if canadian(p, data)]
        if len(rows) != data['canada'] or len(rows) < before.get('canada', 0)*0.98:
            raise ValueError('Incomplete Canadian participation for '+code)
        sources[code] = dict(edition=data['edition'], canada=len(rows), url=source_url(code))
        for project in rows:
            pid = project[0]
            if pid in current or code != project[9]:
                raise ValueError('Duplicate or misclassified CORDIS project')
            current[pid] = (project, data)

    # The original search included four earlier non-framework projects. It was also
    # newer than the initial programme downloads. A new release wins by ID and date.
    baseline = previous.get('baseline') or dict(edition=previous['edition'], exported=previous['exported'])
    extra = []
    existing_extra = set(previous.get('additional', ()))
    horizon_ids = {p[0] for p in releases['HORIZON']['projects']}
    for project in previous['projects']:
        pid, code = project[0], project[9]
        if code in sources and sources[code]['edition'] >= baseline['edition']:
            # Suppress a Canadian link if a newer project file explicitly drops that
            # participant. A project not yet published at all stays in the supplement.
            if not (code == 'HORIZON' and pid in existing_extra and pid not in horizon_ids):
                continue
        if not canadian(project, previous):
            raise ValueError('Missing Canadian participant')
        if pid not in current:
            extra.append(pid)
        elif current[pid][0][9] != code:
            raise ValueError('Project changed programme')
        current[pid] = (project, previous)

    # Organisation indices are local to a release. Rebuild references from full
    # tuples, since older partners can lack IDs or use a different city or name.
    organizations, projects = {}, []
    for pid in sorted(current):
        project, data = current[pid]
        members = []
        for idx, role in project[7]:
            org = tuple(data['organizations'][idx])
            members.append([organizations.setdefault(org, len(organizations)), role])
        projects.append([*project[:7], members, *project[8:]])
    return dict(checked=today, releases=sources, baseline=baseline, additional=sorted(extra),
                canada=len(projects), organizations=list(organizations), projects=projects)


def refresh(output=DIRECTORY, files=None):
    previous = json.loads((output / 'canada.json').read_text(encoding='utf-8'))
    releases = {code: fetch(code, files) for code in SOURCES}
    today = datetime.now(timezone.utc).date().isoformat()
    data = merge_canadian(releases, previous, today)
    if data['canada'] < max(1200, previous['canada']*0.98):
        raise ValueError('Incomplete Canadian project coverage')
    stamp = dict(checked=today, projects=data['canada'], releases=data['releases'],
                 additional=len(data['additional']))
    # No output changes until every download, parse and cross-check has succeeded.
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)
        save(releases['HORIZON'], stage, json.loads((output / 'edition.json').read_text()))
        for name, obj in [('canada', data), ('canada-status', stamp)]:
            (stage / (name+'.json')).write_text(
                json.dumps(obj, ensure_ascii=False, separators=(',', ':'))+'\n', encoding='utf-8')
        for item in stage.iterdir():
            item.replace(output / item.name)
    print('Canadian participation checked', today, data['canada'], 'projects,',
          len(releases), 'programme releases,', stamp['additional'], 'additional records')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--bulk-dir', type=Path, help='Local archive directory with all programme ZIPs')
    refresh(files=parser.parse_args().bulk_dir)
