"""Validate only public Tableau view URLs; never accept arbitrary iframe destinations."""

from urllib.parse import urlparse


def tableau_url(value):
    parsed = urlparse(value)
    if (
        parsed.scheme != "https"
        or parsed.hostname != "public.tableau.com"
        or parsed.username
        or parsed.password
        or parsed.port
        or not parsed.path.startswith("/views/")
        or len(parsed.path.split("/")) < 4
    ):
        raise ValueError("Use https://public.tableau.com/views/WORKBOOK/VIEW.")
    return f"https://public.tableau.com{parsed.path}?:showVizHome=no&:embed=true"
