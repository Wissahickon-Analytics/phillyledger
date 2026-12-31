from pathlib import Path

# The page's picture and its four rows, as the City's page of the wage reports of 2024 served them
# on December 30, 2026.
WAGE_2024 = Path(__file__).with_name("wage_2024_page.html").read_text()
