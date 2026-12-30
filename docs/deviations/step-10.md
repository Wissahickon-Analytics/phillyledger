# Step 10: deviations from the design

What step 10 changed in `docs/design.md`, and why. The design holds each rule as it now stands,
so read this file only to learn why the design says what it says. Each entry: what changed,
why, the run that shows it, and the design section updated. Fact numbers refer to
`docs/plans/step-10.md`, and tests are in `packages/datadesk/tests/` unless a path says otherwise.

- **The catalog names a copy that no address serves** (December 30, 2026, S10-B). The City's address of
  the wage report of June 2024 now serves June 2026 (WAGE-Q10), and no record says where the old
  repo's copy came from. `[[source.held]]` gives its month, its sha256, the City's title and stamp,
  and what is known. No record that was there can say this: a `Capture` needs an address
  of the bytes and a `Mistitled` a listed one. The request asks for `sha256:<sha>`, the saved folder
  answers with its file of that sha, and page 1 must still print the month. The new refusal
  `held_sha_differs` refuses other bytes, whatever answers. The index line says `manual` and holds no
  URL. `test_held_bytes_of_another_sha_are_refused_whatever_their_page_prints` in
  `core/test_fetch.py`. Design sections 2.2, 3.2, 4.2, 6.3 and 11.4.
- **A source may name each of its pages** (December 30, 2026, S10-B). The slugs of the wage pages and
  of the realty transfer pages each have an odd one (WAGE-Q01, RTT-Q01), and realty transfer has no
  page of 2026, so `YEAR_MARK` cannot give them. `other_listing_urls` lists the later pages, oldest
  first. The order matters: a reused address stands on two pages with one stamp and one place, and the
  link read last wins, so the index line gets the newer report's title.
  `test_the_five_tax_sources_read_the_29_listing_pages` and
  `test_each_reused_wage_address_is_asked_for_as_the_newer_of_the_two_reports_it_names` in
  `tests/test_catalog_data.py`. Design section 3.2.
- **A tax title that names no period is skipped with a warning** (December 30, 2026, S10-B).
  `SkipReason` gets `names_no_period`, for the five series. `not_a_month_of_its_page` speaks of a page
  of one fiscal year, and `unrelated` would drop a renamed report with no word. All 185 titles name a
  period, so no saved page gives the warning. `core/test_titles.py`. Design sections 3.2 and 11.4.
- **The key of a report of whole years is its newest year** (December 30, 2026, S10-B). The design keyed
  a BIRT edition by its coverage of tax years. The plan keys BIRT, sales and residency by the newest
  year, which page 1 prints. `test_confirm_period_returns_the_period_that_a_tax_page_prints` in
  `core/test_fetch.py`. Design sections 2.2 and 6.3.
- **The period of the December 2023 scan is not confirmed by a reader** (December 30, 2026, S10-B). The
  evidence table said that the period reader runs on its OCR text (WAGE-Q15). The file goes to OCR
  whole, so the fetch indexes it with no printed period, as it does the QCMR's scans. Its record says
  what page 1 prints, read from the drawn page.
  `test_the_scanned_wage_report_needs_the_record_that_gives_it_to_ocr` in `core/test_fetch.py`. Design
  section 6.3.
