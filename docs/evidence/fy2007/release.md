# What the FY2007 pieces add to a release

The first pull request of piece 5 publishes nothing (`docs/plans/fy2007.md`, "The pull requests").
This is what `datadesk release 2026.12.28` without `--publish` plans at it, on top of release
`2026.12.27`, in a run of December 27, 2026. The pull request that publishes replaces this file.

| Dataset | Edition | Rows added |
|---|---|---|
| `qcmr_obligations` | `qcmr:2006-12-31:none` | 918 |

- **It changes and removes no row, and changes no key and no entity.** The sha of the diff is
  `d20f538bdeaf2df82d6313efe7d99017455ad5f36673ac1e43d3d03cad712c5b`. The four other datasets keep
  the bytes of their files.
- **The 918 rows are 102 rows of Table O-2 with nine columns each.** Each has the reading `direct`
  and the proof `ocr_arithmetic`. The gate has no finding, so no cell of the table needs a record.
- **One note changes.** The note of `qcmr_obligations` on the held edition of FY2008 Q1 takes the
  text that decision 59 gave it, which no release holds yet.
- **The other 15 gates of FY2007 stop**, and the plan names each as `blocked`. Those of the cash
  tables and Table O-3 of 2006 and of Table O-2 of September 30, 2006 wait for the panel. Table P-1
  of 2006 has no era, and the two reports of 2007 declare no table page.
- **The registry gains two entities**, `phl_dept_civic_center` and
  `phl_dept_tax_reform_commission`. Table O-2 of December 31, 2006 prints the first alone.
