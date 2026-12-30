from pathlib import Path

# Two rows as the City's listing pages of the School District's monthly collections served them in
# December 2026: October 2026 on the page of FY2027, and June 2016 on the page of FY2016.
OCTOBER_2026 = Path(__file__).with_name("collections_october_2026_row.html").read_text()
JUNE_2016 = Path(__file__).with_name("collections_june_2016_row.html").read_text()
MEDIA = "https://www.phila.gov/media"
OCTOBER_2026_URL = (
    f"{MEDIA}/20261214095947/School-District-revenue-collections-report-October-2026.pdf"
)
JUNE_2016_URL = f"{MEDIA}/20170106140350/SchoolComparative_201606Final.pdf"
# The FY2015 and the FY2016 page both list this file under one title, and it prints December 2014.
DECEMBER_2014_URL = (
    f"{MEDIA}/20151216101254/School-District-Monthly-Revenue-Collections-FY-2015-December.pdf"
)
DECEMBER_2015_TITLE = "December 2015 School District revenue collections"


def row(url: str, title: str) -> str:
    return OCTOBER_2026.replace(OCTOBER_2026_URL, url).replace(
        "October 2026 School monthly revenue collections", title
    )


def page(*rows: str) -> str:
    return (
        f'<html><head><meta property="og:image" content="{MEDIA}/20190101000000/city.png"></head>'
        f"<body><h1>City of Philadelphia</h1><table>{''.join(rows)}</table></body></html>"
    )
