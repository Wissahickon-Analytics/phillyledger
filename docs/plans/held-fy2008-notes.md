# Step 8: the notes on the held FY2008 editions

Two of the catalog notes that `manifest.json` publishes on the held FY2008 editions say more than
the checks show (follow-ups 11 and 12 of pull request 116). This pull request rewords the notes
of `qcmr_cash` and `qcmr_personal_services` and keeps each place that quotes or pins their words
in step. The note of `qcmr_obligations` stays. It runs on the light track: no value, label,
period, key or check changes, and neither does the kit's shape or the release protocol.
`docs/deviations/step-08.md` records the change.

| # | Clause | Proof |
| --- | --- | --- |
| 1 | The catalog holds the new words of the two notes. | `test_cash_withholds_the_under_over_column_of_fy2010_q4` in `tests/test_catalog_data.py`, with `CASH_HELD` set to the new words, and clause 2 for both. |
| 2 | The canary's manifest carries the new words. | `test_the_canary_runs_from_bytes_to_a_release` against `tests/golden/canary_manifest.json`, rebuilt with the command of `docs/progress.md`. |
| 3 | The release plan still requires a note that names each held edition. | `test_every_edition_of_the_fixtures_releases_but_the_four_held_gates`, and with the held reports `test_every_edition_of_every_dataset_releases`, in `tests/test_qcmr_release_plan.py`. |

One pull request on `step-08/l-held-notes`, with base `main` at `128d6ff` and no stack. It touches
`packages/datadesk/src/datadesk/data/catalog.toml`, `tests/test_catalog_data.py`,
`tests/golden/canary_manifest.json`, `docs/deviations/step-08.md` and this file.
