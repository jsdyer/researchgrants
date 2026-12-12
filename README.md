# Research Grants

Trace Canadian research funding by project, researcher and university. Compare fiscal payments and open NSERC award summaries or SSHRC and CIHR source files. [Open Research Grants](https://coolcode.ca/researchgrants/) · [Saved results](https://coolcode.ca/researchgrants/results/)

<!-- coolcode:guide -->
Compare four Dalhousie engineering projects. Select a year to read the NSERC award summary or see who else worked on the project. Jason Gu’s training grant appears under two versions of his name. The application number connects four annual amounts of $300,000.
For any result, open Funding by year to combine saved rows with the same agency and file number across locations. Totals cover the available fiscal years only. Select a recipient to search the same name locally. A name can refer to several people.
<!-- /coolcode:guide -->

## Data and interpretation

The [Dalhousie engineering comparison](https://coolcode.ca/researchgrants/results/dalhousie-engineering/) links four project guides. On December 4, 2026 the 14 NSERC detail records were checked against the agency, application ID, recipient, institution, amount and fiscal year. The project descriptions paraphrase proposed work. A co-researcher listing describes the team and does not allocate a share of the grant.

Every other NSERC row links to an agency search using the application number or a title fragment if unavailable. Check the matching title, year and recipient before relying on a result. SSHRC and CIHR rows link to their annual source files. Opening an external search sends the displayed identifier or title to NSERC. Local searches and filters stay in the browser and its address bar. Shared links can include the search terms.

Select a title to open its guide or file search. Use `file:RGPIN-2020-03960` for an exact file number in the selected location or `name:Cada, Michael` for a matching recipient spelling. The amount chart combines all retained rows for the agency and file, including split payments and institution changes. It ignores the current filters and keeps negative adjustments. Fiscal years without rows are omitted. Records missing usable identifiers stay separate. Never interpret fiscal amounts as a professor’s salary or assume the files cover the entire award.

Official fiscal payment records published by NSERC, SSHRC and CIHR. Each result identifies the edition. Published landing pages contain actual rows and summaries in HTML. The browser downloads the selected group and filters it locally. Choosing an official source link opens the provider website.

- [NSERC award and expenditure files](https://open.canada.ca/data/en/dataset/c1b0f627-8c29-427c-ab73-33968ad9176e)
- [NSERC awards database](https://nserc-crsng.canada.ca/en/awards-database)

- [SSHRC fiscal payments](https://open.canada.ca/data/en/dataset/b4e2b302-9bc6-4b33-b880-6496f8cef0f1)
- [CIHR annual investments](https://open.canada.ca/data/en/dataset/49edb1d7-5cb4-4fa7-897c-515d1aad5da3)

The refresh reads each complete annual payment source once. SSHRC uses the payment row’s fiscal year and excludes earlier-year batch records carried in a newer file. SSHRC split payments sharing a file number and CIHR changes of administering institution are retained. The CIHR import reads only the grant and award rows and joins the paid institution code to one location. It excludes partner and investigator tables, cumulative quarterly files and lifetime award totals. Saved summaries group fiscal dollars by agency and fiscal period.

## Expand or customize

To add another project to the Dalhousie comparison, append a unique `slug`, `name`, `topic`, NSERC `file`, original short `summary` and `records` mapping to `projects` in `web/config.json`. Check each fiscal year against the NSERC detail page before adding its numeric page ID. Run `python3 scripts/check_award_links.py` to verify all mapped IDs against the live records, or add `--saved DIRECTORY` for copies named `NUMBER.html`. Check the descriptions and team notes by hand. For years without a reviewed ID the builder generates a labelled agency search. Keep the comparison introduction and any editorial connections current. Register the new path in `tool.json` and the hub after deployment. The builder regenerates the chart totals, sitemap and small cross-location file index from the checked-in edition. It makes no live requests.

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

To check the number of Canada-linked projects across programmes, manually run the Pages workflow with `cordis_count` selected on main. This separate action uses the repository secret `CORDIS_API_KEY` for the [CORDIS Data Extraction Tool](https://cordis.europa.eu/about/dataextractions-api). It requests one non-archived XML export of projects with a Canadian participant when the queue is empty. CORDIS can send an automatic completion email. The collector reuses a matching task, skips a same-day repeat after success and never cancels or deletes tasks. Only the public query, check date and verified completed count are retained. No API responses, download URLs, task IDs or credentials belong in the published capture.
