import json
from decimal import Decimal
from typing import Any
from unittest.mock import patch

import httpx
import pytest
from pytest_httpx import HTTPXMock

from athm import (
    ATHMovilClient,
    ATHMovilError,
    AuthenticationError,
    InternalServerError,
    NetworkError,
    PaymentItem,
    RateLimitError,
    TimeoutError,
    TransactionError,
    ValidationError,
)

API = "https://payments.athmovil.com/api/business-transaction/ecommerce/"
ORDER = {
    "total": "10",
    "phone_number": "7871234567",
    "metadata1": "shop",
    "metadata2": "order",
}


def transaction(status: str, **fields: object) -> dict[str, object]:
    return {
        "status": "success",
        "data": {"ecommerceId": "ticket", "ecommerceStatus": status, **fields},
    }


def test_checkout(httpx_mock: HTTPXMock) -> None:
    item = PaymentItem(name="Coffee", description="Bag", quantity="1", price="9.999")
    httpx_mock.add_response(
        method="POST",
        url=API + "payment",
        match_json={
            "metadata1": "shop",
            "metadata2": "order",
            "total": "10.00",
            "publicToken": "merchant",
            "timeout": "600",
            "phoneNumber": "7871234567",
            "items": [
                {
                    "name": "Coffee",
                    "description": "Bag",
                    "quantity": "1",
                    "price": "10.00",
                    "metadata": None,
                    "tax": None,
                }
            ],
        },
        json={"status": "success", "data": {"ecommerceId": "ticket", "auth_token": "jwt"}},
    )
    bearer = {"Authorization": "Bearer jwt"}
    httpx_mock.add_response(
        method="PUT",
        url=API + "business/updatePhoneNumber",
        match_headers=bearer,
        match_json={"phoneNumber": ORDER["phone_number"], "ecommerceId": "ticket"},
        status_code=409,
        json={"status": "error", "errorcode": "BTRA_0041"},
    )
    httpx_mock.add_exception(httpx.ReadTimeout("lost"), url=API + "business/findPayment")
    for state in ("OPEN", "CONFIRM"):
        httpx_mock.add_response(
            method="POST",
            url=API + "business/findPayment",
            match_json={"publicToken": "merchant", "ecommerceId": "ticket"},
            json=transaction(state),
        )
    completed = transaction(
        "COMPLETED",
        referenceNumber="ref",
        netAmount=9.4,
        dailyTransactionId="0006",
        transactionDate="2023-01-13 16:17:06",
    )
    httpx_mock.add_response(
        method="POST",
        url=API + "authorization",
        match_headers=bearer,
        match_content=b"",
        json=completed,
    )
    with ATHMovilClient("merchant") as client, patch("athm.client.time.sleep"):
        ticket = client.create_payment(items=[item], **ORDER).data.ecommerce_id
        with pytest.raises(TransactionError) as conflict:
            client.update_phone_number(ticket, ORDER["phone_number"])
        assert conflict.value.error_code == "BTRA_0041"
        assert client.wait_for_confirmation(ticket)
        receipt = client.authorize_payment(ticket).data
        assert receipt is not None
        assert (receipt.reference_number, receipt.net_amount, receipt.daily_transaction_id) == (
            "ref",
            Decimal("9.40"),
            "0006",
        )
    assert [
        r.url.path.split("/")[-1] for r in httpx_mock.get_requests() if "authorization" in r.headers
    ] == ["updatePhoneNumber", "authorization"]


def test_cancellation_revokes_cached_authorization(httpx_mock: HTTPXMock) -> None:
    httpx_mock.add_response(
        json={"status": "success", "data": {"ecommerceId": "ticket", "auth_token": "jwt"}}
    )
    httpx_mock.add_response(
        url=API + "business/cancel",
        match_json={"publicToken": "merchant", "ecommerceId": "ticket"},
        json={"status": "success"},
    )
    httpx_mock.add_response(json=transaction("CANCEL"))
    with ATHMovilClient("merchant") as client:
        client.create_payment(items=[], **ORDER)
        client.cancel_payment("ticket")
        with pytest.raises(TransactionError, match="cancelled"):
            client.wait_for_confirmation("ticket")
        with pytest.raises(AuthenticationError):
            client.authorize_payment("ticket")


