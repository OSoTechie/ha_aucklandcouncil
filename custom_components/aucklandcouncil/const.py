"""Constants for the Auckland Council integration."""

import re
from urllib.parse import urlsplit

DOMAIN = "aucklandcouncil"
DEFAULT_NAME = "Auckland Council"
FALLBACK_SCAN_INTERVAL = 86400  # 24 hours — used until first successful fetch
DEFAULT_COLLECTION_TIME = "07:00"
STORAGE_KEY = "aucklandcouncil_collection_data"
STORAGE_VERSION = 1

# Configuration keys
CONF_PROPERTY_ID = "property_id"
CONF_COLLECTION_TIME = "collection_time"
CONF_SOCKS5_URL = "socks5_url"
CONF_SOCKS5_USERNAME = "socks5_username"
CONF_SOCKS5_PASSWORD = "socks5_password"


def parse_socks5_url(url: str) -> tuple[str, int]:
    """Parse a SOCKS5 proxy URL without embedded credentials."""
    try:
        proxy = urlsplit(url)
        hostname = proxy.hostname
        port = proxy.port
        if (
            proxy.scheme != "socks5"
            or not hostname
            or not port
            or proxy.username is not None
            or proxy.password is not None
            or proxy.path
            or proxy.query
            or proxy.fragment
            or any(char.isspace() for char in url)
        ):
            raise ValueError("Invalid SOCKS5 proxy URL")
    except ValueError as err:
        raise ValueError("Invalid SOCKS5 proxy URL") from err
    return hostname, port


# Property ID validation
PROPERTY_ID_MIN_LENGTH = 5
PROPERTY_ID_MAX_LENGTH = 15
_PROPERTY_ID_PATTERN = re.compile(
    r"^\d{" + str(PROPERTY_ID_MIN_LENGTH) + "," + str(PROPERTY_ID_MAX_LENGTH) + "}$"
)


def validate_property_id(property_id: str) -> bool:
    """Return True if property_id is a numeric string between 5 and 15 digits."""
    return bool(_PROPERTY_ID_PATTERN.match(property_id))


# Base URL for Auckland Council collection data
BASE_URL = "https://www.aucklandcouncil.govt.nz/en/rubbish-recycling/rubbish-recycling-collections/rubbish-recycling-collection-days/{}.html"

# HTTP request headers — Auckland Council's Fastly WAF expects browser-style fetch headers.
REQUEST_HEADERS = {
    "Accept": "*/*",
    "Accept-Language": "en-NZ,en;q=0.9",
    "Sec-CH-UA": '"Google Chrome";v="159", "Not/A)Brand";v="8", "Chromium";v="159"',
    "Sec-CH-UA-Mobile": "?0",
    "Sec-CH-UA-Platform": '"Windows"',
    "Sec-Fetch-Dest": "empty",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Site": "same-origin",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36",
}

# Collection types
COLLECTION_TYPES = {
    "rubbish": "Rubbish",
    "food_scraps": "Food Scraps",
    "recycling": "Recycling",
}

# Regex patterns for extracting collection dates from HTML
COLLECTION_PATTERNS = {
    "rubbish": r"Rubbish:\s*<b[^>]*>((?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),?\s*\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)[^<]*)</b>",
    "food_scraps": r"Food scraps:\s*<b[^>]*>((?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),?\s*\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)[^<]*)</b>",
    "recycling": r"Recycling:\s*<b[^>]*>((?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),?\s*\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)[^<]*)</b>",
}
