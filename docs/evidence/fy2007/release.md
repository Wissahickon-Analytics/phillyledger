# What the FY2007 pieces add to a release

Piece 5 releases the tables of the two reports of 2006 (`docs/plans/fy2007.md`, "The release"). This
is what `datadesk release 2026.12.28` without `--publish` plans on top of release `2026.12.27`, in a
run of December 28, 2026.

| Dataset | Edition | Rows added |
|---|---|---|
| `qcmr_cash` | `qcmr:2006-09-30:none` | 683 |
| `qcmr_cash` | `qcmr:2006-12-31:none` | 683 |
| `qcmr_obligations` | `qcmr:2006-09-30:none` | 918 |
| `qcmr_obligations` | `qcmr:2006-12-31:none` | 918 |
| `qcmr_personal_services` | `qcmr:2006-09-30:none` | 2,574 |
| `qcmr_personal_services` | `qcmr:2006-12-31:none` | 2,574 |

- **It adds 8,350 rows. It changes and removes no row, and changes no key and no entity.** The sha
  of the diff is `c946e9e85577197cc608537acfb9be82a6451f5cd16fc656130a1f050e9924de`. No field of the
  337,765 rows of the release before changes, `is_canonical` among them. The files of the two other
  datasets keep their bytes.
- **The panel graded 611 of the added rows**: 141 `panel_proven`, 403 `panel_agreed` and 67
  `panel_uncertain`, all 67 of them cash. The other 7,739 have the reading `direct`.
  Decision 67 later moved 13 of the 67 to `panel_agreed`: `regraded.tsv` beside this page lists them,
  and `docs/evidence/panel/batch_4.md` has the counts by edition after it.
- **The registry gains two entities**, `phl_dept_civic_center` and `phl_dept_tax_reform_commission`.
  Tables O-2 and O-3 of both reports print the first, and Table O-3 of both the second.
- **The notes change.** Each of the four datasets names the FY2007 editions that it leaves out, with
  the reason. Tables O-2 and O-3 name the sums of the two reports that fail, with their residuals.
  Cash, O-2 and O-3 count the new rows of each grade and the new blank rows. The note of O-2 on the
  held edition of FY2008 Q1 takes the text that decision 59 gave it.
- **The ten other gates of FY2007 stop**, and the plan names each as `blocked`: Table P-1 of the two
  reports of 2006, which has no era, and the four datasets of the two reports of 2007, which declared
  no page on that day.
