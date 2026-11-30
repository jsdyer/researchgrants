# Research Grants

Find NSERC research award expenditure records by title, institution, researcher, program and fiscal year. [Open Research Grants](https://coolcode.ca/researchgrants/) · [Saved results](https://coolcode.ca/researchgrants/results/)

<!-- coolcode:guide -->
The dollar amount is the expenditure recorded for that fiscal year in Canadian dollars. An application can have more than one expenditure, and its competition can predate the fiscal year. The geography is the institution’s location. This edition covers NSERC.
<!-- /coolcode:guide -->

## Data and interpretation

NSERC fiscal-year awards expenditure files on the Open Government Portal. Each result identifies the edition. Published landing pages contain actual rows and summaries in HTML. The browser downloads the selected group and filters it locally. No search terms are sent to providers. Choosing an official source link opens the provider website.

- [NSERC award and expenditure files](https://open.canada.ca/data/en/dataset/c1b0f627-8c29-427c-ab73-33968ad9176e)
- [NSERC awards database](https://nserc-crsng.canada.ca/en/awards-database)

## Expand or customize

Edit `web/config.json` to set the default group, add a saved search to `pages`, or update a source under `inputs`. Search accepts terms beyond the examples. A saved search must match a real record before publication. The source adapter in `scripts/refresh.py` defines units and reporting periods. The optional `COOLCODE_SOURCE_CACHE` directory can contain previously downloaded original inputs under the filenames used by the adapter.

## Refresh and publish

Use Python 3.12 and Node 22 or later. Run from the repository root.

```sh
python3 scripts/refresh.py
node --test tests/*.test.mjs
python3 -m unittest discover -s tests -v
python3 scripts/build.py
python3 -m http.server 8000 --directory dist
```

Install `tests/browser-requirements.txt` and Playwright Chromium to run `python3 tests/browser_smoke.py`. Set `CHROMIUM_PATH` to use an installed Chromium. Enable GitHub Pages with **GitHub Actions** as the publishing source. The Pages workflow builds the checked-in capture on pushes to main. Scheduled and manual runs fetch the sources, validate the records, test the site, save the good capture and publish it. The refresh schedule is `41 9 4 * *` UTC. A failed fetch or validation stops publication. No API key is required.
