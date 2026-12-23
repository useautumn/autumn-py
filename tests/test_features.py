from unittest.mock import AsyncMock, Mock

import pytest

from autumn.client import Client
from autumn.features import Features
from autumn.models.balance import Balance
from autumn.models.meta import Empty

USAGE_PAYLOAD = {
    "customer_id": "user_123",
    "feature_id": "messages",
    "value": 20,
}


def test_set_usage():
    client = Client(token="test")
    client.http.request = Mock(return_value=Empty())  # type: ignore

    client.features.set_usage("user_123", "messages", 20)

    client.http.request.assert_called_once_with(
        "POST", "/usage", Empty, json=USAGE_PAYLOAD
    )


@pytest.mark.asyncio
async def test_set_usage_async():
    http = Mock(request=AsyncMock(return_value=Empty()))

    await Features(http).set_usage("user_123", "messages", 20)

    http.request.assert_awaited_once_with(
        "POST", "/usage", Empty, json=USAGE_PAYLOAD
    )


def test_set_balances():
    client = Client(token="test")
    client.http.request = Mock(return_value=Empty())  # type: ignore

    client.features.set_balances(
        "user_123", [Balance(feature_id="messages", balance=80)]
    )

    args, kwargs = client.http.request.call_args
    assert args == ("POST", "/customers/user_123/balances", Empty)
    assert kwargs["json"]["balances"][0]["feature_id"] == "messages"
    assert kwargs["json"]["balances"][0]["balance"] == 80
