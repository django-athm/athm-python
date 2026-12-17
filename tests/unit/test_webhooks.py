from decimal import Decimal

import pytest
from pytest_httpx import HTTPXMock

from athm import ATHMovilClient, AuthenticationError, ValidationError, parse_webhook


def test_event_variants_preserve_original_payload() -> None:
    standard = {
        "transactionType": "payment",
        "status": "completed",
        "dailyTransactionID": "0001",
        "date": "2020-01-01 12:00:00.0",
        "total": "3.00",
        "subtotal": "2.50",
        "tax": "0.50",
    }
    cancelled = {
        "transactionType": "ECOMMERCE",
        "status": "CANCEL",
        "dailyTransactionId": "",
        "date": "2025-05-01 11:03:31",
        "transactionDate": "",
        "phoneNumber": 0,
        "netAmount": "",
        "total": 3,
        "subTotal": 2.5,
        "tax": 0.5,
    }
    for payload in (standard, cancelled):
        original = payload.copy()
        event = parse_webhook(payload)
        assert payload == original
        assert event.subtotal is not None and event.tax is not None
        assert event.subtotal + event.tax == event.total == Decimal("3")
    assert parse_webhook(standard).daily_transaction_id == "0001"
    assert (event.status, event.transaction_date, event.phone_number) == ("cancelled", None, "0")
    with pytest.raises(ValidationError) as error:
        parse_webhook(
            {
                **standard,
                "items": [{"name": "a", "description": "b", "price": "invalid", "quantity": 1}],
            }
        )
    assert error.value.errors[0].field == "items.0.price"


def test_subscription_requires_credentials_and_https(httpx_mock: HTTPXMock) -> None:
    listener = "https://example.com/athm"
    with ATHMovilClient("public") as client, pytest.raises(AuthenticationError):
        client.subscribe_webhook(listener)
    settings = {
        "listenerURL": listener,
        "paymentReceivedEvent": True,
        "refundSentEvent": True,
        "donationReceivedEvent": True,
        "ecommercePaymentReceivedEvent": True,
        "ecommercePaymentCancelledEvent": True,
        "ecommercePaymentExpiredEvent": False,
        "simulatedEvent": False,
    }
    payload = {**settings, "publicToken": "public", "privateToken": "private"}
    httpx_mock.add_response(
        method="POST",
        url="https://www.athmovil.com/transactions/webhook/post",
        match_json=payload,
        json=payload,
    )
    with ATHMovilClient("public", "private") as client:
        with pytest.raises(ValidationError):
            client.subscribe_webhook("http://example.com")
        assert (
            client.subscribe_webhook(
                listener, donation_received=True, ecommerce_expired=False, simulated=False
            )
            == settings
        )
