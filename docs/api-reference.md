# API reference

Import the client, response models and exceptions from `athm`.
See the [payment guide](guide.md) for a complete checkout.

## Client

### ATHMovilClient

`ATHMovilClient(public_token, private_token=None, base_url=..., timeout=30, max_retries=3, verify_ssl=True)`

| Argument | Behavior |
| --- | --- |
| `public_token` | Required for every client. Blank values raise `ValidationError`. |
| `private_token` | Required for refunds, history and webhook subscriptions. |
| `base_url` | Defaults to `https://payments.athmovil.com`. History and webhook subscriptions always use `https://www.athmovil.com`. |
| `timeout` | HTTP timeout in seconds. Pass `None` to disable it. |
| `max_retries` | Maximum additional attempts for eligible network failures. Use zero to disable retries. |
| `verify_ssl` | Verifies the server certificate by default. Keep this enabled for production. |

### close()

Use the client in a `with` block to close its HTTP connection pool on exit.
Otherwise call `client.close()` when finished.

## Checkout

### create_payment()

`create_payment(total, phone_number, items, *, metadata1, metadata2, tax=None, subtotal=None, timeout=600)`

Returns a `PaymentResponse`. Store `data.ecommerce_id` with the order.
The client caches `data.auth_token` in memory for this ticket.

| Field | Accepted input |
| --- | --- |
| `total` | Decimal string between `"1.00"` and `"1500.00"` inclusive. |
| `phone_number` | Ten digits as a string. |
| `items` | List of `PaymentItem` objects. |
| `metadata1`, `metadata2` | Required strings, each up to 40 characters. |
| `tax`, `subtotal` | Optional decimal strings between zero and `"1500.00"`. If you supply both, they must add up to `total`. |
| `timeout` | Ticket lifetime in seconds, 120 through 600. Accepts an integer or a string of digits. |

`PaymentItem` requires `name`, `description`, `quantity` and `price`.
Use a positive whole number for quantity. The SDK rounds item prices and taxes
to cents. It rejects fractional cents in the payment total, subtotal, order tax
and refund amount. Optional item fields include `tax`, `metadata`, `sku` and
`formatted_price`. The SDK sends absent item tax and metadata as JSON null.

### find_payment()

`find_payment(ecommerce_id)` returns a `TransactionResponse`. Check that
`data` is present before reading `data.ecommerce_status`. The API's top-level
`status` describes the request, not whether the customer paid.

### wait_for_confirmation()

`wait_for_confirmation(ecommerce_id, timeout=300, polling_interval=2.0)`
polls synchronously until the ticket reaches `CONFIRM`. It returns `True`
on confirmation and raises `TransactionError` on `CANCEL`. The polling interval
must be positive. A `TimeoutError` ends the wait without cancelling the ticket.
A request already in progress can run past the polling deadline.

### authorize_payment()

`authorize_payment(ecommerce_id, auth_token=None)` submits a confirmed payment.
Pass the original ticket token when using another client instance.
Check the returned `TransactionResponse` for `COMPLETED` before saving the receipt.

### cancel_payment()

`cancel_payment(ecommerce_id)` requests cancellation of an open payment and
returns `SuccessResponse`. The client removes the cached ticket token.
Use `find_payment()` to verify `CANCEL`.

### update_phone_number()

