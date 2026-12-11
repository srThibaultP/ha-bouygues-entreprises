"""Tests for the API client."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import aiohttp
import pytest
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.bouygues_entreprises.api import (
    API_URL,
    CAS_URL,
    BouyguesEntreprisesAuthError,
    BouyguesEntreprisesClient,
    BouyguesEntreprisesError,
    Cycle,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .conftest import PASSWORD, SUIVI_CONSO, USERNAME

CONSO_URL = f"{API_URL}/suivi-conso?filters[profondeur]=6"


def tokens(n: int = 1, expires_in: int = 7200) -> dict[str, object]:
    """Return a CAS token answer."""
    return {
        "access_token": f"access{n}",
        "id_token": f"id{n}",
        "refresh_token": f"refresh{n}",
        "token_type": "Bearer",
        "expires_in": expires_in,
        "success": True,
    }


@pytest.fixture
async def client(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> BouyguesEntreprisesClient:
    """Return a client using the mocked session."""
    return BouyguesEntreprisesClient(async_get_clientsession(hass), USERNAME, PASSWORD)


async def test_consumption(
    client: BouyguesEntreprisesClient, aioclient_mock: AiohttpClientMocker
) -> None:
    """Log in, then read the consumption with the id token."""
    aioclient_mock.post(f"{CAS_URL}/auth", json=tokens())
    aioclient_mock.get(CONSO_URL, json=SUIVI_CONSO)

    consumption = await client.async_get_consumption()

    assert len(consumption.cycles) == 2
    current = consumption.current
    assert current is not None
    assert current.data_kib == 8625152
    assert current.voice_seconds == 87
    assert current.sms == 1
    assert current.start == datetime(2026, 11, 27, tzinfo=timezone(timedelta(hours=1)))
    assert consumption.cycles[1].out_of_bundle == 1.75

    _, _, form, _ = aioclient_mock.mock_calls[0]
    assert form["grant_type"] == "password"
    assert form["username"] == USERNAME
    assert form["password"] == PASSWORD
    assert form["client_id"] == "pixel"
    _, _, _, headers = aioclient_mock.mock_calls[1]
    assert headers["Authorization"] == "Bearer id1"

    # The token is still valid: no new login
    await client.async_get_consumption()
    assert aioclient_mock.call_count == 3


async def test_refresh_when_expired(
    client: BouyguesEntreprisesClient, aioclient_mock: AiohttpClientMocker
) -> None:
    """Renew an expired token with the last refresh token."""
    aioclient_mock.post(f"{CAS_URL}/auth", json=tokens(1, expires_in=1))
    aioclient_mock.post(f"{CAS_URL}/token", json=tokens(2))
    aioclient_mock.get(CONSO_URL, json=SUIVI_CONSO)

    await client.async_get_consumption()
    await client.async_get_consumption()

    _, url, form, _ = aioclient_mock.mock_calls[2]
    assert url.path == "/cas/token"
    assert form["grant_type"] == "refresh_token"
    assert form["refresh_token"] == "refresh1"
    _, _, _, headers = aioclient_mock.mock_calls[3]
    assert headers["Authorization"] == "Bearer id2"


async def test_login_again_when_refresh_refused(
    client: BouyguesEntreprisesClient, aioclient_mock: AiohttpClientMocker
) -> None:
    """Log in again when the refresh token is no longer accepted."""
    aioclient_mock.post(f"{CAS_URL}/auth", json=tokens(1, expires_in=1))
    aioclient_mock.post(f"{CAS_URL}/token", status=401)
    aioclient_mock.get(CONSO_URL, json=SUIVI_CONSO)

    await client.async_get_consumption()
    await client.async_get_consumption()

    paths = [call[1].path for call in aioclient_mock.mock_calls]
    assert paths == [
        "/cas/auth",
        "/api/v1/suivi-conso",
        "/cas/token",
        "/cas/auth",
        "/api/v1/suivi-conso",
    ]


async def test_retry_once_on_401(
    client: BouyguesEntreprisesClient, aioclient_mock: AiohttpClientMocker
) -> None:
    """Renew the token once when the API refuses it, then give up."""
    aioclient_mock.post(f"{CAS_URL}/auth", json=tokens())
    aioclient_mock.post(f"{CAS_URL}/token", json=tokens(2))
    aioclient_mock.get(CONSO_URL, status=401)

    with pytest.raises(BouyguesEntreprisesAuthError):
        await client.async_get_consumption()
    assert aioclient_mock.call_count == 4


@pytest.mark.parametrize(
    ("kwargs", "error"),
    [
        ({"status": 401}, BouyguesEntreprisesAuthError),
        ({"status": 400}, BouyguesEntreprisesAuthError),
        ({"json": {"success": False}}, BouyguesEntreprisesAuthError),
        ({"status": 500}, BouyguesEntreprisesError),
        ({"exc": aiohttp.ClientError()}, BouyguesEntreprisesError),
        ({"exc": TimeoutError()}, BouyguesEntreprisesError),
        ({"text": "<html>"}, BouyguesEntreprisesError),
    ],
)
async def test_login_errors(
    client: BouyguesEntreprisesClient,
    aioclient_mock: AiohttpClientMocker,
    kwargs: dict[str, object],
    error: type[Exception],
) -> None:
    """Report login errors."""
    aioclient_mock.post(f"{CAS_URL}/auth", **kwargs)  # type: ignore[arg-type]
    with pytest.raises(error):
        await client.async_login()


@pytest.mark.parametrize(
    "kwargs",
    [
        {"status": 404},
        {"exc": aiohttp.ClientError()},
        {"text": "<html>"},
        {"json": ["unexpected"]},
    ],
)
async def test_api_errors(
    client: BouyguesEntreprisesClient,
    aioclient_mock: AiohttpClientMocker,
    kwargs: dict[str, object],
) -> None:
    """Report API errors."""
    aioclient_mock.post(f"{CAS_URL}/auth", json=tokens())
    aioclient_mock.get(CONSO_URL, **kwargs)  # type: ignore[arg-type]
    with pytest.raises(BouyguesEntreprisesError):
        await client.async_get_consumption()


async def test_empty_answer(
    client: BouyguesEntreprisesClient, aioclient_mock: AiohttpClientMocker
) -> None:
    """Return no cycle when the line has no consumption yet."""
    aioclient_mock.post(f"{CAS_URL}/auth", json=tokens())
    aioclient_mock.get(CONSO_URL, json={"data": None})
    consumption = await client.async_get_consumption()
    assert consumption.cycles == []
    assert consumption.current is None


def test_cycle_with_missing_values() -> None:
    """Missing or malformed values do not break the parsing."""
    cycle = Cycle.from_api(
        {"dateDebutCycle": "yesterday", "volumeData": None, "volumeVoix": "12"}
    )
    assert cycle.start is None
    assert cycle.end is None
    assert cycle.data_kib == 0
    assert cycle.voice_seconds == 12


async def test_token_defaults(
    client: BouyguesEntreprisesClient, aioclient_mock: AiohttpClientMocker
) -> None:
    """Use Bearer and one hour when the CAS leaves them out."""
    aioclient_mock.post(f"{CAS_URL}/auth", json={"id_token": "id"})
    aioclient_mock.get(CONSO_URL, json=SUIVI_CONSO)
    with patch(
        "custom_components.bouygues_entreprises.api.time.monotonic", return_value=0
    ):
        await client.async_get_consumption()
    _, _, _, headers = aioclient_mock.mock_calls[1]
    assert headers["Authorization"] == "Bearer id"
    assert client._expires_at == 3600 - 60
