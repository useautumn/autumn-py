from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, Mock

import pytest
from pydantic import BaseModel

from autumn.aio.http import AsyncHTTPClient
from autumn.error import AutumnHTTPError
from autumn.http import HTTPClient


class Response(BaseModel):
    ok: bool


@pytest.mark.parametrize("statuses", [(503, 504), (503, 200)])
def test_sync_server_retries(monkeypatch, statuses):
    client = HTTPClient("https://example.test", "v1", "test", attempts=2)
    responses = [
        SimpleNamespace(
            status_code=status, json=Mock(return_value={"ok": True})
        )
        for status in statuses
    ]
    request = Mock(side_effect=responses)
    monkeypatch.setattr(client.session, "request", request)
    sleep = Mock()
    monkeypatch.setattr("autumn.http.time.sleep", sleep)

    try:
        if statuses[-1] == 200:
            assert client.request("GET", "/test", Response) == Response(
                ok=True
            )
        else:
            with pytest.raises(AutumnHTTPError) as exc:
                client.request("GET", "/test", Response)
            assert exc.value.status_code == 504
            assert exc.value.code == "max_retries_reached"
        assert request.call_count == 2
        sleep.assert_called_once()
        responses[0].json.assert_not_called()
    finally:
        client.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("statuses", [(503, 504), (503, 200)])
async def test_async_server_retries(monkeypatch, statuses):
    responses = []
    for status in statuses:
        response = MagicMock()
        response.__aenter__.return_value = SimpleNamespace(
            status=status, json=AsyncMock(return_value={"ok": True})
        )
        responses.append(response)
    session = MagicMock()
    session.request.side_effect = responses
    client = AsyncHTTPClient(
        "https://example.test", "v1", "test", attempts=2, session=session
    )
    sleep = AsyncMock()
    monkeypatch.setattr("autumn.aio.http.asyncio.sleep", sleep)

    if statuses[-1] == 200:
        assert await client.request("GET", "/test", Response) == Response(
            ok=True
        )
    else:
        with pytest.raises(AutumnHTTPError) as exc:
            await client.request("GET", "/test", Response)
        assert exc.value.status_code == 504
        assert exc.value.code == "max_retries_reached"
    assert session.request.call_count == 2
    sleep.assert_awaited_once()
    responses[0].__aenter__.return_value.json.assert_not_called()