def test_polling_counts_request_time(httpx_mock: HTTPXMock) -> None:
    httpx_mock.add_response(json=transaction("OPEN"))
    with ATHMovilClient("merchant") as client, patch("athm.client.time") as clock:
        clock.monotonic.side_effect = [0, 0, 4, 5]
        with pytest.raises(TimeoutError):
            client.wait_for_confirmation("ticket", timeout=5, polling_interval=3)
        clock.sleep.assert_called_once_with(1)


def test_refund_retry_only_before_delivery(httpx_mock: HTTPXMock) -> None:
    httpx_mock.add_exception(httpx.ConnectError("offline"))
    httpx_mock.add_exception(httpx.ReadTimeout("response lost"))
    with (
        ATHMovilClient("merchant", "private") as client,
        patch("athm.client.time.sleep"),
        pytest.raises(TimeoutError),
    ):
        client.refund_payment("ref", "1")
    assert len(httpx_mock.get_requests()) == 2
    assert json.loads(httpx_mock.get_requests()[1].content) == {
        "referenceNumber": "ref",
        "amount": "1.00",
        "publicToken": "merchant",
        "privateToken": "private",
    }


def test_partial_refund(httpx_mock: HTTPXMock) -> None:
    httpx_mock.add_response(
        method="POST",
        url=API + "refund",
        match_json={
            "publicToken": "merchant",
            "privateToken": "private",
            "referenceNumber": "123-ref",
            "amount": "1.20",
        },
        json={
            "status": "success",
            "data": {
                "refund": {"dailyTransactionID": "0107", "refundedAmount": 1.2},
                "originalTransaction": {
                    "dailyTransactionID": "0106",
                    "totalRefundedAmount": 3.2,
                    "referenceNumber": "ref",
                },
            },
        },
    )
    with ATHMovilClient("merchant", "private") as client:
        result = client.refund_payment("123-ref", "1.20").data
        assert result.original_transaction.reference_number == "ref"
        assert result.refund.daily_transaction_id == "0107"
        assert result.original_transaction.daily_transaction_id == "0106"
        assert result.original_transaction.total_refunded_amount == Decimal("3.20")
        assert result.refund.refunded_amount == Decimal("1.20")


@pytest.mark.parametrize(
    ("status", "code", "expected"),
    [
        (200, "token.expired", AuthenticationError),
        (400, "BTRA_0039", TransactionError),
        (400, None, ValidationError),
        (429, None, RateLimitError),
        (502, None, InternalServerError),
    ],
)
def test_api_error_takes_precedence_over_http_status(
    httpx_mock: HTTPXMock, status: int, code: str | None, expected: type[ATHMovilError]
) -> None:
    httpx_mock.add_response(
        status_code=status, json={"status": "error", "errorcode": code, "message": "failed"}
    )
    with ATHMovilClient("merchant") as client, pytest.raises(expected) as error:
        client.find_payment("ticket")
    assert (error.value.status_code, error.value.error_code) == (status, code)


@pytest.mark.parametrize("body", ["<html>offline</html>", "null"])
def test_invalid_gateway_response(httpx_mock: HTTPXMock, body: str) -> None:
    httpx_mock.add_response(status_code=502, text=body)
    with ATHMovilClient("merchant") as client, pytest.raises(NetworkError) as error:
        client.find_payment("ticket")
    assert error.value.status_code == 502


def test_invalid_orders_fail_before_sending(httpx_mock: HTTPXMock) -> None:
    with ATHMovilClient("merchant", "private") as client:
        for changes in [
            {"total": "NaN"},
            {"total": "1.001"},
            {"total": "1500.01"},
            {"total": "0.99"},
            {"timeout": 601},
            {"timeout": 119},
            {"tax": "1", "subtotal": "8"},
            {"phone_number": "123"},
            {"items": [{"name": "a", "description": "b", "price": "-1", "quantity": 1.5}]},
        ]:
            invalid: dict[str, Any] = {**ORDER, "items": [], **changes}
            with pytest.raises(ValidationError) as error:
                client.create_payment(**invalid)
            assert error.value.errors
        assert {e.field for e in error.value.errors} == {"items.0.price", "items.0.quantity"}
        for amount in ("0.001", "0", "Infinity", "oops"):
            with pytest.raises(ValidationError):
                client.refund_payment("ref", amount)
    assert not httpx_mock.get_requests()
