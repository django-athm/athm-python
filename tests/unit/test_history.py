from datetime import UTC, datetime
from decimal import Decimal
from typing import assert_type

import pytest
from pytest_httpx import HTTPXMock

from athm import (
    ATHMovilClient,
    ATHMovilError,
    AuthenticationError,
    NetworkError,
    TransactionError,
    TransactionRecord,
    ValidationError,
)

SEARCH = "https://www.athmovil.com/api/v4/searchTransaction"
REPORT = "https://www.athmovil.com/transactions/v4/transactionReport"
TOKENS = {"publicToken": "public", "privateToken": "private"}
START = datetime(2026, 1, 2, 9, 0, 0)
END = datetime(2026, 1, 2, 10, 30, 1)
ROW = {
    "transactionType": "ECOMMERCE",
    "status": "COMPLETED",
    "date": "2026-01-02 09:01:02.0",
    "referenceNumber": "ref",
    "dailyTransactionID": 7,
    "total": 1,
    "netAmount": 0.94,
    "items": [{"name": "Tea", "description": "Cup", "price": 1, "quantity": 1}],
}


def test_search_and_report_reconcile_the_same_payment(httpx_mock: HTTPXMock) -> None:
    httpx_mock.add_response(
        method="POST",
        url=SEARCH,
        match_json={
            **TOKENS,
            "phoneNumber": "(787) 555-1234",
            "metadata1": "order",
            "total": "1.00",
        },
        json=[{**ROW, "totalRefundedAmount": "0.50"}],
    )
    httpx_mock.add_response(
        method="GET",
        url=REPORT,
        match_json={**TOKENS, "fromDate": "2026-01-02 09:00:00", "toDate": "2026-01-02 10:30:01"},
        json=[{**ROW, "totalRefundAmount": 0.5, "bankStatementDepositDate": None}],
    )
    with ATHMovilClient("public", "private") as client:
        rows = client.search_transactions(
            phone_number="7875551234", metadata1="order", total="1.00"
        )
        report = client.transaction_report(START, END)
    assert_type(rows, list[TransactionRecord])
    assert_type(report, list[TransactionRecord])
    assert rows == report
    (record,) = rows
    assert record.total_refunded_amount == Decimal("0.50")
    assert record.net_amount == Decimal("0.94")
    assert record.daily_transaction_id == "7"
    assert record.items[0].price == record.total == 1


def test_search_cardinality_and_empty_reports(httpx_mock: HTTPXMock) -> None:
    httpx_mock.add_response(url=SEARCH, match_json={**TOKENS, "referenceNumber": "ref"}, json=ROW)
    httpx_mock.add_response(url=SEARCH, json=[ROW, {**ROW, "referenceNumber": "second"}])
    httpx_mock.add_response(url=SEARCH, json=[])
    httpx_mock.add_response(
        url=SEARCH, json=[{"errorCode": "5010", "description": "Transaction does not exist"}]
    )
    httpx_mock.add_response(url=REPORT, json={"status": "error", "errorcode": "BTRA_0046"})
    with ATHMovilClient("public", "private") as client:
        assert client.search_transactions(reference_number="ref")[0].reference_number == "ref"
        assert [r.reference_number for r in client.search_transactions(name="Jane")] == [
            "ref",
            "second",
        ]
        assert client.search_transactions(metadata2="missing") == []
        assert client.search_transactions(reference_number="missing") == []
        assert client.transaction_report(START, END) == []


def test_history_rejects_unbounded_queries_and_bad_ranges(httpx_mock: HTTPXMock) -> None:
    with ATHMovilClient("public") as client, pytest.raises(AuthenticationError):
        client.search_transactions(reference_number="ref")
    with ATHMovilClient("public", "private") as client:
        for filters in ({}, {"email": " "}, {"phone_number": "123"}, {"total": "0.001"}):
            with pytest.raises(ValidationError):
                client.search_transactions(**filters)
        with pytest.raises(ValidationError):
            client.transaction_report(END, START)
        with pytest.raises(ValidationError):
            client.transaction_report(START, END.replace(tzinfo=UTC))
    assert not httpx_mock.get_requests()


def test_failed_report_never_looks_like_an_empty_or_partial_result(httpx_mock: HTTPXMock) -> None:
    httpx_mock.add_response(json={"status": "error", "errorcode": "BTRA_0047"})
    httpx_mock.add_response(json=[{"errorCode": "5999", "description": "Service unavailable"}])
    httpx_mock.add_response(status_code=503, json={"errorcode": "BTRA_0022"})
    httpx_mock.add_response(json={"unexpected": []})
    httpx_mock.add_response(json=[ROW, {"name": "sensitive"}])
    with ATHMovilClient("public", "private") as client:
        with pytest.raises(ValidationError) as exc:
            client.transaction_report(START, END)
        assert exc.value.error_code == "BTRA_0047"
        with pytest.raises(ATHMovilError, match="Service unavailable") as unknown:
            client.transaction_report(START, END)
        assert unknown.value.error_code == "5999"
        with pytest.raises(TransactionError) as unavailable:
            client.transaction_report(START, END)
        assert unavailable.value.status_code == 503
        with pytest.raises(NetworkError):
            client.transaction_report(START, END)
        with pytest.raises(NetworkError) as error:
            client.transaction_report(START, END)
        assert "sensitive" not in str(error.value)
