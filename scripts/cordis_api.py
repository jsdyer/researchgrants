"""One explicit CORDIS DET export. Never log responses, request URLs or private task IDs."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
import time
from urllib.error import HTTPError
from urllib.parse import quote, unquote_plus, urlencode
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
    except (json.JSONDecodeError, UnicodeError):
        raise Unavailable(f'{endpoint} did not return JSON') from None
    except HTTPError as exc:
        raise Unavailable(f'{endpoint} HTTP {exc.code}') from None
    if body.get('status') is not True:
        # Categorise the response without printing any part of it.
        message = str(body.get('payload', '')).lower()
        labels = ('parameter', 'syntax', 'invalid query', 'format', 'key', 'limit',
                  'no result', 'no record', 'too many', 'maximum', 'permission',
                  'available', 'progress', 'search', 'query', 'internal', 'error')
        label = next((word for word in labels if word in message), 'unknown')
        raise Unavailable(f'{endpoint} rejected request ({label})')
    payload = body.get('payload')
    if not isinstance(payload, dict):
        raise Unavailable(f'{endpoint} returned an unexpected payload')
    return payload


def matching(job):
    return isinstance(job, dict) and unquote_plus(str(job.get('query', ''))).strip() == QUERY


def task_id(job):
    if not isinstance(job, dict):
        return None
    return job.get('taskID') or job.get('taskId') or job.get('taskid')


def completed(job):
    records = str(job.get('numberOfRecords', '')).strip()
    processed = str(job.get('numberOfProcessedRecords', '')).strip()
    if not (records.isdigit() and int(records) > 0 and job.get('destinationFileUri')):
        return None
    if records == processed or str(job.get('progress', '')).lower() in ('finished','completed','100%'):
        return int(records)


def capture(call=request, sleep=time.sleep):
    jobs = call('listExtractions')['result']
    if not isinstance(jobs, list):
        raise Unavailable('Unexpected queue')
    print('CORDIS authenticated', flush=True)
    existing = next((job for job in jobs if matching(job)), None)
    if existing:
        if completed(existing):
            return completed(existing)
        task = task_id(existing)
    elif jobs:
        raise Unavailable('Account queue occupied. No new export requested')
    else:
        print('Queue idle. Requesting Canada-linked projects', flush=True)
        submission = call('getExtraction', query=QUERY, outputFormat='xml', archived='false')
        task = task_id(submission)
        if not task:
            sleep(10)
            fresh = call('listExtractions')['result']
            task = next((task_id(j) for j in fresh if matching(j)), None)
        print('One Canada-linked export requested', flush=True)
    if not str(task).isdigit():
        raise Unavailable('Missing export identifier')
    for _ in range(15):
        sleep(10)
        meta = call('getExtractionStatus', taskId=task)
        if str(task_id(meta)) != str(task) or not matching(meta):
            raise Unavailable('Unmatched export')
        if completed(meta):
            return completed(meta)
        if meta.get('destinationFileUri'):
            raise Unavailable('Export available without a verified record count')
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
    except Exception as exc:
        sys.exit(f'CORDIS connection or format error ({type(exc).__name__}). Previous capture retained.')
