from app.http import fetch_html
from app.config import FXSTREET_URL


def collect_fxstreet_html() -> str:
    return fetch_html(FXSTREET_URL)
