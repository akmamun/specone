"""Exchange rates for prices in other currencies."""

import json
import urllib.request

RATES_URL = "https://rates.example.com/latest.json"


def load_rates() -> dict[str, float]:
    """Downloads today's rates and keeps the usable ones."""
    with urllib.request.urlopen(RATES_URL, timeout=5) as response:
        data = json.loads(response.read(65536))
    return {str(name): float(rate) for name, rate in data["rates"].items() if 0 < rate < 1_000_000}
