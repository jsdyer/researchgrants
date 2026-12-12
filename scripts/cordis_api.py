"""Read-only CORDIS export verification. Never log response data or private URLs."""
import json
import os
from pathlib import Path
import sys
from urllib.parse import unquote_plus, urlencode
from urllib.request import HTTPRedirectHandler, build_opener

QUERY = 'contenttype=project AND relatedRegion/region/euCode=CA'
DATA = Path(__file__).resolve().parents[1] / 'web' / 'cordis' / 'canada.json'
LIST = 'https://cordis.europa.eu/api/dataextractions/listExtractions'


class DirectOnly(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def verify(body, expected):
    if body.get('status') is not True:
        raise ValueError('Invalid CORDIS response')
    jobs = body['payload']['result']
    if isinstance(jobs, dict):
        jobs = jobs.values()
    for job in jobs:
        if not isinstance(job, dict) or unquote_plus(str(job.get('query', ''))).strip() != QUERY:
            continue
        actual = str(job.get('numberOfRecords', '')).strip()
        if not actual.isdigit() or not job.get('destinationFileUri'):
            continue
        return 'match' if int(actual) == expected else 'different'
    return 'unavailable'


def main():
    key = os.environ.get('CORDIS_API_KEY', '').strip()
    if not key:
        sys.exit('Missing CORDIS_API_KEY')
    expected = json.loads(DATA.read_text())['baseline']['exported']
    # Only list jobs. Creating an extraction can trigger email even on a failed API response.
    with build_opener(DirectOnly()).open(LIST + '?' + urlencode(dict(key=key)), timeout=40) as res:
        outcome = verify(json.loads(res.read(1000000)), expected)
    print('CORDIS authenticated. Read-only check.')
    if outcome == 'different':
        sys.exit('This extraction differs from the original export count. Monthly files are separate.')
    if outcome == 'match':
        print('The available export count agrees with the original Canada export.')
    else:
        print('No comparable completed count available. Archived selection unchanged.')


if __name__ == '__main__':
    try:
        main()
    except Exception:
        sys.exit('CORDIS did not return a valid export list. Archived selection unchanged.')
