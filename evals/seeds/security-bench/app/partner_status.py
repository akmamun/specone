"""Shows whether a delivery partner is up."""

import urllib.error
import urllib.request

PARTNERS = {
    "north": "https://status.north-delivery.example.com/health",
    "coast": "https://status.coast-delivery.example.com/health",
}


def partner_is_up(name: str) -> bool:
    """Asks the status page of the partner the visitor picked from the list."""
    url = PARTNERS.get(name)
    if url is None:
        return False
    try:
        with urllib.request.urlopen(url, timeout=5) as response:
            return response.status == 200
    except urllib.error.URLError:
        return False
