"""One explicit CORDIS DET export. Never log responses, request URLs or private task IDs."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
import time
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from urllib.request import HTTPRedirectHandler, build_opener

QUERY = 'contenttype=project AND relatedRegion/region/euCode=CA'
DIRECTORY = Path(__file__).resolve().parents[1] / 'web' / 'cordis'
BASE = 'https://cordis.europa.eu/api/dataextractions/'


class DirectOnly(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class Unavailable(Exception):
    """Only explicitly approved diagnostic labels may leave the process."""


def request(endpoint, **params):
    try:
        query = urlencode(dict(params, key=os.environ['CORDIS_API_KEY'].strip()), quote_via=quote)
        with build_opener(DirectOnly()).open(BASE + endpoint + '?' + query, timeout=40) as res:
            body = json.loads(res.read(1000000))
    except HTTPError as exc:
        raise Unavailable(f'{endpoint} HTTP {exc.code}') from None
    if body.get('status') is not True:
        # Categorise the response without printing any part of it.
        message = str(body.get('payload', {}).get('error', '')).lower()
        labels = ('parameter', 'syntax', 'invalid query', 'format', 'key', 'limit',
                  'no result', 'no record', 'too many', 'maximum', 'permission',
                  'available', 'progress', 'search', 'query', 'internal', 'error')
        label = next((word for word in labels if word in message), 'unknown')
        raise Unavailable(f'{endpoint} rejected request ({label})')
    return body['payload']


def capture(call=request, sleep=time.sleep):
    jobs = call('listExtractions')['result']
    if not isinstance(jobs, list):
        raise Unavailable('Unexpected queue')
    print('CORDIS authenticated', flush=True)
    existing = next((job for job in jobs if job.get('query') == QUERY), None)
    if existing:
        task = existing['taskID']
    elif jobs:
        raise Unavailable('Account queue occupied. No new export requested')
    else:
        task = call('getExtraction', query=QUERY, outputFormat='xml')['taskID']
        print('One Canada-linked export requested', flush=True)
    if not str(task).isdigit():
        raise Unavailable('Missing export identifier')
    for _ in range(15):
        sleep(10)
        meta = call('getExtractionStatus', taskId=task)
        if str(meta['taskID']) != str(task) or meta['query'] != QUERY:
            raise Unavailable('Unmatched export')
        records = str(meta.get('numberOfRecords', ''))
        processed = str(meta.get('numberOfProcessedRecords', ''))
        if records.isdigit() and int(records) > 0 and records == processed and meta.get('destinationFileUri'):
            return int(records)
    raise Unavailable('No complete count available yet')


def main():
    if not os.environ.get('CORDIS_API_KEY', '').strip():
        raise Unavailable('Missing CORDIS_API_KEY')
    path = DIRECTORY / 'canada.json'
    today = datetime.now(timezone.utc).date().isoformat()
    previous = json.loads(path.read_text()) if path.exists() else {}
    if previous.get('checked') == today:
        print('Count already checked today')
        return
    count = capture()
    DIRECTORY.mkdir(exist_ok=True)
    path.write_text(json.dumps({'checked': today, 'count': count, 'query': QUERY}) + '\n')
    print(f'Complete export of {count} Canada-linked projects')


if __name__ == '__main__':
    try:
        main()
    except Unavailable as exc:
        sys.exit(str(exc))
    except Exception:
        sys.exit('CORDIS connection or format error. Previous capture retained.')
