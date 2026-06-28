from app.http import fetch_html
from app.config import INVESTING_URL


def collect_investing_html() -> str:
    return fetch_html(INVESTING_URL)
