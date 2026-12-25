# Research Grants

Trace Canadian research funding by project, researcher and university. Compare fiscal payments and open NSERC award summaries or SSHRC and CIHR source files. Search Horizon Europe projects and Canadian participation in EU research programmes. [Open Research Grants](https://coolcode.ca/researchgrants/) · [Saved results](https://coolcode.ca/researchgrants/results/)

<!-- coolcode:guide -->
Compare four Dalhousie engineering projects. Select a year to read the NSERC award summary or see who else worked on the project. Jason Gu’s training grant appears under two versions of his name. The application number connects four annual amounts of $300,000.
For any result, open Funding by year to combine saved rows with the same agency and file number across locations. Totals cover the available fiscal years only. Select a recipient to search the same name locally. A name can refer to several people.
Under EU research projects, select Horizon Europe, try “ocean”, choose Canadian partners and select a start year on the chart. Compare two projects, then open either title to check its CORDIS record. Choose Canada across EU programmes for older projects. Select Horizon 2020, open Top partners for Canada and choose a country to see shared projects. Both EU collections refresh monthly. Open Which programmes and dates are included? to check each release. EU amounts are the maximum for each entire project, while Canadian fiscal records show reported payments.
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

## EU research projects

[Horizon Europe](https://coolcode.ca/researchgrants/?view=europe) · [Canada across EU programmes](https://coolcode.ca/researchgrants/?view=europe&eu=canada)

Each month the Pages workflow checks nine [European Commission programme files](https://cordis.europa.eu/projects/en). The [Horizon Europe release (CSV ZIP)](https://cordis.europa.eu/data/cordis-HORIZONprojects-csv.zip) supplies worldwide results. For Canadian teams, the same job joins that release with [Horizon 2020](https://cordis.europa.eu/data/cordis-h2020projects-csv.zip) and Framework Programmes 1–7. The [release register](https://coolcode.ca/researchgrants/cordis/canada-status.json) gives every URL, date and Canadian project count. The check date is when the job read all the files. A release date comes from project.csv inside the publisher’s ZIP and can stay unchanged for a completed programme.

The original [CORDIS Canada search](https://cordis.europa.eu/search?q=contenttype%3Dproject%20AND%20relatedRegion%2Fregion%2FeuCode%3DCA) on December 12, 2026 covered 22 additional Horizon Europe projects and four historical IC or IC-COST projects outside the nine files. We retain these records, use the newer details if a project appears twice and accept later official releases automatically. The Canadian index lists the remaining additional IDs in `additional`. Do not add the two collections together because both include Horizon Europe.

Open the country chart to see where participating organizations are based. Pick a country to see its partners. Select a bar again to remove the partner filter. The chart counts each project once per country, excluding the selected home country. One multinational project can appear in many bars. The ranking follows the selected topic, programme, home country and project start year. It keeps all partners available even after selecting a second country. The Canadian collection always uses Canada as the home country. Programme totals on the dropdown refer to the entire collection.

The index joins project.csv id to organization.csv projectID and euroSciVoc.csv projectID. Each original project appears once per collection. The country selector matches any coded team member, including coordinators, associated partners and third parties. In the December 12, 2026 export, 1,264 of 1,265 project IDs had an organization coded CA. One result with no CA code was omitted. The chart counts distinct matches by startDate. Select a bar to inspect the rows. Start dates can be future plans. Unknown values stay separate. Funding is ecMaxContribution, in nominal euros for the whole project. No individual award, disbursement or partner share can be inferred. European searches and comparisons run in this tab. The address bar identifies the selected collection and can retain earlier Canadian search terms. Only choosing an external link takes the visitor to CORDIS. Credit to the European Commission, CORDIS. CoolCode selected, reformatted and joined the records. [Reuse terms](https://cordis.europa.eu/about/legal/en).

## Expand or customize

To add another project to the Dalhousie comparison, append a unique `slug`, `name`, `topic`, NSERC `file`, original short `summary` and `records` mapping to `projects` in `web/config.json`. Check each fiscal year against the NSERC detail page before adding its numeric page ID. Run `python3 scripts/check_award_links.py` to verify all mapped IDs against the live records, or add `--saved DIRECTORY` for copies named `NUMBER.html`. Check the descriptions and team notes by hand. For years without a reviewed ID the builder generates a labelled agency search. Keep the comparison introduction and any editorial connections current. Register the new path in `tool.json` and the hub after deployment. The builder regenerates the chart totals, sitemap and small cross-location file index from the checked-in edition. It makes no live requests.

The partner chart shows the first five countries and a button for the full ranking. Adjust `rankPreview` in `web/europe.mjs` to change the preview length. Countries and programme options are calculated from each file.

Edit `web/config.json` to set the default group, add a saved search to `pages`, or update a source under `inputs`. Search accepts terms beyond the examples. A saved search must match a real record before publication. The source adapter in `scripts/refresh.py` defines units and reporting periods. The optional `COOLCODE_SOURCE_CACHE` directory can contain previously downloaded original inputs under the filenames used by the adapter.

## Refresh and publish

Use Python 3.12 and Node 22 or later. Run from the repository root.

```sh
python3 -m pip install -r scripts/refresh-requirements.txt
python3 scripts/refresh.py
python3 scripts/cordis.py
node --test tests/*.test.mjs
python3 -m unittest discover -s tests -v
python3 scripts/build.py
python3 -m http.server 8000 --directory dist
```

Install `tests/browser-requirements.txt` and Playwright Chromium to run `python3 tests/browser_smoke.py`. Set `CHROMIUM_PATH` to use an installed Chromium. Enable GitHub Pages with **GitHub Actions** as the publishing source. The Pages workflow builds the checked-in capture on pushes to main. Scheduled and manual runs fetch the sources, validate the records, test the site, save the good capture and publish it. The refresh schedule is `41 9 4 * *` UTC. A failed fetch or validation stops publication. The ordinary monthly refresh uses public sources and requires no API key.

The default monthly and manual runs call `python3 scripts/cordis.py` to rebuild both EU collections. No spreadsheet, account export or private URL is needed. The script reads the last checked-in `web/cordis/canada.json` to retain supplemental records from the original search. To replay a download offline, use `python3 scripts/cordis.py --bulk-dir DIRECTORY` with HORIZON.zip, h2020.zip and fp1.zip through fp7.zip. Add new programmes to `SOURCES` with their official file stem and a minimum number of rows. Validate the programme code, counts and source links before publication. Incomplete downloads, older editions and unexpectedly large losses fail the run before publication. Earlier captures remain in Git history.

The optional `cordis_check` manual input uses `CORDIS_API_KEY` with [CORDIS DET](https://cordis.europa.eu/about/dataextractions-api) listExtractions to check account access and compare the original export count. It never starts or cancels an extraction. No scheduled job or visitor search requests an email or uses a signed download link.

## Browser download size

Location files are compressed separately. An ordinary search still opens only the requested location. The all-locations option loads the complete set on demand. The complete public JSON keeps its address and is the fallback when streaming decompression or the smaller copy is unavailable. No new service is needed.

Run `python3 scripts/build.py` to regenerate the browser copies. The build compares gzip sizes and warns if an optimized file exceeds 3,200,000 bytes. This is a project performance target. After building, run `node tests/check-downloads.mjs` to compare every decoded field with the original and exercise fallback responses.
