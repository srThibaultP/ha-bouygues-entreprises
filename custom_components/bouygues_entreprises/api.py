"""Client for the Bouygues Telecom Entreprises customer area API.

The endpoints, client credentials and token handling follow the official
"Bouygues Telecom - Entreprises" Android app (fr.bouyguestelecom.suiviconsobte).
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime
import time
from typing import Any

import aiohttp

CAS_URL = "https://cas.bouyguestelecom-entreprises.fr/cas"
API_URL = "https://www.espaceclient.bouyguestelecom-entreprises.fr/api/v1"

# Public client of the mobile app, embedded in the APK
CLIENT_ID = "pixel"
CLIENT_SECRET = "58bf3a25e8030034f93e885aa73539d8"
SCOPE = "openid offline_access"

HEADERS = {"User-Agent": "okhttp/4.12.0", "Accept": "application/json"}
TIMEOUT = aiohttp.ClientTimeout(total=30)
# Renew the token a little before it expires
EXPIRY_MARGIN = 60
# Billing cycles requested, the current one comes first
CYCLES = 6


class BouyguesEntreprisesError(Exception):
    """The customer area could not be reached or answered with an error."""


class BouyguesEntreprisesAuthError(BouyguesEntreprisesError):
    """The login or password is wrong, or the session was revoked."""


def _parse_date(value: Any) -> datetime | None:
    """Parse a date such as 2026-11-27T00:00:00+0100."""
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%S%z")
    except TypeError, ValueError:
        return None


def _number(value: Any) -> float:
    """Return a number from an API value, 0 when missing."""
    try:
        return float(value)
    except TypeError, ValueError:
        return 0.0


@dataclass(frozen=True, slots=True)
class Cycle:
    """Consumption of one billing cycle."""

    start: datetime | None
    end: datetime | None
    invoice_date: datetime | None
    updated: datetime | None
    data_kib: float
    voice_seconds: float
    sms: float
    out_of_bundle: float
    out_of_bundle_data: float
    out_of_bundle_voice: float
    out_of_bundle_sms: float

    @classmethod
    def from_api(cls, raw: dict[str, Any]) -> Cycle:
        """Build a cycle from a suiviConsoGlobals entry."""
        return cls(
            start=_parse_date(raw.get("dateDebutCycle")),
            end=_parse_date(raw.get("dateFinCycle")),
            invoice_date=_parse_date(raw.get("dateFacture")),
            updated=_parse_date(raw.get("dateModification")),
            data_kib=_number(raw.get("volumeData")),
            voice_seconds=_number(raw.get("volumeVoix")),
            sms=_number(raw.get("volumeSms")),
            out_of_bundle=_number(raw.get("encoursGlobal")),
            out_of_bundle_data=_number(raw.get("encoursData")),
            out_of_bundle_voice=_number(raw.get("encoursVoix")),
            out_of_bundle_sms=_number(raw.get("encoursSms")),
        )


@dataclass(frozen=True, slots=True)
class Consumption:
    """Consumption of the line, current cycle first."""

    cycles: list[Cycle]
    raw: dict[str, Any]

    @property
    def current(self) -> Cycle | None:
        """Return the current billing cycle."""
        return self.cycles[0] if self.cycles else None


class BouyguesEntreprisesClient:
    """Log in with the user's credentials and read the line consumption."""

    def __init__(
        self, session: aiohttp.ClientSession, username: str, password: str
    ) -> None:
        """Initialize the client."""
        self._session = session
        self._username = username
        self._password = password
        self._token_type = "Bearer"
        self._id_token: str | None = None
        self._refresh_token: str | None = None
        self._expires_at = 0.0
        self._lock = asyncio.Lock()

    async def _cas(self, path: str, form: dict[str, str]) -> dict[str, Any]:
        """Post a form to the CAS server and return the token answer."""
        form = {**form, "client_id": CLIENT_ID, "client_secret": CLIENT_SECRET}
        try:
            async with self._session.post(
                f"{CAS_URL}/{path}", data=form, headers=HEADERS, timeout=TIMEOUT
            ) as resp:
                if resp.status in (400, 401, 403):
                    raise BouyguesEntreprisesAuthError(f"CAS answered {resp.status}")
                if resp.status != 200:
                    raise BouyguesEntreprisesError(f"CAS answered {resp.status}")
                body = await resp.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise BouyguesEntreprisesError(f"CAS unreachable: {err}") from err
        if not isinstance(body, dict) or not body.get("id_token"):
            raise BouyguesEntreprisesAuthError("CAS returned no token")
        return body

    def _store(self, body: dict[str, Any]) -> None:
        """Keep the tokens of a CAS answer."""
        self._token_type = body.get("token_type") or "Bearer"
        self._id_token = body["id_token"]
        # The refresh token rotates: always keep the last one
        self._refresh_token = body.get("refresh_token") or self._refresh_token
        expires_in = _number(body.get("expires_in")) or 3600
        self._expires_at = time.monotonic() + expires_in - EXPIRY_MARGIN

    async def async_login(self) -> None:
        """Log in with the login and password."""
        self._store(
            await self._cas(
                "auth",
                {
                    "grant_type": "password",
                    "username": self._username,
                    "password": self._password,
                    "scope": SCOPE,
                },
            )
        )

    async def _async_refresh(self) -> None:
        """Renew the token, logging in again if the refresh token is refused."""
        if self._refresh_token:
            try:
                self._store(
                    await self._cas(
                        "token",
                        {
                            "grant_type": "refresh_token",
                            "refresh_token": self._refresh_token,
                            "scope": SCOPE,
                        },
                    )
                )
            except BouyguesEntreprisesAuthError:
                self._refresh_token = None
            else:
                return
        await self.async_login()

    async def _async_token(self, force: bool = False) -> str:
        """Return a valid id token."""
        async with self._lock:
            if self._id_token is None:
                await self.async_login()
            elif force or time.monotonic() >= self._expires_at:
                await self._async_refresh()
            assert self._id_token is not None
            return self._id_token

    async def _async_get(self, path: str) -> dict[str, Any]:
        """Read an API path, renewing the token once if it is refused."""
        for attempt in range(2):
            token = await self._async_token(force=attempt > 0)
            # The API expects the id token, not the access token
            headers = {**HEADERS, "Authorization": f"{self._token_type} {token}"}
            try:
                async with self._session.get(
                    f"{API_URL}/{path}", headers=headers, timeout=TIMEOUT
                ) as resp:
                    if resp.status == 401 and attempt == 0:
                        continue
                    if resp.status == 401:
                        raise BouyguesEntreprisesAuthError("API refused the token")
                    if resp.status != 200:
                        raise BouyguesEntreprisesError(f"API answered {resp.status}")
                    body = await resp.json(content_type=None)
            except (aiohttp.ClientError, TimeoutError, ValueError) as err:
                raise BouyguesEntreprisesError(f"API unreachable: {err}") from err
            if not isinstance(body, dict):
                raise BouyguesEntreprisesError("Unexpected API answer")
            return body
        raise AssertionError  # pragma: no cover

    async def async_get_consumption(self) -> Consumption:
        """Return the consumption of the user's line."""
        body = await self._async_get(f"suivi-conso?filters[profondeur]={CYCLES}")
        data = body.get("data") or {}
        cycles = [
            Cycle.from_api(raw)
            for raw in data.get("suiviConsoGlobals") or []
            if isinstance(raw, dict)
        ]
        return Consumption(cycles=cycles, raw=body)
