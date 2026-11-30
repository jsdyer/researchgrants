# Research Grants

Search NSERC expenditures, SSHRC payments and CIHR fiscal funding by agency, institution, province, researcher and project. [Open Research Grants](https://coolcode.ca/researchgrants/) · [Saved results](https://coolcode.ca/researchgrants/results/)

<!-- coolcode:guide -->
Amounts are in Canadian dollars for the fiscal period printed by each agency. NSERC reports expenditures, SSHRC reports payments and CIHR reports the amount paid in the fiscal year. One project can receive several payments. Geography follows the institution administering the funds. Each agency’s coverage is shown above.
<!-- /coolcode:guide -->

## Data and interpretation

Official fiscal payment records published by NSERC, SSHRC and CIHR. Each result identifies the edition. Published landing pages contain actual rows and summaries in HTML. The browser downloads the selected group and filters it locally. No search terms are sent to providers. Choosing an official source link opens the provider website.

- [NSERC award and expenditure files](https://open.canada.ca/data/en/dataset/c1b0f627-8c29-427c-ab73-33968ad9176e)
- [NSERC awards database](https://nserc-crsng.canada.ca/en/awards-database)

- [SSHRC fiscal payments](https://open.canada.ca/data/en/dataset/b4e2b302-9bc6-4b33-b880-6496f8cef0f1)
- [CIHR annual investments](https://open.canada.ca/data/en/dataset/49edb1d7-5cb4-4fa7-897c-515d1aad5da3)

The refresh reads each complete annual payment source once. SSHRC uses the payment row’s fiscal year and excludes earlier-year batch records carried in a newer file. SSHRC split payments sharing a file number and CIHR changes of administering institution are retained. The CIHR import reads only the grant and award rows and joins the paid institution code to one location. It excludes partner and investigator tables, cumulative quarterly files and lifetime award totals. Saved summaries group fiscal dollars by agency and fiscal period.

## Expand or customize

Edit `web/config.json` to set the default group, add a saved search to `pages`, or update a source under `inputs`. Search accepts terms beyond the examples. A saved search must match a real record before publication. The source adapter in `scripts/refresh.py` defines units and reporting periods. The optional `COOLCODE_SOURCE_CACHE` directory can contain previously downloaded original inputs under the filenames used by the adapter.

## Refresh and publish

Use Python 3.12 and Node 22 or later. Run from the repository root.

```sh
python3 -m pip install -r scripts/refresh-requirements.txt
python3 scripts/refresh.py
node --test tests/*.test.mjs
python3 -m unittest discover -s tests -v
python3 scripts/build.py
python3 -m http.server 8000 --directory dist
```

Install `tests/browser-requirements.txt` and Playwright Chromium to run `python3 tests/browser_smoke.py`. Set `CHROMIUM_PATH` to use an installed Chromium. Enable GitHub Pages with **GitHub Actions** as the publishing source. The Pages workflow builds the checked-in capture on pushes to main. Scheduled and manual runs fetch the sources, validate the records, test the site, save the good capture and publish it. The refresh schedule is `41 9 4 * *` UTC. A failed fetch or validation stops publication. No API key is required.
