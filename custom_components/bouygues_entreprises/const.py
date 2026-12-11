"""Constants for the Bouygues Telecom Entreprises integration."""

from datetime import timedelta
from typing import Final

DOMAIN: Final = "bouygues_entreprises"

# The customer area refreshes its counters a few times a day
UPDATE_INTERVAL: Final = timedelta(hours=1)