`update_phone_number(ecommerce_id, phone_number, auth_token=None)` assigns
a number to a ticket that has none. It returns `SuccessResponse`.
Tickets created by this SDK already have a number. Assigning it twice raises
`TransactionError` with `BTRA_0041`. See [Correct a phone number](guide.md#correct-a-phone-number).

### refund_payment()

`refund_payment(reference_number, amount, message=None)` issues a full or
partial refund. Pass the completed payment's full reference, a positive decimal
string such as `"0.50"` and an optional message of at most 50 characters.
Check the amount against the remaining balance before calling.

| Field on `RefundResponse` | Meaning |
| --- | --- |
| `data.refund.status` | Status of this refund. |
| `data.refund.reference_number` | Identifier for the refund. |
| `data.refund.refunded_amount` | Amount of this refund. |
| `data.original_transaction.total_refunded_amount` | Cumulative amount refunded on the payment. |
| `data.original_transaction.reference_number` | May contain only the suffix of the payment reference. |

## Transaction history

Both methods return `list[TransactionRecord]`. A single match produces a
one-element list. No matches produce `[]`. An invalid row raises `NetworkError`
for the entire result. The SDK never returns a partial report after a parsing failure.

### search_transactions()

Supply one or more nonblank keyword arguments. Evertec matches all supplied fields exactly.

| Filters | Format |
| --- | --- |
| `reference_number`, `daily_transaction_id`, `metadata1`, `metadata2`, `name`, `email` | Strings. Preserve leading zeros in identifiers. |
| `phone_number` | Ten digits or a formatted number such as `(787) 555-1234`. |
| `total` | Nonnegative decimal string with at most two fractional digits. |

### transaction_report()

`transaction_report(from_date, to_date)` takes two local `datetime` objects
without timezone information. The SDK drops fractional seconds and performs
no timezone conversion. The start must precede the end at second precision.
The [Evertec reporting API](https://github.com/evertec/athmovil-javascript-api#transaction-report)
uses GET with a JSON body. Any proxy you use must preserve that body.

```python
import os
from datetime import datetime

from athm import ATHMovilClient

with ATHMovilClient(
    public_token=os.environ["ATHM_PUBLIC_TOKEN"],
    private_token=os.environ["ATHM_PRIVATE_TOKEN"],
) as client:
    matches = client.search_transactions(metadata1="Order-123", total="5.00")
    report = client.transaction_report(
        from_date=datetime(2026, 1, 2, 9),
        to_date=datetime(2026, 1, 2, 10),
    )
    print(len(matches), len(report))
```

### TransactionRecord

Each record has `transaction_type`, `status`, `date`, `reference_number` and
`total`. The SDK uses `Decimal` for money and preserves missing optional amounts
as `None`. It maps both `totalRefundedAmount` and `totalRefundAmount` to
`total_refunded_amount`. Keep the full authorization reference for refunds.
A history record can have a shorter reference.

## Webhooks

### subscribe_webhook()

`subscribe_webhook(listener_url, **event_flags)` changes the merchant's webhook
settings. Provide an HTTPS URL with a valid certificate. The SDK returns the
settings as a dictionary and removes the echoed merchant tokens.

| Keyword | Default | Event |
| --- | --- | --- |
| `payment_received` | `True` | Direct payment |
| `refund_sent` | `True` | Refund |
| `donation_received` | `False` | Donation |
| `ecommerce_completed` | `True` | Completed checkout |
| `ecommerce_cancelled` | `True` | Cancelled checkout |
| `ecommerce_expired` | `True` | Expired checkout |
| `simulated` | `None` | Test notification. The client omits this flag by default. |

To disable all events, explicitly pass `False` for all seven flags.
Disabling delivery can leave the URL saved in ATH Business.

### parse_webhook()

Call `athm.parse_webhook(payload)` with a decoded JSON dictionary.
It returns a `WebhookPayload` without changing the input. Invalid payloads
raise `athm.ValidationError`. See the [offline example](guide.md#webhooks).

| Field | Python representation |
| --- | --- |
| `transaction_type` | `WebhookEventType` with values `payment`, `refund`, `donation`, `ecommerce` or `simulated`. |
| `status` | `WebhookStatus` with values `completed`, `cancelled` or `expired`. The SDK maps `CANCEL` to `cancelled`. |
| `date`, `transaction_date` | A required event timestamp and an optional transaction timestamp. |
| `daily_transaction_id` | Optional string. The SDK accepts both `dailyTransactionID` and `dailyTransactionId`. |
| `total`, `subtotal`, `tax`, `fee`, `net_amount`, `total_refunded_amount` | Decimal amounts. Only `total` is required. |
| `items` | List of `WebhookItem` objects with integer quantities and decimal prices. |
| `ecommerce_id`, `reference_number`, `reference_transaction_id` | Optional identifiers. Availability depends on the event. |

See [Error handling](errors.md) for exceptions and retry behavior.
